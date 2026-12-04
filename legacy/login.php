<?php
declare(strict_types=1);
require __DIR__ . '/includes/bootstrap.php';

$error = '';
if (!empty($_SESSION['user_id'])) {
    header('Location: dashboard.php');
    exit;
}

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    $email = trim($_POST['email'] ?? '');
    $password = $_POST['password'] ?? '';
    if (auth_login($email, $password)) {
        header('Location: dashboard.php');
        exit;
    }
    if (!mineguard_pdo()) {
        $error = 'Database not connected. Run install.php first, or check MySQL in XAMPP.';
    } else {
        $error = 'Invalid email or password.';
    }
}

$config = require __DIR__ . '/config/config.php';
?>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Login — <?= htmlspecialchars($config['app_name']) ?></title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="assets/css/app.css" rel="stylesheet">
</head>
<body class="bg-light d-flex align-items-center min-vh-100">
<div class="container" style="max-width:420px">
    <div class="card shadow-sm p-4">
        <h1 class="h4 mb-1"><?= htmlspecialchars($config['app_name']) ?></h1>
        <p class="text-muted small mb-3"><?= htmlspecialchars($config['app_tagline']) ?></p>
        <?php if ($error): ?><div class="alert alert-danger py-2"><?= htmlspecialchars($error) ?></div><?php endif; ?>
        <form method="post">
            <label class="form-label">Email</label>
            <input type="email" name="email" class="form-control mb-2" required value="officer@mineguard.local">
            <label class="form-label">Password</label>
            <input type="password" name="password" class="form-control mb-3" required placeholder="MineGuard123!">
            <button type="submit" class="btn btn-primary w-100" style="background:#0f766e;border-color:#0f766e">Sign in</button>
        </form>
        <p class="small text-muted mt-3 mb-0">Demo: officer@mineguard.local / MineGuard123! (after install)</p>
        <p class="small mb-0"><a href="install.php">First-time setup</a></p>
    </div>
</div>
</body>
</html>
