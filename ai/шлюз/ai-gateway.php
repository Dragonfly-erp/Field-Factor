<?php
declare(strict_types=1);
/*
 * Серверний шлюз FieldFactor до Anthropic (Claude). ВИМКНЕНО за замовчуванням.
 * Закон: ПРАВИЛА/AI_РОЛЬ.md, принципи 7, 10, 11, 12. Як увімкнути — docs/AI_шлюз_ЯК_УВІМКНУТИ.md.
 *
 * Це бібліотека для СЕРВЕРНОГО коду (форми «Розібрати поле» тощо), а не адреса, яку можна викликати з браузера.
 * Ключ лише на сервері: файл private/anthropic.key (поза веб-коренем) або змінна середовища ANTHROPIC_API_KEY.
 * Налаштування — private/ai-gateway.config.php (зразок — ai-gateway.config.example.php). Немає файлу = ВИМКНЕНО.
 * Кожен виклик, у т.ч. відмовлений, — рядок JSONL у private/ai-gateway.log.jsonl.
 */
if (PHP_SAPI !== 'cli' && isset($_SERVER['SCRIPT_FILENAME']) && realpath($_SERVER['SCRIPT_FILENAME']) === __FILE__) {
    http_response_code(404); exit;   // прямий запит з браузера — ніколи
}

const FF_AI_API_VERSION = '2026-10-21';
const FF_AI_URL = 'https://api.anthropic.com/v1/messages';

function ff_ai_private_dir(): string {
    // Файл лежить у закритій теці сайту (private/) — тоді налаштування, ключ і журнал там само; інакше — у підтеці private/.
    return getenv('FF_PRIVATE_DIR') ?: (basename(__DIR__) === 'private' ? __DIR__ : __DIR__ . '/private');
}

function ff_ai_config(): array {
    $def = [
        'enabled'            => false,                        // ГОЛОВНИЙ ВИМИКАЧ
        'models'             => ['claude-opus-5-5' => [4.0, 20.0]],   // дозволені моделі: [$ вхід, $ вихід за 1 млн токенів]
        'max_output_tokens'  => 16000,
        'max_input_bytes'    => 400000,
        'max_usd_per_call'   => 2.5,                          // найдорожчий розбір стенду — $2,2
        'max_usd_per_day'    => 5.0,
        'max_usd_total'      => 20.0,
        'timeout_sec'        => 900,
    ];
    $f = ff_ai_private_dir() . '/ai-gateway.config.php';
    if (is_file($f)) {
        $c = require $f;
        if (is_array($c)) { $def = array_replace($def, $c); }
    }
    $def['enabled'] = ($def['enabled'] === true);            // лише строге true
    return $def;
}

function ff_ai_log(array $row): void {
    $row = ['час' => date('c')] + $row;
    @file_put_contents(ff_ai_private_dir() . '/ai-gateway.log.jsonl',
        json_encode($row, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES) . "\n", FILE_APPEND | LOCK_EX);
}

/** Витрати: файл-лічильник під блокуванням. $add = 0 — лише прочитати. */
function ff_ai_spend(float $add = 0.0): array {
    $f = ff_ai_private_dir() . '/ai-gateway.usage.json';
    $h = fopen($f, 'c+');
    if (!$h) { return ['day' => 0.0, 'total' => 0.0, 'err' => true]; }
    flock($h, LOCK_EX);
    $raw = stream_get_contents($h);
    $d = $raw ? json_decode($raw, true) : [];
    $today = date('Y-m-d');
    if (($d['day_date'] ?? '') !== $today) { $d['day_date'] = $today; $d['day'] = 0.0; }
    $d['day'] = (float)($d['day'] ?? 0) + $add;
    $d['total'] = (float)($d['total'] ?? 0) + $add;
    if ($add > 0) { ftruncate($h, 0); rewind($h); fwrite($h, json_encode($d)); }
    flock($h, LOCK_UN); fclose($h);
    return ['day' => (float)$d['day'], 'total' => (float)$d['total'], 'err' => false];
}

function ff_ai_key(): ?string {
    $k = getenv('ANTHROPIC_API_KEY') ?: '';
    $f = ff_ai_private_dir() . '/anthropic.key';
    if ($k === '' && is_file($f)) { $k = trim((string)file_get_contents($f)); }
    return $k !== '' ? $k : null;
}

/**
 * @param array $req  {model, system?, messages[], tools?, max_tokens, effort?, форма, поле_замасковано: true}
 * @param array $ctx  {user: сесія (admin), мітка?}
 * @return array      {ok, стан, відповідь?, вартість_usd?, причина?}
 */
function ff_ai_call(array $req, array $ctx): array {
    $cfg = ff_ai_config();
    $мітка = ['форма' => $req['форма'] ?? null, 'модель' => $req['model'] ?? null, 'користувач' => $ctx['user']['id'] ?? null];
    $відмова = function (string $стан, string $причина) use ($мітка): array {
        ff_ai_log($мітка + ['вид' => 'відмова', 'стан' => $стан, 'причина' => $причина]);
        return ['ok' => false, 'стан' => $стан, 'причина' => $причина];
    };
    if (!$cfg['enabled'])                        { return $відмова('вимкнено', 'шлюз вимкнено (enabled != true)'); }
    if (empty($ctx['user']['admin']))            { return $відмова('немає_прав', 'лише адміністратор'); }
    if (($req['поле_замасковано'] ?? false) !== true) { return $відмова('не_замасковано', 'дані господарства мають бути замасковані до виклику'); }
    $m = $req['model'] ?? '';
    if (!isset($cfg['models'][$m]))              { return $відмова('модель_не_дозволена', 'модель поза переліком'); }
    $maxTok = min((int)($req['max_tokens'] ?? 4000), (int)$cfg['max_output_tokens']);
    $body = ['model' => $m, 'max_tokens' => $maxTok, 'messages' => $req['messages'] ?? [],
             'output_config' => ['effort' => $req['effort'] ?? 'medium']];
    if (!empty($req['system'])) { $body['system'] = $req['system']; }
    if (!empty($req['tools']))  { $body['tools'] = $req['tools']; }
    $json = json_encode($body, JSON_UNESCAPED_UNICODE);
    if (strlen($json) > (int)$cfg['max_input_bytes']) { return $відмова('завелике', 'вхід більший за ліміт'); }
    [$pIn, $pOut] = $cfg['models'][$m];
    $стеля = (strlen($json) / 2.5 * $pIn + $maxTok * $pOut) / 1e6;
    if ($стеля > (float)$cfg['max_usd_per_call']) { return $відмова('ліміт_виклику', sprintf('стеля %.2f $ > %.2f $', $стеля, $cfg['max_usd_per_call'])); }
    $s = ff_ai_spend(0.0);
    if ($s['err'] || $s['day'] + $стеля > (float)$cfg['max_usd_per_day'] || $s['total'] + $стеля > (float)$cfg['max_usd_total']) {
        return $відмова('ліміт_витрат', 'денний або загальний ліміт витрат');
    }
    $key = ff_ai_key();
    if ($key === null) { return $відмова('немає_ключа', 'ключ Anthropic не покладено на сервер'); }

    $поч = microtime(true);
    $ch = curl_init(FF_AI_URL);
    curl_setopt_array($ch, [CURLOPT_POST => true, CURLOPT_POSTFIELDS => $json, CURLOPT_RETURNTRANSFER => true,
        CURLOPT_TIMEOUT => (int)$cfg['timeout_sec'],
        CURLOPT_HTTPHEADER => ['x-api-key: ' . $key, 'anthropic-version: ' . FF_AI_API_VERSION, 'content-type: application/json']]);
    $out = curl_exec($ch); $code = (int)curl_getinfo($ch, CURLINFO_HTTP_CODE); $err = curl_error($ch); curl_close($ch);
    $сек = round(microtime(true) - $поч, 2);
    if ($out === false || $code !== 200) {
        ff_ai_spend($стеля);   // облік із запасом, якщо відповіді немає
        ff_ai_log($мітка + ['вид' => 'помилка', 'http' => $code, 'причина' => $err ?: substr((string)$out, 0, 500), 'сек' => $сек, 'вартість_usd' => $стеля]);
        return ['ok' => false, 'стан' => 'помилка_постачальника', 'причина' => 'HTTP ' . $code];
    }
    $d = json_decode($out, true) ?: [];
    $u = $d['usage'] ?? [];
    $вхід = ($u['input_tokens'] ?? 0) + ($u['cache_read_input_tokens'] ?? 0) + ($u['cache_creation_input_tokens'] ?? 0);
    $вартість = round(($вхід * $pIn + ($u['output_tokens'] ?? 0) * $pOut) / 1e6, 4);
    ff_ai_spend($вартість);
    ff_ai_log($мітка + ['вид' => 'модель', 'вхід' => $req['messages'] ?? [], 'відповідь' => $d['content'] ?? null,
        'stop_reason' => $d['stop_reason'] ?? null, 'токени' => $u, 'вартість_usd' => $вартість, 'сек' => $сек]);
    return ['ok' => true, 'стан' => 'готово', 'відповідь' => $d, 'вартість_usd' => $вартість];
}
