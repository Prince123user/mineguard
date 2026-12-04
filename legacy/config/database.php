<?php
declare(strict_types=1);

$dbHost = getenv('MINEGUARD_DB_HOST') ?: '127.0.0.1';
$dbName = getenv('MINEGUARD_DB_NAME') ?: 'mineguard';
$dbUser = getenv('MINEGUARD_DB_USER') ?: 'root';
$dbPass = getenv('MINEGUARD_DB_PASS') ?: '';

function mineguard_pdo(): ?PDO
{
    static $pdo = null;
    static $failed = false;
    if ($failed) {
        return null;
    }
    if ($pdo instanceof PDO) {
        return $pdo;
    }
    global $dbHost, $dbName, $dbUser, $dbPass;
    try {
        $pdo = new PDO(
            "mysql:host={$dbHost};dbname={$dbName};charset=utf8mb4",
            $dbUser,
            $dbPass,
            [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION, PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC]
        );
    } catch (PDOException) {
        $failed = true;
        return null;
    }
    return $pdo;
}
