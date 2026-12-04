<?php
declare(strict_types=1);
require __DIR__ . '/includes/bootstrap.php';

$sites = sites_with_risk();
$alerts = alerts_fetch(true);
$kpis = dashboard_kpis();

ob_start();
?>
<div class="d-flex justify-content-between align-items-start flex-wrap gap-3 mb-4">
    <div>
        <h1 class="h3 mb-1">Compliance Overview</h1>
        <p class="text-muted mb-0">Updated today <?= date('H:i') ?><?= mineguard_pdo() ? '' : ' · sample data (DB offline)' ?></p>
    </div>
    <div class="d-flex gap-2">
        <select class="form-select form-select-sm">
            <option>Period</option>
            <option>Last 7 days</option>
            <option>Last 30 days</option>
        </select>
        <?php if (user_can('upload_data')): ?>
            <a href="upload.php" class="btn btn-sm btn-primary" style="background:#0f766e;border-color:#0f766e">Upload data</a>
        <?php endif; ?>
    </div>
</div>

<div class="row g-3 mb-4">
    <div class="col-md-3 col-6"><div class="card kpi-card p-3"><small class="text-muted text-uppercase">Sites monitored</small><div class="display-6 fw-bold"><?= (int) $kpis['sites_monitored'] ?></div><small class="text-muted">Across all regions</small></div></div>
    <div class="col-md-3 col-6"><div class="card kpi-card p-3 border-danger-subtle"><small class="text-muted text-uppercase">High-risk sites</small><div class="display-6 fw-bold"><?= (int) $kpis['high_risk_sites'] ?></div><small class="text-muted">Need inspection</small></div></div>
    <div class="col-md-3 col-6"><div class="card kpi-card p-3"><small class="text-muted text-uppercase">Forecast exceedances</small><div class="display-6 fw-bold"><?= (int) $kpis['forecast_exceedances'] ?></div><small class="text-muted">Next 7 days</small></div></div>
    <div class="col-md-3 col-6"><div class="card kpi-card p-3 border-warning-subtle"><small class="text-muted text-uppercase">Open alerts</small><div class="display-6 fw-bold"><?= (int) $kpis['open_alerts'] ?></div><small class="text-muted"><?= (int) $kpis['unacknowledged_alerts'] ?> unacknowledged</small></div></div>
</div>

<div class="row g-3">
    <div class="col-lg-7">
        <div class="card p-3 mb-3">
            <h2 class="h5 mb-2">Site risk map</h2>
            <div id="siteMap"></div>
        </div>
        <div class="card p-3">
            <h2 class="h5 mb-3">Site risk ranking</h2>
            <div class="table-responsive">
                <table class="table table-sm align-middle mb-0">
                    <thead><tr><th>Site</th><th>Risk score</th><th>Top factor</th><th></th></tr></thead>
                    <tbody>
                    <?php foreach (array_slice($sites, 0, 6) as $site): ?>
                        <tr>
                            <td><a href="site.php?id=<?= e($site['code']) ?>"><?= e($site['name']) ?></a></td>
                            <td><span class="<?= risk_badge_class($site['risk_level']) ?>"><?= e($site['risk_level']) ?></span> <span class="text-muted small"><?= number_format((float) $site['risk_score'], 2) ?></span></td>
                            <td><?= e($site['top_factor']) ?></td>
                            <td class="text-end"><a href="site.php?id=<?= e($site['code']) ?>">›</a></td>
                        </tr>
                    <?php endforeach; ?>
                    </tbody>
                </table>
            </div>
        </div>
    </div>
    <div class="col-lg-5">
        <div class="card p-3">
            <div class="d-flex justify-content-between mb-3"><h2 class="h5 mb-0">Recent alerts</h2><a href="alerts.php" class="small">View all</a></div>
            <ul class="list-unstyled mb-3">
                <?php foreach (array_slice($alerts, 0, 3) as $alert): ?>
                    <li class="border-bottom py-2">
                        <span class="<?= risk_badge_class($alert['severity']) ?>"><?= e($alert['severity']) ?></span>
                        <strong><?= e($alert['site_name']) ?></strong>
                        <div class="small text-muted"><?= e($alert['title']) ?></div>
                    </li>
                <?php endforeach; ?>
            </ul>
            <div class="bg-light rounded p-2 small">
                <strong>Risk levels</strong><br>High above 0.70 · Medium 0.40 to 0.70 · Low below 0.40
            </div>
        </div>
    </div>
</div>
<?php
$content = ob_get_clean();
$mapSites = json_encode(array_map(fn ($s) => [
    'name' => $s['name'], 'lat' => (float) $s['lat'], 'lng' => (float) $s['lng'],
    'level' => $s['risk_level'], 'code' => $s['code'],
], array_filter($sites, fn ($s) => $s['lat'] && $s['lng'])));
$extraScripts = <<<HTML
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script>
const sites = {$mapSites};
const map = L.map('siteMap').setView([16.2, 120.4], 8);
L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 18 }).addTo(map);
const colors = { High: '#dc2626', Medium: '#d97706', Low: '#059669' };
sites.forEach(s => L.circleMarker([s.lat, s.lng], { radius: 10, color: colors[s.level] || '#64748b', fillOpacity: 0.8 })
  .bindPopup('<a href="site.php?id=' + s.code + '">' + s.name + '</a>').addTo(map));
</script>
HTML;
render_page('Dashboard', 'Home / Dashboard', $content, $extraScripts);
