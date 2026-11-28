<#
.SYNOPSIS
  Renders a Quarto + Reveal.js talk to one self-contained HTML file in outputs/.

.DESCRIPTION
  Runs `quarto render` in the talk folder with the output in outputs/<talk>/, deletes the .gitignore that
  Quarto writes into the talk folder, and removes the Source Sans Pro font that Quarto's revealjs base theme
  always embeds (about 2.8 MB) when the talk's own theme uses another font. If the talk has precompute.js, the
  heavy data of its interactive slides is computed with Node, cached in outputs/<talk>/cache/ and reused by the
  next build while its inputs are unchanged (-ForcePrecompute recomputes). If the talk has prebuild.py, it
  downloads missing data, trains models only when its inputs changed (-Retrain forces it) and its JSON is
  injected as well. Run from PowerShell, not Git Bash.

.EXAMPLE
  .\scripts\render-quarto-talk.ps1 -Talk prezentacie/predmety/projekt-datovej-analyzy-2/investovanie
#>
param(
    [Parameter(Mandatory = $true)][string]$Talk,
    [string]$MainFile = "main.qmd",
    [switch]$KeepSourceSans,
    [switch]$ForcePrecompute,
    [switch]$Retrain
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$src = Join-Path $root ("projects/" + $Talk)
$out = Join-Path $root ("outputs/" + $Talk)
if (-not (Test-Path (Join-Path $src $MainFile))) { throw "Not found: $src/$MainFile" }
New-Item -ItemType Directory -Force $out | Out-Null

Push-Location $src
try {
    # Quarto reports progress on stderr; in Windows PowerShell that must not stop the script.
    $ErrorActionPreference = "Continue"
    & quarto render $MainFile --output-dir $out 2>&1 | ForEach-Object { "$_" } |
        Where-Object { $_ -match "ERROR|WARN|Output created" } | ForEach-Object { Write-Host $_ }
    $ErrorActionPreference = "Stop"
    if ($LASTEXITCODE -ne 0) { throw "quarto render failed with exit code $LASTEXITCODE" }
} finally {
    Pop-Location
}
$gi = Join-Path $src ".gitignore"
if (Test-Path $gi) { Remove-Item $gi }

$html = Join-Path $out ([IO.Path]::ChangeExtension($MainFile, ".html"))
if (-not $KeepSourceSans) {
    $text = [IO.File]::ReadAllText($html)
    $before = $text.Length
    $pattern = '<link href="data:text/css,([^"]*)"'
    $text = [regex]::Replace($text, $pattern, {
        param($m)
        $css = [uri]::UnescapeDataString($m.Groups[1].Value)
        if ($css -notmatch "Source Sans Pro") { return $m.Value }
        $css = [regex]::Replace($css, "(?s)@font-face\s*\{[^{}]*?Source Sans Pro[^{}]*\}", "")
        $b64 = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($css))
        return '<link href="data:text/css;base64,' + $b64 + '"'
    })
    [IO.File]::WriteAllText($html, $text, (New-Object Text.UTF8Encoding $false))
    Write-Host ("Removed {0:N1} MB of unused Source Sans Pro." -f (($before - $text.Length) / 1MB))
}

# Data and trained models: if the talk has prebuild.py, it downloads what is missing, retrains only when its
# inputs changed (it keeps its own hashes in outputs/<talk>/cache/) and writes data-cache.json, injected here as
# window.DATA_CACHE. -Retrain forces training.
$prebuild = Join-Path $src "prebuild.py"
if (Test-Path $prebuild) {
    $cacheDir = Join-Path $out "cache"
    New-Item -ItemType Directory -Force $cacheDir | Out-Null
    $pyArgs = @($prebuild, $cacheDir)
    if ($Retrain) { $pyArgs += "--retrain" }
    $env:PYTHONIOENCODING = "utf-8"
    $ErrorActionPreference = "Continue"
    & python @pyArgs 2>&1 | ForEach-Object { Write-Host "$_" }
    $ErrorActionPreference = "Stop"
    if ($LASTEXITCODE -ne 0) { throw "python prebuild.py failed with exit code $LASTEXITCODE" }
    $dataJson = Join-Path $cacheDir "data-cache.json"
    $text = [IO.File]::ReadAllText($html)
    $inject = "<script>window.DATA_CACHE = " + [IO.File]::ReadAllText($dataJson).Trim() + ";</script>`n</head>"
    $i = $text.IndexOf("</head>")
    $text = $text.Substring(0, $i) + $inject + $text.Substring($i + "</head>".Length)
    [IO.File]::WriteAllText($html, $text, (New-Object Text.UTF8Encoding $false))
}

# Heavy data of interactive slides: if the talk has precompute.js, its result is injected into the HTML as
# window.WIDGET_CACHE. The result is cached in outputs/<talk>/cache/ and reused while the inputs are unchanged:
# precompute.js, lib-d3.min.js, the "core" part of widgets.js (between "---- core start/end ----") and
# data-cache.json from prebuild.py, which precompute.js reads for the scan of trading rules.
$pre = Join-Path $src "precompute.js"
if (Test-Path $pre) {
    $cacheDir = Join-Path $out "cache"
    New-Item -ItemType Directory -Force $cacheDir | Out-Null
    $cacheJson = Join-Path $cacheDir "widget-cache.json"
    $hashFile = Join-Path $cacheDir "inputs.sha256"
    $widgets = [IO.File]::ReadAllText((Join-Path $src "widgets.js"))
    $m = [regex]::Match($widgets, "(?s)---- core start ----.*?---- core end ----")
    $core = if ($m.Success) { $m.Value } else { $widgets }
    $dataJson = Join-Path $cacheDir "data-cache.json"
    $dataText = if (Test-Path $dataJson) { [IO.File]::ReadAllText($dataJson) } else { "" }
    $inputs = [IO.File]::ReadAllText($pre) + $core + [IO.File]::ReadAllText((Join-Path $src "lib-d3.min.js")) + $dataText
    $sha = [Security.Cryptography.SHA256]::Create()
    $hash = -join ($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($inputs)) | ForEach-Object { $_.ToString("x2") })
    $old = if (Test-Path $hashFile) { (Get-Content $hashFile -Raw).Trim() } else { "" }
    if ($ForcePrecompute -or $old -ne $hash -or -not (Test-Path $cacheJson)) {
        Push-Location $src
        try {
            if (Test-Path $dataJson) { & node precompute.js $cacheJson $dataJson } else { & node precompute.js $cacheJson }
            if ($LASTEXITCODE -ne 0) { throw "node precompute.js failed with exit code $LASTEXITCODE" }
        } finally {
            Pop-Location
        }
        Set-Content -Path $hashFile -Value $hash -Encoding ascii
    } else {
        Write-Host "Precompute: inputs unchanged, reusing outputs/$Talk/cache/widget-cache.json."
    }
    $text = [IO.File]::ReadAllText($html)
    $inject = "<script>window.WIDGET_CACHE = " + [IO.File]::ReadAllText($cacheJson).Trim() + ";</script>`n</head>"
    $i = $text.IndexOf("</head>")
    if ($i -lt 0) { throw "No </head> in $html" }
    $text = $text.Substring(0, $i) + $inject + $text.Substring($i + "</head>".Length)
    [IO.File]::WriteAllText($html, $text, (New-Object Text.UTF8Encoding $false))
}

$size = (Get-Item $html).Length / 1MB
$rel = (Resolve-Path $html).Path.Substring((Resolve-Path $root).Path.Length + 1)
Write-Host ("Output: {0} ({1:N1} MB)" -f $html, $size)
Write-Host ("Link: [{0}]({0})" -f ($rel -replace '\\', '/'))
