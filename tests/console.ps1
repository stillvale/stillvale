# Runs the stillvale command in a real terminal window and reads what it shows.
# Usage: tests/console.ps1 <version>
param([string]$Version, [string]$Output)
if (-not $Output) {
    $Output = New-TemporaryFile
    Start-Process -Wait powershell "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`" $Version `"$Output`""
    $shown = Get-Content -Raw $Output
    $shown
    if ($shown -notmatch "(?s)first\s+$([regex]::Escape($Version))\s+second.*stillvale update --check.*third.*Unknown command: nothing.*code 2") {
        throw 'The terminal does not show the right output.'
    }
    return
}
'first' | Out-Host
stillvale version
'second' | Out-Host
stillvale --help
'third' | Out-Host
stillvale nothing
"code $LASTEXITCODE" | Out-Host
$window = $Host.UI.RawUI
$area = New-Object Management.Automation.Host.Rectangle 0, 0, ($window.BufferSize.Width - 1), $window.CursorPosition.Y
$cells = $window.GetBufferContents($area)
$lines = foreach ($y in 0..$cells.GetUpperBound(0)) {
    (-join (0..$cells.GetUpperBound(1) | ForEach-Object { $cells[$y, $_].Character })).TrimEnd()
}
$lines | Set-Content $Output
