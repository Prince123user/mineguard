<?php
declare(strict_types=1);
require __DIR__ . '/includes/bootstrap.php';

$rows = forecasts_from_db();
if ($rows === []) {
    $rows = [
        ['site_code' => '01', 'site_name' => 'Mine Site 01', 'parameter' => 'TSS', 'exceedance_probability' => 0.88, 'earliest' => 'Day 5'],
    ];
}

ob_start();
?>
<div class="d-flex justify-content-between mb-4">
    <div><h1 class="h3 mb-1">Forecasts</h1><p class="text-muted mb-0">From forecasts table / LSTM service</p></div>
</div>
<div class="card p-3">
    <table class="table align-middle">
        <thead><tr><th>Site</th><th>Parameter</th><th>Exceedance probability</th><th></th></tr></thead>
        <tbody>
        <?php foreach ($rows as $row):
            $prob = (float) ($row['exceedance_probability'] ?? 0);
            $level = $prob >= 0.7 ? 'High' : ($prob >= 0.4 ? 'Medium' : 'Low');
            $code = $row['site_code'] ?? '01';
        ?>
            <tr>
                <td><a href="site.php?id=<?= e($code) ?>"><?= e($row['site_name'] ?? 'Site') ?></a></td>
                <td><?= e($row['parameter'] ?? 'TSS') ?></td>
                <td><span class="<?= risk_badge_class($level) ?>"><?= e($level) ?></span> <?= number_format($prob, 2) ?></td>
                <td class="text-end"><a href="site.php?id=<?= e($code) ?>">View chart ›</a></td>
            </tr>
        <?php endforeach; ?>
        </tbody>
    </table>
</div>
<?php
render_page('Forecasts', 'Home / Forecasts', ob_get_clean());
