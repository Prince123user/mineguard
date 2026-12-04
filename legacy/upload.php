<?php
declare(strict_types=1);
require __DIR__ . '/includes/bootstrap.php';
require_permission('upload_data');
require_once __DIR__ . '/includes/UploadValidator.php';
require_once __DIR__ . '/includes/prediction_service.php';

$message = '';
$error = '';
$validationRows = [];
$issueCount = 0;
$validator = new UploadValidator();

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    $action = $_POST['action'] ?? 'validate';
    $hasFile = isset($_FILES['data_file']['tmp_name']) && is_uploaded_file($_FILES['data_file']['tmp_name']);
    if ($hasFile) {
        $parsed = $validator->validateCsvFile($_FILES['data_file']);
        if (isset($parsed['error'])) {
            $error = $parsed['error'];
            $parsed = $validator->validateManual($_POST);
        }
    } else {
        $parsed = $validator->validateManual($_POST);
    }
    $validationRows = $parsed['rows'];
    $issueCount = count(array_filter($validationRows, fn ($r) => $r['status'] !== 'Valid'));

    if ($action === 'predict' && !$validator->hasBlockingIssues($validationRows)) {
        $siteCode = $_POST['site_id'] ?? '01';
        $siteId = site_id_by_code($siteCode);
        if (!$siteId) {
            $error = 'Unknown site.';
        } else {
            $recordId = monitoring_insert($siteId, $parsed['fields'], isset($_FILES['data_file']['tmp_name']) ? 'upload' : 'manual');
            $result = run_prediction_for_record($siteId, $parsed['fields'], $recordId ?: null);
            $src = $result['source'] ?? 'ml_service';
            $message = sprintf(
                'Saved record #%d · Prediction: %s (score %s) · source: %s',
                $recordId,
                $result['risk_level'] ?? '?',
                $result['final_score'] ?? '?',
                $src
            );
        }
    } elseif ($action === 'predict') {
        $error = 'Fix validation issues before running prediction.';
    }
} else {
    $validationRows = $validator->validateManual([])['rows'];
    $issueCount = count(array_filter($validationRows, fn ($r) => $r['status'] !== 'Valid'));
}

ob_start();
?>
<div class="mb-4">
    <h1 class="h3 mb-1">Upload Monitoring Data</h1>
    <p class="text-muted mb-0">Validate against regulatory thresholds · then predict</p>
</div>
<?php if ($message): ?><div class="alert alert-success"><?= e($message) ?></div><?php endif; ?>
<?php if ($error): ?><div class="alert alert-danger"><?= e($error) ?></div><?php endif; ?>
<form method="post" enctype="multipart/form-data" class="row g-3">
    <div class="col-lg-6">
        <div class="card p-3">
            <label class="form-label">Mining site</label>
            <select name="site_id" class="form-select mb-3">
                <?php foreach (sites_with_risk() as $s): ?>
                    <option value="<?= e($s['code']) ?>"><?= e($s['name']) ?></option>
                <?php endforeach; ?>
            </select>
            <label class="form-label">CSV file (optional)</label>
            <input type="file" name="data_file" class="form-control mb-3" accept=".csv">
            <p class="small text-muted">CSV columns: ph, tss_mg_l, turbidity_ntu, pm10, tailings_level, rainfall_mm, recorded_at</p>
            <hr>
            <p class="fw-semibold small">Manual entry</p>
            <div class="row g-2">
                <div class="col-6"><label class="form-label small">pH</label><input name="ph" class="form-control form-control-sm" placeholder="7.2" value="<?= e($_POST['ph'] ?? '') ?>"></div>
                <div class="col-6"><label class="form-label small">TSS (mg/L)</label><input name="tss_mg_l" class="form-control form-control-sm" placeholder="48" value="<?= e($_POST['tss_mg_l'] ?? '') ?>"></div>
                <div class="col-6"><label class="form-label small">Turbidity (NTU)</label><input name="turbidity_ntu" class="form-control form-control-sm" value="<?= e($_POST['turbidity_ntu'] ?? '') ?>"></div>
                <div class="col-6"><label class="form-label small">Dissolved O₂</label><input name="dissolved_oxygen" class="form-control form-control-sm" value="<?= e($_POST['dissolved_oxygen'] ?? '') ?>"></div>
                <div class="col-6"><label class="form-label small">PM10</label><input name="pm10" class="form-control form-control-sm" value="<?= e($_POST['pm10'] ?? '') ?>"></div>
                <div class="col-6"><label class="form-label small">PM2.5</label><input name="pm25" class="form-control form-control-sm" value="<?= e($_POST['pm25'] ?? '') ?>"></div>
                <div class="col-6"><label class="form-label small">Noise (dB)</label><input name="noise_db" class="form-control form-control-sm" value="<?= e($_POST['noise_db'] ?? '') ?>"></div>
                <div class="col-6"><label class="form-label small">Tailings level (%)</label><input name="tailings_level" class="form-control form-control-sm" value="<?= e($_POST['tailings_level'] ?? '') ?>"></div>
                <div class="col-6"><label class="form-label small">Rainfall (mm)</label><input name="rainfall_mm" class="form-control form-control-sm" value="<?= e($_POST['rainfall_mm'] ?? '') ?>"></div>
            </div>
        </div>
    </div>
    <div class="col-lg-6">
        <div class="card p-3">
            <h2 class="h5">Validation preview</h2>
            <p class="text-warning small"><?= (int) $issueCount ?> issue(s) to fix before saving</p>
            <table class="table table-sm">
                <thead><tr><th>Parameter</th><th>Value</th><th>Unit</th><th>Status</th></tr></thead>
                <tbody>
                <?php foreach ($validationRows as $row): ?>
                    <tr>
                        <td><?= e($row['parameter']) ?></td>
                        <td><?= e($row['value']) ?></td>
                        <td><?= e($row['unit']) ?></td>
                        <td>
                            <?php
                            $cls = match ($row['status']) {
                                'Valid' => 'text-bg-success',
                                'Missing' => 'text-bg-danger',
                                default => 'text-bg-warning',
                            };
                            ?>
                            <span class="badge <?= $cls ?>"><?= e($row['status']) ?></span>
                        </td>
                    </tr>
                <?php endforeach; ?>
                </tbody>
            </table>
            <div class="d-flex justify-content-end gap-2">
                <button type="submit" name="action" value="validate" class="btn btn-outline-secondary btn-sm">Re-validate</button>
                <button type="submit" name="action" value="predict" class="btn btn-primary btn-sm" style="background:#0f766e;border-color:#0f766e">Save and run prediction</button>
            </div>
        </div>
    </div>
</form>
<?php
render_page('Data Upload', 'Data Upload / New record', ob_get_clean());
