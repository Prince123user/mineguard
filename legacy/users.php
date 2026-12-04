<?php
declare(strict_types=1);
require __DIR__ . '/includes/bootstrap.php';
require_permission('manage_users');

$users = users_from_db();
$permissions = [
    ['fn' => 'Manage users and thresholds', 'admin' => true, 'officer' => false, 'inspector' => false, 'mgmt' => false],
    ['fn' => 'Encode and upload data', 'admin' => true, 'officer' => true, 'inspector' => false, 'mgmt' => false],
    ['fn' => 'View risk and alerts', 'admin' => true, 'officer' => true, 'inspector' => true, 'mgmt' => true],
    ['fn' => 'Generate reports', 'admin' => true, 'officer' => true, 'inspector' => true, 'mgmt' => true],
];

ob_start();
?>
<div class="d-flex justify-content-between mb-4">
    <div><h1 class="h3 mb-1">Users and Roles</h1><p class="text-muted mb-0">Administrator only</p></div>
    <button class="btn btn-primary btn-sm" style="background:#0f766e;border-color:#0f766e">Add user</button>
</div>
<div class="card p-3 mb-3">
    <table class="table align-middle">
        <thead><tr><th>Name</th><th>Role</th><th>Assigned sites</th><th>Status</th></tr></thead>
        <tbody>
        <?php foreach ($users as $u): ?>
            <tr>
                <td><?= e($u['name']) ?></td>
                <td><?= e($u['role']) ?></td>
                <td><?= e($u['assigned_sites']) ?></td>
                <td><span class="badge <?= ($u['status'] ?? '') === 'Active' ? 'text-bg-success' : 'text-bg-secondary' ?>"><?= e($u['status']) ?></span></td>
            </tr>
        <?php endforeach; ?>
        </tbody>
    </table>
</div>
<div class="card p-3">
    <h2 class="h5">Role permissions</h2>
    <table class="table table-sm text-center">
        <thead><tr><th class="text-start">Function</th><th>Admin</th><th>Officer</th><th>Inspector</th><th>Mgmt</th></tr></thead>
        <tbody>
        <?php foreach ($permissions as $p): ?>
            <tr>
                <td class="text-start"><?= e($p['fn']) ?></td>
                <td><?= $p['admin'] ? 'Yes' : 'No' ?></td>
                <td><?= $p['officer'] ? 'Yes' : 'No' ?></td>
                <td><?= $p['inspector'] ? 'Yes' : 'No' ?></td>
                <td><?= $p['mgmt'] ? 'Yes' : 'No' ?></td>
            </tr>
        <?php endforeach; ?>
        </tbody>
    </table>
</div>
<?php
render_page('Users and Roles', 'Home / Users and Roles', ob_get_clean());
