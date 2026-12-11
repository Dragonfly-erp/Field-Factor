<?php
// Зразок налаштувань шлюзу. Справжній файл — private/ai-gateway.config.php НА СЕРВЕРІ (не в git), права 600.
// Лишайте 'enabled' => false, доки Власник окремим словом не скаже вмикати (docs/AI_шлюз_ЯК_УВІМКНУТИ.md).
return [
    'enabled'           => false,
    'models'            => ['claude-opus-5-5' => [4.0, 20.0]],
    'max_usd_per_call'  => 3.0,
    'max_usd_per_day'   => 20.0,
    'max_usd_total'     => 100.0,
];
