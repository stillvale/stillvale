# Installs or updates Stillvale on Windows.
& {
    $ErrorActionPreference = 'Stop'
    $url = if ($env:STILLVALE_URL) { $env:STILLVALE_URL } else { 'https://github.com/stillvale/stillvale/releases/latest/download' }
    $file = 'Stillvale-Windows-x64.exe'
    $tmp = Join-Path ([IO.Path]::GetTempPath()) "stillvale-$([guid]::NewGuid())"
    New-Item -ItemType Directory $tmp | Out-Null
    try {
        Write-Host "Downloading $file"
        foreach ($name in $file, 'SHA256SUMS') {
            curl.exe -fsSL -o "$tmp\$name" "$url/$name"
            if ($LASTEXITCODE) { throw "Could not download $name." }
        }
        $expected = (Select-String -Path "$tmp\SHA256SUMS" -Pattern "^(\w{64}) [ *]$([regex]::Escape($file))$").Matches[0].Groups[1].Value
        if ((Get-FileHash "$tmp\$file" -Algorithm SHA256).Hash -ne $expected) {
            throw 'The download is damaged. Try again.'
        }
        Write-Host 'Installing'
        $setup = Start-Process "$tmp\$file" /S -PassThru
        $null = $setup.Handle # Without this, Windows PowerShell loses the exit code.
        $setup.WaitForExit()
        if ($setup.ExitCode) {
            throw "Setup failed ($($setup.ExitCode)). If WebView2 is missing, connect to the internet and try again."
        }
        # The installer adds this for new terminals.
        $bin = "$env:LOCALAPPDATA\Stillvale\bin"
        if ($env:Path -split ';' -notcontains $bin) { $env:Path += ";$bin" }
        Write-Host 'Installed. Open Stillvale from the Start menu, or run: stillvale'
    } finally {
        Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
    }
}
