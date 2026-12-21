using System.Text;
using System.Text.Json;
using Dapper;
using Microsoft.AspNetCore.SignalR;
using Npgsql;
using RabbitMQ.Client;
using RabbitMQ.Client.Events;

namespace SondajHafizasi.Worker;

public sealed record TelemetryMessage(
    string RigCode,
    int WellboreId,
    string WellName,
    DateTime MeasuredAt,
    double BitMdM,
    double? RopMHr,
    double? WobKlbf,
    double? SppBar
);

public sealed record ProximityAlertRow(
    long MatchedEventId,
    string OffsetWellName,
    string EventType,
    string Severity,
    string FormationName,
    double NptHours,
    double HorizontalDistM,
    double VerticalDiffM,
    double TargetTvdssM
);

/// <summary>
/// Faz 3 (Opsiyonel) — RabbitMQ üzerinden canlı kule verisi dinler,
/// PostGIS 3B ileri bakış (lookahead) sorgusu çalıştırır ve SignalR ile uyarı yayınlar.
/// </summary>
public sealed class RabbitMqTelemetryConsumer : BackgroundService
{
    private readonly IConfiguration _config;
    private readonly IHubContext<DrillingAlertHub> _hub;
    private readonly ILogger<RabbitMqTelemetryConsumer> _logger;

    public RabbitMqTelemetryConsumer(
        IConfiguration config,
        IHubContext<DrillingAlertHub> hub,
        ILogger<RabbitMqTelemetryConsumer> logger)
    {
        _config = config;
        _hub = hub;
        _logger = logger;
        DefaultTypeMap.MatchNamesWithUnderscores = true;
    }

    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        var factory = new ConnectionFactory
        {
            HostName = _config["RabbitMQ:Host"] ?? "rabbitmq",
            UserName = _config["RabbitMQ:User"] ?? "sondaj_mq",
            Password = _config["RabbitMQ:Password"] ?? "RabbitMq!2026",
            DispatchConsumersAsync = true
        };

        IConnection? connection = null;
        while (!stoppingToken.IsCancellationRequested && connection is null)
        {
            try
            {
                connection = factory.CreateConnection();
            }
            catch (Exception ex)
            {
                _logger.LogWarning("RabbitMQ bağlantısı bekleniyor: {Message}", ex.Message);
                await Task.Delay(3000, stoppingToken);
            }
        }

        if (connection is null) return;

        using var conn = connection;
        using var channel = conn.CreateModel();

        channel.ExchangeDeclare("drilling.topic", ExchangeType.Topic, durable: true);
        channel.QueueDeclare("sondaj.realtime.processor", durable: true, exclusive: false, autoDelete: false);
        channel.QueueBind("sondaj.realtime.processor", "drilling.topic", "rig.*.realtime");
        channel.QueueDeclare("alerts.drilling", durable: true, exclusive: false, autoDelete: false);

        var consumer = new AsyncEventingBasicConsumer(channel);
        consumer.Received += async (_, ea) =>
        {
            try
            {
                var json = Encoding.UTF8.GetString(ea.Body.ToArray());
                var msg = JsonSerializer.Deserialize<TelemetryMessage>(
                    json, new JsonSerializerOptions { PropertyNameCaseInsensitive = true });

                if (msg is not null)
                    await ProcessTelemetryAsync(msg, channel);

                channel.BasicAck(ea.DeliveryTag, false);
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Telemetri mesajı işlenirken hata oluştu.");
                channel.BasicNack(ea.DeliveryTag, false, requeue: false);
            }
        };

        channel.BasicConsume("sondaj.realtime.processor", autoAck: false, consumer: consumer);
        _logger.LogInformation("RabbitMQ canlı sondaj uyarı dinleyicisi başlatıldı.");

        await Task.Delay(Timeout.Infinite, stoppingToken);
    }

    private async Task ProcessTelemetryAsync(TelemetryMessage msg, IModel channel)
    {
        var pgDsn = _config.GetConnectionString("PostGIS")!;
        await using var pg = new NpgsqlConnection(pgDsn);

        // 1. Bölümlenmiş telemetri tablosuna kaydet
        await pg.ExecuteAsync(
            """
            INSERT INTO telemetry.rig_realtime_logs
                (rig_code, wellbore_id, measured_at, bit_md_m, rop_m_hr, wob_klbf, spp_bar)
            VALUES (@RigCode, @WellboreId, @MeasuredAt, @BitMdM, @RopMHr, @WobKlbf, @SppBar);
            """,
            msg);

        // 2. PostGIS 3B Lookahead (+50 m) risk kontrolü
        var alerts = (await pg.QueryAsync<ProximityAlertRow>(
            "SELECT * FROM core.check_bit_proximity_alerts(@WellboreId, @BitMdM, 50.0, 1200.0, 50.0);",
            new { msg.WellboreId, msg.BitMdM })).ToList();

        foreach (var alert in alerts.Take(2))
        {
            string text = $"{msg.WellName} ({msg.BitMdM:F0} m MD): +50 m önünde komşu {alert.OffsetWellName} " +
                          $"kuyusunda {alert.FormationName} içinde {alert.EventType} ({alert.NptHours:F1} saat NPT, " +
                          $"yanal {alert.HorizontalDistM:F0} m).";

            await pg.ExecuteAsync(
                """
                INSERT INTO telemetry.drilling_alerts
                    (rig_code, wellbore_id, bit_md_m, matched_event_id, event_type, severity,
                     horizontal_dist_m, vertical_diff_m, message)
                VALUES (@RigCode, @WellboreId, @BitMdM, @MatchedEventId, @EventType, @Severity,
                        @HorizontalDistM, @VerticalDiffM, @Message);
                """,
                new
                {
                    msg.RigCode,
                    msg.WellboreId,
                    msg.BitMdM,
                    alert.MatchedEventId,
                    alert.EventType,
                    alert.Severity,
                    alert.HorizontalDistM,
                    alert.VerticalDiffM,
                    Message = text
                });

            var payload = new
            {
                rigCode = msg.RigCode,
                wellName = msg.WellName,
                bitMdM = msg.BitMdM,
                alert.OffsetWellName,
                alert.EventType,
                alert.Severity,
                alert.FormationName,
                alert.NptHours,
                alert.HorizontalDistM,
                alert.VerticalDiffM,
                message = text,
                timestampUtc = DateTime.UtcNow
            };

            var body = Encoding.UTF8.GetBytes(JsonSerializer.Serialize(payload));
            channel.BasicPublish("", "alerts.drilling", null, body);
            await _hub.Clients.All.SendAsync("DrillingAlert", payload);
            _logger.LogWarning("[CANLI UYARI] {Text}", text);
        }
    }
}
