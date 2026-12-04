<?php
declare(strict_types=1);

final class ReportGenerator
{
    public static function storageDir(): string
    {
        $dir = __DIR__ . '/../storage/reports';
        if (!is_dir($dir)) {
            mkdir($dir, 0755, true);
        }
        return $dir;
    }

    /** @return array{id: int, path: string, title: string}|null */
    public static function generate(string $title, ?int $siteId, string $format, int $userId): ?array
    {
        $pdo = mineguard_pdo();
        if (!$pdo) {
            return null;
        }
        $safeName = preg_replace('/[^a-zA-Z0-9_-]+/', '_', $title) ?: 'report';
        $ext = strtolower($format) === 'excel' ? 'csv' : 'html';
        $filename = $safeName . '_' . date('Ymd_His') . '.' . $ext;
        $path = self::storageDir() . DIRECTORY_SEPARATOR . $filename;

        $site = null;
        if ($siteId) {
            $stmt = $pdo->prepare('SELECT * FROM mining_sites WHERE id = ?');
            $stmt->execute([$siteId]);
            $site = $stmt->fetch();
        }

        $body = self::buildReportBody($site, $title);
        if ($ext === 'csv') {
            file_put_contents($path, self::buildCsv($site));
            $dbFormat = 'Excel';
        } else {
            file_put_contents($path, $body);
            $dbFormat = 'PDF';
        }

        $stmt = $pdo->prepare(
            'INSERT INTO reports (site_id, title, format, file_path, generated_by) VALUES (?, ?, ?, ?, ?)'
        );
        $stmt->execute([$siteId, $title, $dbFormat, 'storage/reports/' . $filename, $userId]);
        $id = (int) $pdo->lastInsertId();
        audit_log('report_generated', 'report', (string) $id, ['format' => $dbFormat]);

        return ['id' => $id, 'path' => $path, 'title' => $title];
    }

    private static function buildReportBody(?array $site, string $title): string
    {
        $siteName = $site['name'] ?? 'All sites';
        $kpis = dashboard_kpis();
        $html = '<!DOCTYPE html><html><head><meta charset="utf-8"><title>' . htmlspecialchars($title) . '</title></head><body>';
        $html .= '<h1>MineGuard Compliance Risk Report</h1>';
        $html .= '<p><strong>' . htmlspecialchars($title) . '</strong></p>';
        $html .= '<p>Site: ' . htmlspecialchars($siteName) . '</p>';
        $html .= '<p>Generated: ' . date('Y-m-d H:i') . '</p>';
        $html .= '<hr><h2>Risk summary</h2><ul>';
        $html .= '<li>Sites monitored: ' . (int) $kpis['sites_monitored'] . '</li>';
        $html .= '<li>High-risk sites: ' . (int) $kpis['high_risk_sites'] . '</li>';
        $html .= '<li>Open alerts: ' . (int) $kpis['open_alerts'] . '</li></ul>';
        $html .= '<p><em>Decision support only. Not a legal finding.</em></p></body></html>';
        return $html;
    }

    private static function buildCsv(?array $site): string
    {
        $lines = ["section,metric,value"];
        $lines[] = 'summary,site,' . ($site['name'] ?? 'All sites');
        foreach (sites_with_risk() as $s) {
            if ($site && ($s['code'] ?? '') !== ($site['code'] ?? '')) {
                continue;
            }
            $lines[] = 'site,' . $s['name'] . ',' . ($s['risk_level'] ?? '') . ' (' . ($s['risk_score'] ?? '') . ')';
        }
        return implode("\n", $lines) . "\n";
    }

    public static function recentReports(): array
    {
        $pdo = mineguard_pdo();
        if (!$pdo) {
            return [];
        }
        return $pdo->query(
            'SELECT id, title, format, file_path, created_at FROM reports ORDER BY created_at DESC LIMIT 10'
        )->fetchAll();
    }
}
