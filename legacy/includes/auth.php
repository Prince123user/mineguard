<?php
declare(strict_types=1);

function auth_public_scripts(): array
{
    return ['login.php', 'logout.php', 'install.php'];
}

function auth_is_public_request(): bool
{
    $script = basename($_SERVER['PHP_SELF'] ?? '');
    return in_array($script, auth_public_scripts(), true);
}

function auth_require_login(): void
{
    if (auth_is_public_request()) {
        return;
    }
    if (empty($_SESSION['user_id'])) {
        header('Location: login.php');
        exit;
    }
}

function auth_login(string $email, string $password): bool
{
    $pdo = mineguard_pdo();
    if (!$pdo) {
        return false;
    }
    $stmt = $pdo->prepare(
        'SELECT u.id, u.name, u.email, u.password_hash, u.status, r.name AS role_name
         FROM users u JOIN roles r ON r.id = u.role_id WHERE u.email = ? LIMIT 1'
    );
    $stmt->execute([$email]);
    $row = $stmt->fetch();
    if (!$row || $row['status'] !== 'Active') {
        return false;
    }
    if (!password_verify($password, $row['password_hash'])) {
        return false;
    }
    $_SESSION['user_id'] = (int) $row['id'];
    $_SESSION['user_name'] = $row['name'];
    $_SESSION['user_email'] = $row['email'];
    $_SESSION['user_role'] = $row['role_name'];
    $_SESSION['logged_in'] = true;
    audit_log('login', 'user', (string) $row['id']);
    return true;
}

function auth_logout(): void
{
    if (!empty($_SESSION['user_id'])) {
        audit_log('logout', 'user', (string) $_SESSION['user_id']);
    }
    $_SESSION = [];
    if (session_id() !== '') {
        session_destroy();
    }
}

function current_user_id(): ?int
{
    return isset($_SESSION['user_id']) ? (int) $_SESSION['user_id'] : null;
}

function current_user_name(): string
{
    return $_SESSION['user_name'] ?? 'User';
}
