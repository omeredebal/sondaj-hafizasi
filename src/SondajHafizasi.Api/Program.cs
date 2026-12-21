using SondajHafizasi.Api.Models;
using SondajHafizasi.Api.Services;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddEndpointsApiExplorer();
builder.Services.AddSwaggerGen(opts =>
{
    opts.SwaggerDoc("v1", new()
    {
        Title = "Sondaj Hafızası 3B CBS API",
        Version = "v2.0",
        Description = "PostGIS LINESTRING ZM & ST_LocateAlong tabanlı 3B offset sondaj risk analizi servisi"
    });
});
builder.Services.AddCors(opts =>
{
    opts.AddDefaultPolicy(p => p.AllowAnyOrigin().AllowAnyHeader().AllowAnyMethod());
});
builder.Services.AddSingleton<DrillingRepository>();

var app = builder.Build();

app.UseCors();
app.UseSwagger();
app.UseSwaggerUI();

// Sağlık kontrolü
app.MapGet("/api/health", async (DrillingRepository repo) =>
{
    try
    {
        return Results.Ok(await repo.CheckHealthAsync());
    }
    catch (Exception ex)
    {
        return Results.Problem(title: "Veritabanı bağlantısı başarısız", detail: ex.Message, statusCode: 503);
    }
}).WithTags("Sistem");

// Sahalar listesi
app.MapGet("/api/fields", async (DrillingRepository repo) =>
    Results.Ok(await repo.GetFieldsAsync())
).WithTags("Sahalar");

// Sahaya ait kuyular ve 2B yörünge izdüşümleri
app.MapGet("/api/fields/{fieldId:int}/wells", async (int fieldId, DrillingRepository repo) =>
    Results.Ok(await repo.GetWellsByFieldAsync(fieldId))
).WithTags("Kuyular");

// Planlanan kuyular listesi
app.MapGet("/api/plans", async (int? fieldId, DrillingRepository repo) =>
    Results.Ok(await repo.GetPlannedWellsAsync(fieldId))
).WithTags("Planlama");

// Yeni kuyu planı oluştur (Minimum Curvature -> PostGIS LINESTRING ZM)
app.MapPost("/api/plans", async (CreatePlanRequest req, DrillingRepository repo) =>
{
    try
    {
        var created = await repo.CreatePlannedWellAsync(req);
        return Results.Created($"/api/plans/{created.PlanId}", created);
    }
    catch (ArgumentException ex)
    {
        return Results.BadRequest(new { error = ex.Message });
    }
    catch (KeyNotFoundException ex)
    {
        return Results.NotFound(new { error = ex.Message });
    }
}).WithTags("Planlama");

// Planlanan kuyuyu sil
app.MapDelete("/api/plans/{planId:int}", async (int planId, DrillingRepository repo) =>
{
    var deleted = await repo.DeletePlannedWellAsync(planId);
    return deleted ? Results.NoContent() : Results.NotFound(new { error = $"Plan bulunamadı: plan_id={planId}" });
}).WithTags("Planlama");

// 3B Offset Risk Raporu (Derinlik dilimi + Formasyon + NPT özeti)
app.MapGet("/api/plans/{planId:int}/risk-report", async (
    int planId,
    double hRadius = 1500.0,
    double vWindow = 75.0,
    double depthBin = 200.0,
    DrillingRepository repo = null!) =>
{
    var rows = (await repo.GetRiskReportAsync(planId, hRadius, vWindow, depthBin)).ToList();
    return Results.Ok(new
    {
        planId,
        parameters = new { horizontalRadiusM = hRadius, verticalWindowM = vWindow, depthBinM = depthBin },
        summary = new
        {
            riskZoneCount = rows.Count,
            totalMatchedEvents = rows.Sum(r => r.EventCount),
            totalHistoricalNptHours = Math.Round(rows.Sum(r => r.TotalNptHours), 1),
            highestRiskScore = rows.Count > 0 ? rows.Max(r => r.RiskScore) : 0.0,
            topFormation = rows.FirstOrDefault()?.FormationName ?? "-"
        },
        zones = rows
    });
}).WithTags("Risk Analizi");

// Eşleşen komşu risk olayları (GeoJSON FeatureCollection)
app.MapGet("/api/plans/{planId:int}/risk-events.geojson", async (
    int planId,
    double hRadius = 1500.0,
    double vWindow = 75.0,
    DrillingRepository repo = null!) =>
{
    var events = await repo.GetRiskEventsAsync(planId, hRadius, vWindow);
    var features = events.Select(e => new
    {
        type = "Feature",
        id = e.EventId,
        geometry = new { type = "Point", coordinates = new[] { e.Lon, e.Lat } },
        properties = new
        {
            e.EventId,
            e.WellName,
            e.WellboreName,
            reportDate = e.ReportDate.ToString("yyyy-MM-dd"),
            e.MdStartM,
            tvdssM = Math.Round(e.TvdssM, 1),
            e.PlanMdM,
            planTvdssM = Math.Round(e.PlanTvdssM, 1),
            e.HorizontalDistM,
            e.VerticalDiffM,
            e.IadcCode,
            e.EventType,
            e.Severity,
            e.NptHours,
            e.FormationName,
            e.RawDdrText,
            e.IsSynthetic
        }
    });

    return Results.Ok(new { type = "FeatureCollection", features });
}).WithTags("Risk Analizi");

// CRS ED50 -> TUREF / ETRS89 doğrulama kayıtları
app.MapGet("/api/audit/crs-verifications", async (DrillingRepository repo) =>
    Results.Ok(await repo.GetCrsVerificationsAsync())
).WithTags("Doğrulama");

// Federasyon (MSSQL tds_fdw + Oracle) birleşik maliyet görünümü
app.MapGet("/api/federation/npt-cost", async (DrillingRepository repo) =>
{
    var (enabled, rows) = await repo.GetFederationNptCostsAsync();
    return Results.Ok(new { federationEnabled = enabled, rows });
}).WithTags("Federasyon");

app.Run();
