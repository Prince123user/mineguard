<?php
declare(strict_types=1);

/**
 * One-time setup: creates DB tables and demo seed. Remove or protect in production.
 */
require __DIR__ . '/config/database.php';

$messages = [];
$ok = true;

function run_sql_file(PDO $pdo, string $path, array &$messages): void
{
    if (!is_file($path)) {
        $messages[] = "Missing file: $path";
        return;
    }
    $sql = file_get_contents($path);
    if ($sql === false) {
        $messages[] = "Could not read $path";
        return;
    }
    foreach (array_filter(array_map('trim', preg_split('/;\s*\n/', $sql))) as $statement) {
        if ($statement === '' || str_starts_with($statement, '--')) {
            continue;
        }
        try {
            $pdo->exec($statement);
        } catch (PDOException $e) {
            $messages[] = 'SQL warning: ' . $e->getMessage();
        }
    }
    $messages[] = 'Executed: ' . basename($path);
}

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    try {
        global $dbHost, $dbUser, $dbPass;
        $pdo = new PDO(
            "mysql:host={$dbHost};charset=utf8mb4",
            $dbUser,
            $dbPass,
            [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]
        );
        run_sql_file($pdo, __DIR__ . '/database/schema.sql', $messages);
        run_sql_file($pdo, __DIR__ . '/database/parameter_thresholds.sql', $messages);
        run_sql_file($pdo, __DIR__ . '/database/seed.sql', $messages);
        $messages[] = 'Setup complete. You can log in at login.php';
    } catch (PDOException $e) {
        $ok = false;
        $messages[] = 'Setup failed: ' . $e->getMessage();
    }
}
?>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>MineGuard Install</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
</head>
<body class="p-4">
<div class="container" style="max-width:640px">
    <h1 class="h3">MineGuard database setup</h1>
    <p class="text-muted">Creates database <code>mineguard</code>, tables, thresholds, and demo users.</p>
    <?php if ($messages): ?>
        <ul class="list-group mb-3">
            <?php foreach ($messages as $m): ?>
                <li class="list-group-item small"><?= htmlspecialchars($m) ?></li>
            <?php endforeach; ?>
        </ul>
    <?php endif; ?>
    <form method="post">
        <button type="submit" class="btn btn-primary" <?= $ok ? '' : 'disabled' ?>>Run install</button>
        <a href="login.php" class="btn btn-outline-secondary">Go to login</a>
    </form>
</div>
</body>
</html>
