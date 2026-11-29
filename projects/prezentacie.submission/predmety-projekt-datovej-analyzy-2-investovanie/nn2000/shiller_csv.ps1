# raw/shiller.xls (sheet Data, columns A to D and G) -> raw/shiller.csv, with Excel (macros disabled, read only)
$d = Join-Path $PSScriptRoot 'raw'
$xl = New-Object -ComObject Excel.Application; $xl.DisplayAlerts = $false; $xl.AutomationSecurity = 3
$wb = $xl.Workbooks.Open("$d\shiller.xls", 0, $true); $ws = $wb.Worksheets.Item('Data'); $u = $ws.UsedRange.Rows.Count
$v = $ws.Range("A1:G$u").Value2; $ci = [Globalization.CultureInfo]::InvariantCulture
$out = for ($i = 1; $i -le $u; $i++) { (1,2,3,4,7 | ForEach-Object { $x = $v[$i, $_]; if ($x -is [double]) { $x.ToString('R', $ci) } else { "$x" -replace '[,\r\n]', ' ' } }) -join ',' }
$wb.Close($false); $xl.Quit(); [void][Runtime.InteropServices.Marshal]::ReleaseComObject($xl)
[IO.File]::WriteAllLines("$d\shiller.csv", $out)
