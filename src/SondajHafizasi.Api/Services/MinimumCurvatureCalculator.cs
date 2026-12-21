using System.Globalization;
using SondajHafizasi.Api.Models;

namespace SondajHafizasi.Api.Services;

/// <summary>
/// Yeni planlanan kuyu sapma istasyonlarından Minimum Eğrilik (Minimum Curvature)
/// yöntemiyle PostGIS LINESTRING ZM (Z = -TVDSS, M = MD) WKT üretir.
/// </summary>
public static class MinimumCurvatureCalculator
{
    public static (string WktZm, double MinMd, double MaxMd) BuildLineStringZmWkt(
        IReadOnlyList<SurveyStationInput> stations,
        double surfaceEastingM,
        double surfaceNorthingM,
        double rkbElevationM)
    {
        if (stations.Count < 2)
            throw new ArgumentException("Planlanan kuyu için en az 2 sapma istasyonu gereklidir.");

        var ordered = stations.OrderBy(s => s.MdM).ToList();
        var inv = CultureInfo.InvariantCulture;
        var coords = new List<string>(ordered.Count);

        double nCum = 0.0;
        double eCum = 0.0;
        double tvdCum = ordered[0].MdM;

        coords.Add(FormatCoord(surfaceEastingM, surfaceNorthingM, rkbElevationM - tvdCum, ordered[0].MdM, inv));

        for (int idx = 1; idx < ordered.Count; idx++)
        {
            var prev = ordered[idx - 1];
            var curr = ordered[idx];
            double dmd = curr.MdM - prev.MdM;
            if (dmd <= 0)
                throw new ArgumentException($"MD kesin monoton artmalıdır: {prev.MdM} -> {curr.MdM}");

            double i1 = prev.IncDeg * Math.PI / 180.0;
            double i2 = curr.IncDeg * Math.PI / 180.0;
            double a1 = prev.AziDeg * Math.PI / 180.0;
            double a2 = curr.AziDeg * Math.PI / 180.0;

            double cosBeta = Math.Cos(i2 - i1) - Math.Sin(i1) * Math.Sin(i2) * (1.0 - Math.Cos(a2 - a1));
            cosBeta = Math.Clamp(cosBeta, -1.0, 1.0);
            double beta = Math.Acos(cosBeta);
            double rf = beta < 1e-7 ? 1.0 : (2.0 / beta) * Math.Tan(beta / 2.0);

            nCum += (dmd / 2.0) * (Math.Sin(i1) * Math.Cos(a1) + Math.Sin(i2) * Math.Cos(a2)) * rf;
            eCum += (dmd / 2.0) * (Math.Sin(i1) * Math.Sin(a1) + Math.Sin(i2) * Math.Sin(a2)) * rf;
            tvdCum += (dmd / 2.0) * (Math.Cos(i1) + Math.Cos(i2)) * rf;

            double x = surfaceEastingM + eCum;
            double y = surfaceNorthingM + nCum;
            double z = rkbElevationM - tvdCum; // -TVDSS
            coords.Add(FormatCoord(x, y, z, curr.MdM, inv));
        }

        string wkt = $"LINESTRING ZM ({string.Join(", ", coords)})";
        return (wkt, ordered[0].MdM, ordered[^1].MdM);
    }

    private static string FormatCoord(double x, double y, double z, double m, CultureInfo inv)
        => string.Format(inv, "{0:F3} {1:F3} {2:F3} {3:F3}", x, y, z, m);
}
