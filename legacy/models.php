<?php
declare(strict_types=1);
require __DIR__ . '/includes/bootstrap.php';

$syncMsg = '';
if ($_SERVER['REQUEST_METHOD'] === 'POST' && isset($_POST['sync_metrics']) && user_can('manage_models')) {
    $path = __DIR__ . '/ml-service/models/metrics.json';
    $syncMsg = sync_model_metrics_from_json($path) ? 'Synced metrics from ml-service/models/metrics.json' : 'Sync failed — run train_models.py first.';
}

$models = models_from_db();
$lstm = lstm_metrics_from_db();

ob_start();
?>
<div class="d-flex justify-content-between flex-wrap gap-3 mb-4">
    <div><h1 class="h3 mb-1">Model Comparison</h1><p class="text-muted mb-0">From model_versions table when DB connected</p></div>
    <?php if (user_can('manage_models')): ?>
    <div class="d-flex gap-2 align-items-center flex-wrap">
        <code class="small">python ml-service/train_models.py</code>
        <form method="post" class="d-inline"><button type="submit" name="sync_metrics" value="1" class="btn btn-primary btn-sm" style="background:#0f766e;border-color:#0f766e">Sync metrics to DB</button></form>
    </div>
    <?php endif; ?>
</div>
<?php if ($syncMsg): ?><div class="alert alert-info py-2"><?= e($syncMsg) ?></div><?php endif; ?>
<div class="card p-3 mb-3">
    <table class="table align-middle">
        <thead><tr><th>Model</th><th>Accuracy</th><th>Precision</th><th>Recall</th><th>F1</th><th>ROC-AUC</th></tr></thead>
        <tbody>
        <?php foreach ($models as $m): ?>
            <tr class="<?= $m['best'] ? 'table-success' : '' ?>">
                <td><strong><?= e($m['name']) ?></strong><?php if ($m['best']): ?> <span class="badge text-bg-success">Best</span><?php endif; ?></td>
                <td><?= number_format($m['accuracy'], 2) ?></td>
                <td><?= number_format($m['precision'], 2) ?></td>
                <td><?= number_format($m['recall'], 2) ?></td>
                <td><?= number_format($m['f1'], 2) ?></td>
                <td><?= number_format($m['roc_auc'], 2) ?></td>
            </tr>
        <?php endforeach; ?>
        </tbody>
    </table>
</div>
<div class="row g-3">
    <div class="col-md-6"><div class="card p-3"><h2 class="h5">LSTM RMSE</h2><div class="fs-3 fw-bold"><?= number_format($lstm['rmse'], 1) ?> mg/L</div></div></div>
    <div class="col-md-6"><div class="card p-3"><h2 class="h5">LSTM MAE</h2><div class="fs-3 fw-bold"><?= number_format($lstm['mae'], 1) ?> mg/L</div></div></div>
</div>
<?php
render_page('Model Comparison', 'Home / Model Comparison', ob_get_clean());
