using Dapper;
using Npgsql;
using SondajHafizasi.Api.Models;

namespace SondajHafizasi.Api.Services;

public sealed class DrillingRepository
{
    private readonly string _connectionString;

    public DrillingRepository(IConfiguration configuration)
    {
        _connectionString = configuration.GetConnectionString("PostGIS")
            ?? throw new InvalidOperationException("ConnectionStrings:PostGIS tanımlı değil.");
        DefaultTypeMap.MatchNamesWithUnderscores = true;
    }

    private NpgsqlConnection OpenConnection() => new(_connectionString);

    public async Task<object> CheckHealthAsync()
    {
        await using var conn = OpenConnection();
        var version = await conn.ExecuteScalarAsync<string>("SELECT PostGIS_Full_Version();");
        var eventCount = await conn.ExecuteScalarAsync<long>("SELECT COUNT(*) FROM core.drilling_events;");
        var wellCount = await conn.ExecuteScalarAsync<long>("SELECT COUNT(*) FROM core.wells;");
        return new
        {
            status = "healthy",
            database = "connected",
            postgis = version?.Split(' ').Take(2) is { } parts ? string.Join(" ", parts) : "PostGIS",
            wellCount,
            eventCount,
            timestampUtc = DateTime.UtcNow
        };
    }

    public async Task<IEnumerable<FieldDto>> GetFieldsAsync()
    {
        const string sql = """
            SELECT
                f.field_id,
                f.field_code,
                f.name,
                f.country_code,
                f.region_code,
                f.analysis_srid,
                f.center_lon,
                f.center_lat,
                f.description,
                f.is_synthetic,
                COUNT(DISTINCT w.well_id)::INT AS well_count,
                COUNT(DISTINCT e.event_id)::INT AS event_count,
                COALESCE(ROUND(SUM(e.npt_hours)::numeric, 1), 0)::DOUBLE PRECISION AS total_npt_hours
            FROM core.fields f
            LEFT JOIN core.wells w ON w.field_id = f.field_id
            LEFT JOIN core.drilling_events e ON e.field_id = f.field_id
            GROUP BY f.field_id
            ORDER BY f.is_synthetic DESC, f.field_id ASC;
            """;
        await using var conn = OpenConnection();
        return await conn.QueryAsync<FieldDto>(sql);
    }

    public async Task<IEnumerable<WellSummaryDto>> GetWellsByFieldAsync(int fieldId)
    {
        const string sql = """
            SELECT
                w.well_id,
                w.field_id,
                w.uwi,
                w.well_name,
                w.operator_name,
                w.rig_code,
                w.rkb_elevation_m,
                w.raw_srid,
                w.analysis_srid,
                ST_X(w.surface_geom_4326) AS lon,
                ST_Y(w.surface_geom_4326) AS lat,
                w.is_synthetic,
                COUNT(e.event_id)::INT AS event_count,
                COALESCE(ROUND(SUM(e.npt_hours)::numeric, 1), 0)::DOUBLE PRECISION AS total_npt_hours,
                ST_AsGeoJSON(traj.geom_2d_4326) AS trajectory_geo_json
            FROM core.wells w
            LEFT JOIN core.wellbores wb ON wb.well_id = w.well_id
            LEFT JOIN core.drilling_events e ON e.wellbore_id = wb.wellbore_id
            LEFT JOIN LATERAL (
                SELECT t.geom_2d_4326
                FROM core.wellbores wb2
                JOIN core.trajectories t ON t.wellbore_id = wb2.wellbore_id
                WHERE wb2.well_id = w.well_id
                ORDER BY wb2.wellbore_id ASC
                LIMIT 1
            ) traj ON TRUE
            WHERE w.field_id = @FieldId
            GROUP BY w.well_id, traj.geom_2d_4326
            ORDER BY w.well_name;
            """;
        await using var conn = OpenConnection();
        return await conn.QueryAsync<WellSummaryDto>(sql, new { FieldId = fieldId });
    }

    public async Task<IEnumerable<PlannedWellDto>> GetPlannedWellsAsync(int? fieldId)
    {
        const string sql = """
            SELECT
                pw.plan_id,
                pw.field_id,
                f.field_code,
                pw.plan_name,
                pw.description,
                pw.rkb_elevation_m,
                pw.analysis_srid,
                pw.min_md_m,
                pw.max_md_m,
                ST_AsGeoJSON(pw.geom_2d_4326) AS trajectory_geo_json
            FROM core.planned_wells pw
            JOIN core.fields f ON f.field_id = pw.field_id
            WHERE (@FieldId IS NULL OR pw.field_id = @FieldId)
            ORDER BY pw.plan_name ASC;
            """;
        await using var conn = OpenConnection();
        return await conn.QueryAsync<PlannedWellDto>(sql, new { FieldId = fieldId });
    }

    public async Task<IEnumerable<RiskReportRowDto>> GetRiskReportAsync(
        int planId, double hRadiusM, double vWindowM, double depthBinM)
    {
        const string sql = """
            SELECT *
            FROM core.analyze_planned_well_risk(@PlanId, @HRadiusM, @VWindowM, 25.0, @DepthBinM);
            """;
        await using var conn = OpenConnection();
        return await conn.QueryAsync<RiskReportRowDto>(sql, new
        {
            PlanId = planId,
            HRadiusM = hRadiusM,
            VWindowM = vWindowM,
            DepthBinM = depthBinM
        });
    }

    public async Task<IEnumerable<RiskEventDto>> GetRiskEventsAsync(
        int planId, double hRadiusM, double vWindowM)
    {
        const string sql = """
            SELECT *
            FROM core.get_planned_well_risk_events(@PlanId, @HRadiusM, @VWindowM, 25.0);
            """;
        await using var conn = OpenConnection();
        return await conn.QueryAsync<RiskEventDto>(sql, new
        {
            PlanId = planId,
            HRadiusM = hRadiusM,
            VWindowM = vWindowM
        });
    }

    public async Task<PlannedWellDto> CreatePlannedWellAsync(CreatePlanRequest req)
    {
        await using var conn = OpenConnection();
        var field = await conn.QuerySingleOrDefaultAsync<(int AnalysisSrid, string FieldCode)>(
            "SELECT analysis_srid, field_code FROM core.fields WHERE field_id = @FieldId;",
            new { req.FieldId });

        if (field.AnalysisSrid == 0)
            throw new KeyNotFoundException($"Saha bulunamadı: field_id={req.FieldId}");

        // Yüzey (lon, lat) -> sahanın yerel metrik analiz SRID'i (PostGIS ST_Transform)
        var localPt = await conn.QuerySingleAsync<(double X, double Y)>(
            """
            SELECT
                ST_X(ST_Transform(ST_SetSRID(ST_MakePoint(@Lon, @Lat), 4326), @Srid)) AS x,
                ST_Y(ST_Transform(ST_SetSRID(ST_MakePoint(@Lon, @Lat), 4326), @Srid)) AS y;
            """,
            new { Lon = req.SurfaceLon, Lat = req.SurfaceLat, Srid = field.AnalysisSrid });

        var (wktZm, minMd, maxMd) = MinimumCurvatureCalculator.BuildLineStringZmWkt(
            req.Stations, localPt.X, localPt.Y, req.RkbElevationM);

        const string insertSql = """
            INSERT INTO core.planned_wells (
                field_id, plan_name, description, rkb_elevation_m, analysis_srid,
                geom_zm, geom_2d_4326, min_md_m, max_md_m
            )
            VALUES (
                @FieldId, @PlanName, @Description, @RkbElevationM, @Srid,
                ST_SetSRID(ST_GeomFromText(@WktZm), @Srid),
                ST_Transform(ST_Force2D(ST_SetSRID(ST_GeomFromText(@WktZm), @Srid)), 4326),
                @MinMd, @MaxMd
            )
            RETURNING
                plan_id, field_id, @FieldCode AS field_code, plan_name, description,
                rkb_elevation_m, analysis_srid, min_md_m, max_md_m,
                ST_AsGeoJSON(geom_2d_4326) AS trajectory_geo_json;
            """;

        return await conn.QuerySingleAsync<PlannedWellDto>(insertSql, new
        {
            req.FieldId,
            req.PlanName,
            req.Description,
            req.RkbElevationM,
            Srid = field.AnalysisSrid,
            WktZm = wktZm,
            MinMd = minMd,
            MaxMd = maxMd,
            FieldCode = field.FieldCode
        });
    }

    public async Task<bool> DeletePlannedWellAsync(int planId)
    {
        await using var conn = OpenConnection();
        var affected = await conn.ExecuteAsync(
            "DELETE FROM core.planned_wells WHERE plan_id = @PlanId;",
            new { PlanId = planId });
        return affected > 0;
    }

    public async Task<IEnumerable<CrsVerificationDto>> GetCrsVerificationsAsync()
    {
        const string sql = """
            SELECT DISTINCT ON (source_srid, target_srid)
                source_srid, target_srid, control_point,
                delta_easting_m, delta_northing_m, radial_diff_m, notes
            FROM audit.crs_verification_log
            ORDER BY source_srid, target_srid, check_id DESC;
            """;
        await using var conn = OpenConnection();
        return await conn.QueryAsync<CrsVerificationDto>(sql);
    }

    public async Task<(bool Enabled, IEnumerable<FederationCostDto> Rows)> GetFederationNptCostsAsync()
    {
        await using var conn = OpenConnection();
        var viewExists = await conn.ExecuteScalarAsync<bool>(
            """
            SELECT EXISTS (
                SELECT 1 FROM information_schema.views
                WHERE table_schema = 'federation' AND table_name = 'v_npt_financial_impact'
            );
            """);

        if (!viewExists)
            return (false, Array.Empty<FederationCostDto>());

        const string sql = """
            SELECT field_code, well_name, event_type, formation_name, event_count,
                   total_npt_hours, rig_code, day_rate_usd, estimated_npt_cost_usd,
                   afe_budget_usd, license_no
            FROM federation.v_npt_financial_impact
            LIMIT 50;
            """;
        var rows = await conn.QueryAsync<FederationCostDto>(sql);
        return (true, rows);
    }
}
