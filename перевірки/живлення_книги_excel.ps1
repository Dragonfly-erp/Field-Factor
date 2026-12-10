# Перерахунок сітки синтетичних входів самою книгою SWAT Власника в Excel (етап В2.2). Кличе `живлення_книги_звірка.py --excel`.
# Книга відкривається ЛИШЕ ДЛЯ ЧИТАННЯ, макроси вимкнено, закривається БЕЗ ЗБЕРЕЖЕННЯ. Входи пишуться в пам'ять Excel
# (аркуш «Ставки SWAT», рядки 2…; план поля — у «Паспорт_зон» Y:Z), значення читаються після перерахунку.
param([string]$Книга, [string]$Вхід, [string]$Вихід)
$ErrorActionPreference = "Stop"
$рядки = Get-Content -Raw -Encoding UTF8 $Вхід | ConvertFrom-Json
$xl = New-Object -ComObject Excel.Application
$xl.Visible = $false
$xl.DisplayAlerts = $false
$xl.AutomationSecurity = 3   # msoAutomationSecurityForceDisable
$wb = $null
try {
    $wb = $xl.Workbooks.Open($Книга, 0, $true)
    $ws = $wb.Worksheets.Item("Ставки SWAT")
    $pz = $wb.Worksheets.Item("Паспорт_зон")
    $кол = @{}
    for ($c = 1; $c -le 80; $c++) { $h = $ws.Cells.Item(1, $c).Text; if ($h) { $кол[$h.Trim()] = $c } }
    $вх = [ordered]@{ crop = "Crop"; yreg = "Yield reg"; BD = "BD"; NO3 = "NO3"; NH4 = "NH4"; P_bray = "P (Bray 1)"; P_olsen = "P (Olsen)";
        K = "K"; Ca = "Ca"; Mg = "Mg"; S = "S"; B = "B"; Cu = "Cu"; Fe = "Fe"; Mn = "Mn"; Zn = "ZN"; OM = "OM"; CEC = "CEC";
        Kp = "K%"; Mgp = "Mg%"; Hp = "H%"; pH_W = "pH W 1:1"; pH_buf = "pH Buff" }
    $вих = @("Rec N", "Rec P2O5", "Rec K2O", "Rec MgO", "Rec CaO", "Rec SO4", "Rec B", "Rec Zn", "Rec Mn", "Rec Fe", "Rec Cu",
        "RECOM NH2 46%", "RECOM AMMSULF S24%", "RECOM PLANT P2O5 46%", "RECOM PLANT KCl", "RECOM PLANT MgO22% SO3", "RECOM CaCO3 60%",
        "RECOM PLANT ZnSO4", "RECOM PLANT CuSO4", "RECOM PLANT MnSO4", "RECOM PLANT FeSO4", "RECOM PLANT Boric acid 17%",
        "RECOM Меліорант магнієвий, кг", "RECOM Меліорант (звичайний), кг")
    # формули рядка 2 — на рядки 2…46 (у пам'яті)
    $розмір = 45
    $останній = $ws.UsedRange.Columns.Count
    $ws.Range($ws.Cells.Item(2, 1), $ws.Cells.Item(1 + $розмір, $останній)).FillDown() | Out-Null
    $результат = New-Object System.Collections.ArrayList
    $i = 0
    while ($i -lt $рядки.Count) {
        $умови = $рядки[$i].умови
        $правила = $рядки[$i].правила
        $партія = @()
        while ($i -lt $рядки.Count -and $рядки[$i].умови -eq $умови -and $рядки[$i].правила -eq $правила -and $партія.Count -lt $розмір) { $партія += $рядки[$i]; $i++ }
        $ws.Names.Item("cond_sheet").RefersTo = "=""$умови"""
        # правила книги 08.12 (new_rules_on = 1) чи до 08.12 (0) — перемикач книги, лише в пам'яті
        $перемикач = 1; if ($правила -eq "старі") { $перемикач = 0 }
        $wb.Names.Item("new_rules_on").RefersToRange.Value2 = [double]$перемикач
        for ($k = 0; $k -lt $розмір; $k++) {
            $r = 2 + $k
            if ($k -lt $партія.Count) {
                $p = $партія[$k]
                $поле = "TEST_V2_$k"
                $ws.Cells.Item($r, $кол["№ поля"]).Value2 = $поле
                $ws.Cells.Item($r, $кол["Sample"]).Value2 = [double]1
                foreach ($ключ in $вх.Keys) {
                    $ст = $кол[$вх[$ключ]]
                    if (-not $ст) { throw "немає стовпця $($вх[$ключ])" }
                    $знач = $p.$ключ
                    if ($знач -is [string]) { $ws.Cells.Item($r, $ст).Value2 = [string]$знач } else { $ws.Cells.Item($r, $ст).Value2 = [double]$знач }
                }
                $pz.Cells.Item(2 + $k, 25).Value2 = $поле      # Y — pf_field
                $pz.Cells.Item(2 + $k, 26).Value2 = [double]$p.yplan   # Z — pf_plan
            } else {
                $ws.Cells.Item($r, $кол["№ поля"]).Value2 = ""
                $ws.Cells.Item($r, $кол["Sample"]).Value2 = ""
            }
        }
        $xl.CalculateFull()
        for ($k = 0; $k -lt $партія.Count; $k++) {
            $r = 2 + $k
            $о = [ordered]@{ "Yield plan" = $ws.Cells.Item($r, $кол["Yield plan"]).Value2 }
            foreach ($н in $вих) { $о[$н] = $ws.Cells.Item($r, $кол[$н]).Value2 }
            [void]$результат.Add($о)
        }
    }
    $результат | ConvertTo-Json -Depth 4 | Out-File -Encoding utf8 $Вихід
} finally {
    if ($wb) { $wb.Close($false) }
    $xl.Quit()
    foreach ($о in @($ws, $pz, $wb, $xl)) { if ($о) { [System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($о) | Out-Null } }
    [GC]::Collect(); [GC]::WaitForPendingFinalizers()
}
