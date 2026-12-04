<?php
declare(strict_types=1);
require __DIR__ . '/includes/bootstrap.php';

$code = $_GET['id'] ?? '01';
$tab = $_GET['tab'] ?? 'overview';
$site = find_site_by_code($code) ?? find_site_by_code('01');
$siteId = (int) ($site['id'] ?? 0);
$prediction = $siteId ? latest_prediction_for_site($siteId) : null;
$classifier = (float) ($prediction['classifier_prob'] ?? 0.79);
$lstm = (float) ($prediction['lstm_exceedance_prob'] ?? 0.88);
$fused = (float) ($prediction['final_score'] ?? $site['risk_score']);
$shap = $prediction['explanation'] ?? array_map(fn ($f) => ['name' => $f['name'], 'value' => $f['value']], sample_shap_factors());
$chart = sample_tss_chart();
$tssLimit = 50;
$pdo = mineguard_pdo();
if ($pdo) {
    $lim = $pdo->query("SELECT max_value FROM parameter_thresholds WHERE parameter_key = 'tss_mg_l'")->fetchColumn();
    if ($lim !== false) {
        $tssLimit = (float) $lim;
    }
}
$history = $siteId ? monitoring_history_for_site($siteId) : [];
$inspections = $siteId ? inspections_for_site($siteId) : [];
$violations = $siteId ? violations_for_site($siteId) : [];

function tab_link(string $code, string $name, string $current): string
{
    $active = $name === $current ? 'active' : '';
    return '<li class="nav-item"><a class="nav-link ' . $active . '" href="site.php?id=' . e($code) . '&tab=' . e($name) . '">' . ucfirst($name) . '</a></li>';
}

ob_start();
?>
<div class="d-flex justify-content-between flex-wrap gap-3 mb-3">
    <div>
        <h1 class="h3 mb-1"><?= e($site['name']) ?></h1>
        <p class="text-muted mb-0">Risk fusion &amp; explanation</p>
    </div>
    <div class="d-flex gap-2">
        <button class="btn btn-outline-secondary btn-sm">Log corrective action</button>
        <?php if (user_can('generate_reports')): ?>
            <a href="reports.php" class="btn btn-sm btn-primary" style="background:#0f766e;border-color:#0f766e">Generate report</a>
        <?php endif; ?>
    </div>
</div>
<ul class="nav nav-tabs mb-3">
    <?= tab_link($code, 'overview', $tab) ?>
    <?= tab_link($code, 'parameters', $tab) ?>
    <?= tab_link($code, 'inspections', $tab) ?>
    <?= tab_link($code, 'history', $tab) ?>
</ul>

<?php if ($tab === 'parameters'): ?>
    <div class="card p-3">
        <h2 class="h5">Monitoring parameters (recent records)</h2>
        <?php if (!$history): ?><p class="text-muted">No records yet. Upload data for this site.</p><?php else: ?>
        <div class="table-responsive">
            <table class="table table-sm">
                <thead><tr><th>Recorded</th><th>Source</th><th>pH</th><th>TSS</th><th>Turbidity</th><th>PM10</th><th>Tailings</th><th>Rainfall</th></tr></thead>
                <tbody>
                <?php foreach ($history as $row): ?>
                    <tr>
                        <td><?= e($row['recorded_at']) ?></td>
                        <td><?= e($row['source']) ?></td>
                        <td><?= e((string) ($row['ph'] ?? '—')) ?></td>
                        <td><?= e((string) ($row['tss_mg_l'] ?? '—')) ?></td>
                        <td><?= e((string) ($row['turbidity_ntu'] ?? '—')) ?></td>
                        <td><?= e((string) ($row['pm10'] ?? '—')) ?></td>
                        <td><?= e((string) ($row['tailings_level'] ?? '—')) ?></td>
                        <td><?= e((string) ($row['rainfall_mm'] ?? '—')) ?></td>
                    </tr>
                <?php endforeach; ?>
                </tbody>
            </table>
        </div>
        <?php endif; ?>
    </div>
<?php elseif ($tab === 'inspections'): ?>
    <div class="card p-3">
        <h2 class="h5">Inspections</h2>
        <?php if (!$inspections): ?><p class="text-muted">No inspection records.</p><?php else: ?>
            <ul class="list-group list-group-flush">
                <?php foreach ($inspections as $in): ?>
                    <li class="list-group-item"><strong><?= e($in['inspected_at']) ?></strong><br><?= e($in['result'] ?? '') ?></li>
                <?php endforeach; ?>
            </ul>
        <?php endif; ?>
    </div>
<?php elseif ($tab === 'history'): ?>
    <div class="card p-3">
        <h2 class="h5">Compliance history</h2>
        <?php if (!$violations): ?><p class="text-muted">No violations on record.</p><?php else: ?>
            <table class="table table-sm">
                <thead><tr><th>Date</th><th>Parameter</th><th>Description</th><th>Corrective action</th></tr></thead>
                <tbody>
                <?php foreach ($violations as $v): ?>
                    <tr>
                        <td><?= e($v['violation_date']) ?></td>
                        <td><?= e($v['parameter'] ?? '') ?></td>
                        <td><?= e($v['description'] ?? '') ?></td>
                        <td><?= e($v['corrective_action_status'] ?? '') ?></td>
                    </tr>
                <?php endforeach; ?>
                </tbody>
            </table>
        <?php endif; ?>
    </div>
<?php else: ?>
<div class="alert alert-warning py-2">Recommended action: schedule an inspection and review sediment pond controls before forecast exceedance.</div>
<div class="row g-3 mb-3">
    <div class="col-md-4"><div class="card p-3 border-danger-subtle"><small class="text-muted">Final risk score</small><div class="fs-3 fw-bold"><?= number_format($fused, 2) ?> <span class="<?= risk_badge_class($site['risk_level']) ?>"><?= e($site['risk_level']) ?></span></div></div></div>
    <div class="col-md-4"><div class="card p-3"><small class="text-muted">Classifier (Random Forest)</small><div class="fs-3 fw-bold"><?= number_format($classifier, 2) ?></div></div></div>
    <div class="col-md-4"><div class="card p-3"><small class="text-muted">LSTM exceedance probability</small><div class="fs-3 fw-bold"><?= number_format($lstm, 2) ?></div></div></div>
</div>
<div class="row g-3">
    <div class="col-lg-7">
        <div class="card p-3">
            <h2 class="h5">Total suspended solids</h2>
            <p class="text-muted small">Regulatory limit: <?= $tssLimit ?> mg/L</p>
            <canvas id="tssChart" height="120"></canvas>
        </div>
    </div>
    <div class="col-lg-5">
        <div class="card p-3">
            <h2 class="h5">Why this score</h2>
            <?php foreach ($shap as $factor): ?>
                <div class="mb-2">
                    <div class="d-flex justify-content-between small"><span><?= e($factor['name']) ?></span><span><?= number_format((float) $factor['value'], 2) ?></span></div>
                    <div class="shap-bar"><span style="width:<?= min(100, (int)((float)$factor['value'] * 100)) ?>%"></span></div>
                </div>
            <?php endforeach; ?>
        </div>
    </div>
</div>
<?php endif; ?>
<?php
$content = ob_get_clean();
$extraScripts = '';
if ($tab === 'overview') {
    $labels = json_encode(array_column($chart, 'day'));
    $actual = json_encode(array_column($chart, 'actual'));
    $forecast = json_encode(array_column($chart, 'forecast'));
    $limit = json_encode(array_fill(0, count($chart), $tssLimit));
    $extraScripts = <<<HTML
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
<script>
new Chart(document.getElementById('tssChart'), {
  type: 'line',
  data: {
    labels: {$labels},
    datasets: [
      { label: 'Actual', data: {$actual}, borderColor: '#0f766e', tension: 0.2 },
      { label: 'LSTM forecast', data: {$forecast}, borderColor: '#0f766e', borderDash: [6,4], tension: 0.2 },
      { label: 'Limit', data: {$limit}, borderColor: '#dc2626', borderDash: [4,4], pointRadius: 0 }
    ]
  },
  options: { scales: { y: { suggestedMin: 35, suggestedMax: 70 } } }
});
</script>
HTML;
}
render_page($site['name'], 'Mining Sites / ' . $site['name'], $content, $extraScripts);
