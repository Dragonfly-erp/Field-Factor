# Резервна копія робочих даних FieldFactor (DEC-108): тека «робота» → тека на Google Диску.
#
# ЗАМІНЕНО 09.11.2026 (DEC-209 п. 4, ІП-13): задача «FieldFactor · резервна копія» вимкнена; її місце —
# «FieldFactor · копія на Диск» (`перевірки/резерв.py на-диск`): бази на Диск — лише перевіреною копією
# `VACUUM INTO`, живі `.sqlite` і `-wal` не дзеркаляться. Цей скрипт копіює живі бази — не встановлювати знову.
# Відкат — `робота/_дослідження/копії_2026-11-09/ЩО_ТУТ.md`.
#
# Google Диск для комп'ютера синхронізує цільову теку в хмару й сам тримає історію змін кожного файла
# (попередні версії — 30 днів), видалене — у кошику Диска 30 днів. Скрипт лише дзеркалить теку: нове й змінене
# копіюється, видалене тут — видаляється й там (тобто йде в кошик Диска). Кеші, що програма відновлює сама, не
# копіюються.
#
# Запуск вручну:   powershell -ExecutionPolicy Bypass -File setup\резервна_копія.ps1
# Щодня:           powershell -ExecutionPolicy Bypass -File setup\резервна_копія.ps1 -Встановити
param(
    [string]$Джерело = (Join-Path (Split-Path $PSScriptRoot -Parent) "робота"),
    [string]$Ціль = "G:\Мій диск\FieldFactor_резерв\робота",
    [string]$Час = "13:00",
    [switch]$Встановити
)

$ErrorActionPreference = "Stop"
if ($Встановити) {
    $дія = New-ScheduledTaskAction -Execute "powershell.exe" -Argument (
        '-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "{0}" -Джерело "{1}" -Ціль "{2}"' -f $PSCommandPath, $Джерело, $Ціль)
    $коли = New-ScheduledTaskTrigger -Daily -At $Час
    # Комп'ютер був вимкнений у час копії — копія робиться, щойно він увімкнеться.
    $умови = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 3)
    Register-ScheduledTask -TaskName "FieldFactor · резервна копія" -Action $дія -Trigger $коли -Settings $умови -Force | Out-Null
    Write-Output "Щоденну копію о $Час встановлено."
    return
}

if (-not (Test-Path $Джерело)) { throw "Немає теки даних: $Джерело" }
if (-not (Test-Path (Split-Path (Split-Path $Ціль -Parent) -Qualifier))) { throw "Google Диск не підключено: $Ціль" }
New-Item -ItemType Directory -Force -Path $Ціль | Out-Null
$журнал = Join-Path $Джерело "_журнал_резерву.log"
$кеші = @("_кеш_рельєфу", "_кеш_знімків", "кеш_знімків")
$почато = Get-Date
& robocopy $Джерело $Ціль /MIR /FFT /R:1 /W:2 /MT:8 /NP /NDL /NFL /XD $кеші /XF "_журнал_резерву.log" /LOG:"$журнал.robocopy" | Out-Null
$код = $LASTEXITCODE
# robocopy: 0–7 — успіх (скопійовано, нічого міняти, зайві видалено); 8 і вище — частина файлів не скопійована.
$стан = if ($код -lt 8) { "гаразд" } else { "ПОМИЛКА" }
Add-Content -Path $журнал -Encoding UTF8 -Value ("{0:yyyy-MM-dd HH:mm} · {1} · код {2} · {3:N0} хв" -f $почато, $стан, $код, ((Get-Date) - $почато).TotalMinutes)
if ($код -ge 8) { exit 1 }
