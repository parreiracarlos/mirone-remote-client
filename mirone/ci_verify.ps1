# MIRONE REMOTE - CI gate and recursive SHA-256 manifest for one artifact folder.
# Fails the build if a public RustDesk server, the other profile, a RustDesk-branded
# version resource or a stray file from the other build is found (QA F1/F4/F5/F7).
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Dir,
    [Parameter(Mandatory)][ValidateSet('full', 'portable-folder', 'portable-single')][string]$Kind
)
$ErrorActionPreference = 'Stop'
$Dir = (Resolve-Path -LiteralPath $Dir).Path
$fail = [Collections.Generic.List[string]]::new()

# 1. Public RustDesk servers must not appear in any shipped binary (ASCII or UTF-16LE).
$forbidden = 'rs-ny.rustdesk.com', 'rs-sg.rustdesk.com', 'rs-cn.rustdesk.com', 'api.rustdesk.com', 'admin.rustdesk.com'
$bins = Get-ChildItem -LiteralPath $Dir -Recurse -File | Where-Object { $_.Extension -in '.exe', '.dll', '.so' }
foreach ($b in $bins) {
    $bytes = [IO.File]::ReadAllBytes($b.FullName)
    $a = [Text.Encoding]::ASCII.GetString($bytes); $u = [Text.Encoding]::Unicode.GetString($bytes)
    foreach ($h in $forbidden) { if ($a.Contains($h) -or $u.Contains($h)) { $fail.Add("servidor público '$h' em $($b.Name)") } }
}

# 2. Profile identity and no cross-build contamination.
$names = @(Get-ChildItem -LiteralPath $Dir -File | ForEach-Object Name)
switch ($Kind) {
    'full' {
        $want = 'MironeRemoteFull'; $other = 'MironeRemotePortable'
        foreach ($n in 'MironeRemote.exe', 'MIRONE-PILOT.md') { if ($names -contains $n) { $fail.Add("ficheiro do build Portable no FULL: $n") } }
        if ($names -notcontains 'MironeRemoteFull.exe') { $fail.Add('MironeRemoteFull.exe em falta') }
        $exes = @('MironeRemoteFull.exe')
    }
    'portable-folder' {
        $want = 'MironeRemotePortable'; $other = 'MironeRemoteFull'
        if ($names -contains 'MironeRemoteFull.exe') { $fail.Add('MironeRemoteFull.exe no build Portable') }
        $exes = @('MironeRemote.exe')
    }
    'portable-single' { $want = $null; $other = $null; $exes = @('MironeRemote.exe') }
}
if ($want) {
    $dll = [Text.Encoding]::ASCII.GetString([IO.File]::ReadAllBytes((Join-Path $Dir 'librustdesk.dll')))
    if (-not $dll.Contains($want)) { $fail.Add("perfil $want ausente na librustdesk.dll") }
    if ($dll.Contains($other)) { $fail.Add("perfil $other presente na librustdesk.dll") }
}

# 3. Product presentation (legal copyright notice is intentionally preserved).
foreach ($e in $exes) {
    $v = (Get-Item -LiteralPath (Join-Path $Dir $e)).VersionInfo
    foreach ($f in 'ProductName', 'FileDescription', 'CompanyName', 'InternalName', 'OriginalFilename') {
        if ("$($v.$f)" -match 'RustDesk|rustdesk|Purslane') { $fail.Add("$e ${f}: '$($v.$f)'") }
    }
    if ($v.ProductName -ne 'MIRONE REMOTE') { $fail.Add("$e ProductName: '$($v.ProductName)'") }
}

if ($fail.Count) { $fail | ForEach-Object { Write-Host "FALHA: $_" }; throw "Verificação MIRONE falhou ($Kind): $($fail.Count) problema(s)." }

# 4. Recursive manifest (sha256sum format, relative paths with '/'), excluding itself.
$out = Join-Path $Dir 'SHA256SUMS.txt'
if (Test-Path -LiteralPath $out) { Remove-Item -LiteralPath $out }
$lines = Get-ChildItem -LiteralPath $Dir -Recurse -File | ForEach-Object {
    $rel = $_.FullName.Substring($Dir.Length).TrimStart('\', '/').Replace('\', '/')
    "{0}  {1}" -f (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant(), $rel
} | Sort-Object { $_.Substring(66) } -Culture ([Globalization.CultureInfo]::InvariantCulture)
[IO.File]::WriteAllLines($out, [string[]]$lines, [Text.UTF8Encoding]::new($false))
Write-Host "Verificação MIRONE OK ($Kind): $($bins.Count) binários analisados; manifesto com $($lines.Count) ficheiros."
