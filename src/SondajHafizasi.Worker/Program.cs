using SondajHafizasi.Worker;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddSignalR();
builder.Services.AddCors(opts =>
{
    opts.AddDefaultPolicy(p => p.SetIsOriginAllowed(_ => true).AllowAnyHeader().AllowAnyMethod().AllowCredentials());
});
builder.Services.AddHostedService<RabbitMqTelemetryConsumer>();

var app = builder.Build();
app.UseCors();
app.MapGet("/health", () => Results.Ok(new { status = "healthy", service = "realtime-worker" }));
app.MapHub<DrillingAlertHub>("/hubs/alerts");
app.Run();
