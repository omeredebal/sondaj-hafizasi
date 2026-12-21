namespace SondajHafizasi.Api.Models;

public sealed record FieldDto(
    int FieldId,
    string FieldCode,
    string Name,
    string CountryCode,
    string RegionCode,
    int AnalysisSrid,
    double CenterLon,
    double CenterLat,
    string? Description,
    bool IsSynthetic,
    int WellCount,
    int EventCount,
    double TotalNptHours
);

public sealed record WellSummaryDto(
    int WellId,
    int FieldId,
    string Uwi,
    string WellName,
    string OperatorName,
    string? RigCode,
    double RkbElevationM,
    int RawSrid,
    int AnalysisSrid,
    double Lon,
    double Lat,
    bool IsSynthetic,
    int EventCount,
    double TotalNptHours,
    string? TrajectoryGeoJson
);

public sealed record PlannedWellDto(
    int PlanId,
    int FieldId,
    string FieldCode,
    string PlanName,
    string? Description,
    double RkbElevationM,
    int AnalysisSrid,
    double MinMdM,
    double MaxMdM,
    string TrajectoryGeoJson
);

public sealed record RiskReportRowDto(
    double TvdssBinStartM,
    double TvdssBinEndM,
    string FormationName,
    string EventType,
    long OffsetWellCount,
    long EventCount,
    double TotalNptHours,
    double AvgNptHours,
    double MinHorizontalDistM,
    string MaxSeverity,
    double RiskScore
);

public sealed record RiskEventDto(
    long EventId,
    string WellName,
    string WellboreName,
    DateTime ReportDate,
    double MdStartM,
    double TvdssM,
    double PlanMdM,
    double PlanTvdssM,
    double HorizontalDistM,
    double VerticalDiffM,
    string? IadcCode,
    string EventType,
    string Severity,
    double NptHours,
    string FormationName,
    string RawDdrText,
    double Lon,
    double Lat,
    bool IsSynthetic
);

public sealed record SurveyStationInput(double MdM, double IncDeg, double AziDeg);

public sealed record CreatePlanRequest(
    int FieldId,
    string PlanName,
    string? Description,
    double RkbElevationM,
    double SurfaceLon,
    double SurfaceLat,
    List<SurveyStationInput> Stations
);

public sealed record CrsVerificationDto(
    int SourceSrid,
    int TargetSrid,
    string ControlPoint,
    double DeltaEastingM,
    double DeltaNorthingM,
    double RadialDiffM,
    string? Notes
);

public sealed record FederationCostDto(
    string FieldCode,
    string WellName,
    string EventType,
    string? FormationName,
    long EventCount,
    decimal TotalNptHours,
    string? RigCode,
    decimal? DayRateUsd,
    decimal? EstimatedNptCostUsd,
    decimal? AfeBudgetUsd,
    string? LicenseNo
);
