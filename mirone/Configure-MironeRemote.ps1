# Run locally, as your normal Windows user. No credentials are embedded.
# Copy the server configuration STRING from your authenticated RD Panel first.
[CmdletBinding()]
param([string]$Executable = (Join-Path $PSScriptRoot 'MironeRemote.exe'))
$ErrorActionPreference = 'Stop'
if (!(Test-Path -LiteralPath $Executable -PathType Leaf)) { throw 'MironeRemote.exe not found.' }
$cfg = (Get-Clipboard -Raw).Trim()
if ($cfg.Length -gt 230 -or $cfg -notmatch '^[A-Za-z0-9_=-]+$') {
    throw 'Copy the configuration string from RD Panel > Install client > Manual setup.'
}
$chars = $cfg.ToCharArray()
[array]::Reverse($chars)
$b64 = (-join $chars).Replace('-', '+').Replace('_', '/')
$b64 += '=' * ((4 - ($b64.Length % 4)) % 4)
$decoded = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($b64))
$obj = $decoded | ConvertFrom-Json
if (!$obj.host -or !$obj.relay -or !$obj.api -or !$obj.key) {
    throw 'Configuration must contain host, relay, api and public key.'
}
$api = [Uri]$obj.api
if (!$api.IsAbsoluteUri -or $api.Scheme -ne 'https' -or $api.UserInfo) { throw 'API must use HTTPS.' }
if ([Convert]::FromBase64String([string]$obj.key).Length -ne 32) { throw 'Invalid server public key.' }
if (@($obj.PSObject.Properties.Name | Where-Object { $_ -notin @('host','relay','api','key') }).Count -ne 0) {
    throw 'Unexpected fields; no credentials or other data may be embedded.'
}
$folder = Join-Path $env:LOCALAPPDATA 'MR'
$target = Join-Path $folder ("MironeRemote--" + $cfg + ".exe")
if ($target.Length -ge 260) { throw 'Configuration filename exceeds legacy Windows path limit.' }
Write-Host "ID: $($obj.host)"
Write-Host "Relay: $($obj.relay)"
Write-Host "API: $($obj.api)"
if ((Read-Host 'Confirm these are YOUR server addresses [S/N]') -notmatch '^[sSyY]$') { return }
New-Item -ItemType Directory -Path $folder -Force | Out-Null
if (Test-Path -LiteralPath $target) {
    if ((Get-FileHash -LiteralPath $target).Hash -ne (Get-FileHash -LiteralPath $Executable).Hash) {
        $backup = $target + '.backup-' + (Get-Date -Format yyyyMMddHHmmss)
        if (Test-Path -LiteralPath $backup) { throw 'Backup already exists.' }
        Copy-Item -LiteralPath $target -Destination $backup
        if ((Get-FileHash -LiteralPath $backup).Hash -ne (Get-FileHash -LiteralPath $target).Hash) { throw 'Backup verification failed.' }
        Copy-Item -LiteralPath $Executable -Destination $target -Force
    }
} else {
    Copy-Item -LiteralPath $Executable -Destination $target
}
if ((Get-FileHash -LiteralPath $target).Hash -ne (Get-FileHash -LiteralPath $Executable).Hash) { throw 'Copy verification failed.' }
$link = Join-Path ([Environment]::GetFolderPath('Desktop')) 'MIRONE REMOTE (Pilot 2).lnk'
if (Test-Path -LiteralPath $link) {
    $backup = $link + '.backup-' + (Get-Date -Format yyyyMMddHHmmss)
    if (Test-Path -LiteralPath $backup) { throw 'Shortcut backup already exists.' }
    Copy-Item -LiteralPath $link -Destination $backup
}
$ws = New-Object -ComObject WScript.Shell
$shortcut = $ws.CreateShortcut($link)
$shortcut.TargetPath = $target
$shortcut.WorkingDirectory = $folder
$shortcut.IconLocation = "$target,0"
$shortcut.Description = 'MIRONE REMOTE - Private remote controller'
$shortcut.Save()
Write-Host 'Configured desktop shortcut. Sign in normally when you open it.'
