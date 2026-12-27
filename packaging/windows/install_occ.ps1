param([Parameter(Mandatory = $true)][string]$AppRoot)

$ErrorActionPreference = 'Stop'
$occFolder = 'occ-0.9.7-windows-x86_64'
$url = 'https://github.com/peterspackman/occ/releases/download/v0.9.7/occ-0.9.7-windows-x86_64.tar.xz'
$sha256 = '4E13A6C297E984936784AAF27FEB477C71CFC88F6B6A89BD3087CADDD9690CB8'
$staging = $null
$installFailed = $false

function Test-OccDistribution([string]$Path) {
    return (Test-Path -LiteralPath (Join-Path $Path 'bin\occ.exe') -PathType Leaf) -and
        (Test-Path -LiteralPath (Join-Path $Path 'share\occ\solvent\smd.json') -PathType Leaf)
}

try {
    $package = Join-Path (Resolve-Path -LiteralPath $AppRoot).Path 'tools\crystal_habit\occ-crystalclear-package'
    if (-not (Test-Path -LiteralPath (Join-Path $package 'Run-CrystalClear.ps1') -PathType Leaf)) {
        throw 'CrystEngKit CrystalClear launcher was not found.'
    }
    $destination = Join-Path $package $occFolder
    $manualRoot = Join-Path $HOME 'Documents\OCC-CrystalClear'
    if ((Test-Path -LiteralPath (Join-Path $manualRoot 'Run-CrystalClear.ps1') -PathType Leaf) -and
        (Test-OccDistribution (Join-Path $manualRoot $occFolder))) {
        Write-Host 'Using the existing OCC installation under Documents\OCC-CrystalClear.'
    } elseif (Test-OccDistribution $destination) {
        Write-Host 'OCC 0.9.7 is already installed.'
    } else {
        if (Test-Path -LiteralPath $destination) {
            throw "An incomplete OCC folder already exists at $destination. Move it aside before retrying."
        }
        $tar = Get-Command tar.exe -ErrorAction Stop
        $staging = (New-Item -ItemType Directory -Path (Join-Path $package ('.occ-install-' + [guid]::NewGuid().ToString('N')))).FullName
        $archive = Join-Path $staging 'occ.tar.xz'
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        Write-Host 'Downloading OCC 0.9.7 from its official GitHub release (about 19 MB)...'
        Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $archive -TimeoutSec 180
        if ((Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash -ne $sha256) {
            throw 'OCC download checksum verification failed.'
        }
        & $tar.Source -xf $archive -C $staging
        if ($LASTEXITCODE -ne 0) { throw "OCC archive extraction failed ($LASTEXITCODE)." }
        $extracted = Join-Path $staging $occFolder
        if (-not (Test-OccDistribution $extracted)) {
            throw 'The archive did not contain the expected OCC executable and data.'
        }
        [IO.Directory]::Move($extracted, $destination)
        Write-Host "OCC installed at $destination."
    }
} catch {
    $installFailed = $true
    [Console]::Error.WriteLine("Optional OCC setup failed: $($_.Exception.Message) See the CrystEngKit README for manual installation.")
} finally {
    if ($staging) {
        $resolved = Resolve-Path -LiteralPath $staging -ErrorAction SilentlyContinue
        if ($resolved -and [IO.Path]::GetDirectoryName($resolved.Path) -eq $package -and
            [IO.Path]::GetFileName($resolved.Path) -match '^\.occ-install-[0-9a-f]{32}$') {
            Remove-Item -LiteralPath $resolved.Path -Recurse -Force -ErrorAction SilentlyContinue
        }
    }
}
if ($installFailed) { exit 1 }
