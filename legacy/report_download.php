<?php
declare(strict_types=1);
require __DIR__ . '/includes/bootstrap.php';
require_permission('generate_reports');

$id = (int) ($_GET['id'] ?? 0);
$pdo = mineguard_pdo();
if (!$pdo || $id <= 0) {
    http_response_code(404);
    exit('Report not found.');
}
$stmt = $pdo->prepare('SELECT title, format, file_path FROM reports WHERE id = ?');
$stmt->execute([$id]);
$row = $stmt->fetch();
if (!$row) {
    http_response_code(404);
    exit('Report not found.');
}
$full = __DIR__ . '/' . str_replace(['../', '..\\'], '', $row['file_path']);
if (!is_file($full)) {
    http_response_code(404);
    exit('File missing.');
}
$ext = pathinfo($full, PATHINFO_EXTENSION);
if ($ext === 'csv') {
    header('Content-Type: text/csv');
    header('Content-Disposition: attachment; filename="' . basename($full) . '"');
} else {
    header('Content-Type: text/html; charset=utf-8');
    header('Content-Disposition: attachment; filename="' . basename($full) . '"');
}
readfile($full);
exit;
