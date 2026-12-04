<?php
declare(strict_types=1);
require __DIR__ . '/includes/bootstrap.php';
require_permission('generate_reports');
require_once __DIR__ . '/includes/ReportGenerator.php';

$flash = '';
if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    $siteCode = $_POST['site_id'] ?? 'all';
    $siteId = $siteCode === 'all' ? null : site_id_by_code($siteCode);
    $period = $_POST['period'] ?? 'September 2025';
    $format = $_POST['format'] ?? 'PDF';
    $siteName = $siteCode === 'all' ? 'All sites' : ($siteCode);
    $title = ($siteCode === 'all' ? 'All sites' : 'Mine Site ' . $siteCode) . ': ' . $period;
    $userId = current_user_id() ?? 0;
    $gen = ReportGenerator::generate($title, $siteId, $format, $userId);
    $flash = $gen ? 'Report generated. Download below.' : 'Could not generate report (database required).';
}

$recent = ReportGenerator::recentReports();

ob_start();
?>
<div class="mb-4"><h1 class="h3 mb-1">Reports</h1><p class="text-muted mb-0">HTML/PDF-style and Excel (CSV) export</p></div>
<?php if ($flash): ?><div class="alert alert-success"><?= e($flash) ?></div><?php endif; ?>
<div class="row g-3">
    <div class="col-lg-5">
        <form method="post" class="card p-3">
            <h2 class="h5">Generate a report</h2>
            <label class="form-label">Mining site</label>
            <select name="site_id" class="form-select mb-2">
                <?php foreach (sites_with_risk() as $s): ?>
                    <option value="<?= e($s['code']) ?>"><?= e($s['name']) ?></option>
                <?php endforeach; ?>
                <option value="all">All sites</option>
            </select>
            <label class="form-label">Period</label>
            <select name="period" class="form-select mb-2"><option>September 2025</option><option>Q3 2025</option></select>
            <label class="form-label">Format</label>
            <div class="mb-2"><label class="me-3"><input type="radio" name="format" value="PDF" checked> PDF (HTML)</label><label><input type="radio" name="format" value="Excel"> Excel (CSV)</label></div>
            <button type="submit" class="btn btn-primary" style="background:#0f766e;border-color:#0f766e">Generate report</button>
        </form>
    </div>
    <div class="col-lg-7">
        <div class="card p-3">
            <h2 class="h5">Recent reports</h2>
            <?php if (!$recent): ?><p class="text-muted small">No reports yet.</p><?php endif; ?>
            <ul class="list-unstyled mb-0">
                <?php foreach ($recent as $r): ?>
                    <li class="d-flex justify-content-between align-items-center border-bottom py-2">
                        <div><strong><?= e($r['title']) ?></strong><div class="small text-muted"><?= e($r['created_at']) ?></div></div>
                        <span class="badge text-bg-light border"><?= e($r['format']) ?></span>
                        <a href="report_download.php?id=<?= (int) $r['id'] ?>" class="btn btn-link btn-sm">Download</a>
                    </li>
                <?php endforeach; ?>
            </ul>
        </div>
    </div>
</div>
<?php
render_page('Reports', 'Home / Reports', ob_get_clean());
