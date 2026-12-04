<?php
declare(strict_types=1);

final class UploadValidator
{
    /** @var array<string, array<string, mixed>> */
    private array $thresholds;

    public function __construct()
    {
        $this->thresholds = [];
        foreach (thresholds_list() as $row) {
            $this->thresholds[$row['parameter_key']] = $row;
        }
        if ($this->thresholds === []) {
            $this->thresholds = self::defaultThresholds();
        }
    }

    /** @return array{fields: array<string, mixed>, rows: list<array{parameter: string, value: string, unit: string, status: string, key: string}>} */
    public function validateManual(array $input): array
    {
        $fields = [
            'recorded_at' => $input['recorded_at'] ?? date('Y-m-d H:i:s'),
            'ph' => $this->num($input['ph'] ?? null),
            'tss_mg_l' => $this->num($input['tss_mg_l'] ?? null),
            'turbidity_ntu' => $this->num($input['turbidity_ntu'] ?? null),
            'dissolved_oxygen' => $this->num($input['dissolved_oxygen'] ?? null),
            'pm10' => $this->num($input['pm10'] ?? null),
            'pm25' => $this->num($input['pm25'] ?? null),
            'noise_db' => $this->num($input['noise_db'] ?? null),
            'tailings_level' => $this->num($input['tailings_level'] ?? null),
            'rainfall_mm' => $this->num($input['rainfall_mm'] ?? null),
        ];
        return ['fields' => $fields, 'rows' => $this->previewRows($fields)];
    }

    /** @return array{fields: array<string, mixed>, rows: list<array>, error?: string} */
    public function validateCsvFile(?array $file): array
    {
        if (!$file || ($file['error'] ?? UPLOAD_ERR_NO_FILE) === UPLOAD_ERR_NO_FILE) {
            return $this->validateManual([]);
        }
        if (($file['error'] ?? UPLOAD_ERR_OK) !== UPLOAD_ERR_OK) {
            return ['fields' => [], 'rows' => [], 'error' => 'File upload failed.'];
        }
        $handle = fopen($file['tmp_name'], 'rb');
        if (!$handle) {
            return ['fields' => [], 'rows' => [], 'error' => 'Could not read uploaded file.'];
        }
        $header = fgetcsv($handle);
        if (!$header) {
            fclose($handle);
            return ['fields' => [], 'rows' => [], 'error' => 'CSV is empty.'];
        }
        $header = array_map(static fn ($h) => strtolower(trim((string) $h)), $header);
        $row = fgetcsv($handle);
        fclose($handle);
        if (!$row) {
            return ['fields' => [], 'rows' => [], 'error' => 'CSV has no data rows.'];
        }
        $assoc = [];
        foreach ($header as $i => $key) {
            $assoc[$key] = $row[$i] ?? null;
        }
        $mapped = [
            'recorded_at' => $assoc['recorded_at'] ?? date('Y-m-d H:i:s'),
            'ph' => $assoc['ph'] ?? null,
            'tss_mg_l' => $assoc['tss_mg_l'] ?? $assoc['tss'] ?? null,
            'turbidity_ntu' => $assoc['turbidity_ntu'] ?? $assoc['turbidity'] ?? null,
            'dissolved_oxygen' => $assoc['dissolved_oxygen'] ?? $assoc['do'] ?? null,
            'pm10' => $assoc['pm10'] ?? null,
            'pm25' => $assoc['pm25'] ?? null,
            'noise_db' => $assoc['noise_db'] ?? null,
            'tailings_level' => $assoc['tailings_level'] ?? null,
            'rainfall_mm' => $assoc['rainfall_mm'] ?? null,
        ];
        $fields = $this->validateManual($mapped)['fields'];
        return ['fields' => $fields, 'rows' => $this->previewRows($fields)];
    }

    public function hasBlockingIssues(array $rows): bool
    {
        foreach ($rows as $row) {
            if ($row['status'] === 'Missing' && ($this->thresholds[$row['key']]['required'] ?? false)) {
                return true;
            }
            if ($row['status'] === 'Out of range') {
                return true;
            }
        }
        return false;
    }

    /** @param array<string, mixed> $fields */
    private function previewRows(array $fields): array
    {
        $rows = [];
        foreach ($this->thresholds as $key => $meta) {
            $val = $fields[$key] ?? null;
            $display = $val === null || $val === '' ? '[value]' : (string) $val;
            $status = $this->statusFor($key, $val);
            $rows[] = [
                'key' => $key,
                'parameter' => $meta['label'],
                'value' => $display,
                'unit' => $meta['unit'] ?? '',
                'status' => $status,
            ];
        }
        return $rows;
    }

    private function statusFor(string $key, mixed $value): string
    {
        $meta = $this->thresholds[$key] ?? null;
        if ($value === null || $value === '') {
            return ($meta['required'] ?? false) ? 'Missing' : 'Valid';
        }
        $num = (float) $value;
        $min = $meta['min_value'] ?? null;
        $max = $meta['max_value'] ?? null;
        if ($min !== null && $num < (float) $min) {
            return 'Out of range';
        }
        if ($max !== null && $num > (float) $max) {
            return 'Out of range';
        }
        return 'Valid';
    }

    private function num(mixed $v): ?float
    {
        if ($v === null || $v === '') {
            return null;
        }
        return is_numeric($v) ? (float) $v : null;
    }

    /** @return array<string, array<string, mixed>> */
    private static function defaultThresholds(): array
    {
        return [
            'ph' => ['parameter_key' => 'ph', 'label' => 'pH', 'unit' => 'pH', 'min_value' => 6.0, 'max_value' => 9.0, 'required' => 1],
            'tss_mg_l' => ['parameter_key' => 'tss_mg_l', 'label' => 'Total suspended solids', 'unit' => 'mg/L', 'min_value' => null, 'max_value' => 50, 'required' => 1],
            'turbidity_ntu' => ['parameter_key' => 'turbidity_ntu', 'label' => 'Turbidity', 'unit' => 'NTU', 'min_value' => null, 'max_value' => 50, 'required' => 0],
        ];
    }
}
