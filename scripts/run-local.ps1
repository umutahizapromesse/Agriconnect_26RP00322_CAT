param(
    [int]$Port = 8080
)

$ErrorActionPreference = 'Stop'
$projectDir = Split-Path -Parent $PSScriptRoot
$venvDir = Join-Path $projectDir '.venv'
$venvPython = Join-Path $venvDir 'Scripts\python.exe'
$requirements = Join-Path $projectDir 'requirements.txt'

Set-Location $projectDir

$installRequirements = $false
if (-not (Test-Path $venvPython)) {
    python -m venv $venvDir
    if ($LASTEXITCODE -ne 0) {
        throw 'Could not create the local Python virtual environment.'
    }
    $installRequirements = $true
}

if (-not $installRequirements) {
    & $venvPython -c 'import flask, werkzeug' 2>$null
    $installRequirements = ($LASTEXITCODE -ne 0)
}
if ($installRequirements) {
    & $venvPython -m pip install -r $requirements
    if ($LASTEXITCODE -ne 0) {
        throw 'Could not install project requirements into .venv.'
    }
}

$configDir = Join-Path $env:LOCALAPPDATA 'AgriConnect'
New-Item -ItemType Directory -Path $configDir -Force | Out-Null

function Get-OrCreateSecret([string]$FileName) {
    $secretPath = Join-Path $configDir $FileName
    if (Test-Path $secretPath) {
        $existing = [System.IO.File]::ReadAllText($secretPath).Trim()
        if ($existing.Length -ge 32) {
            return $existing
        }
    }

    $bytes = New-Object byte[] 32
    $generator = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try {
        $generator.GetBytes($bytes)
    }
    finally {
        $generator.Dispose()
    }
    $secret = ([System.BitConverter]::ToString($bytes)).Replace('-', '').ToLowerInvariant()
    [System.IO.File]::WriteAllText($secretPath, $secret, [System.Text.Encoding]::ASCII)
    return $secret
}

$env:AGRI_API_KEY = Get-OrCreateSecret 'local-api-key'
$env:AGRI_SESSION_SECRET = Get-OrCreateSecret 'session-secret'
$env:AGRI_DATABASE_PATH = Join-Path $projectDir 'instance\agriconnect.sqlite3'
$env:APP_ENV = 'local'
$env:AGRI_SECURE_COOKIE = 'false'
New-Item -ItemType Directory -Path (Join-Path $projectDir 'instance') -Force | Out-Null

Write-Output "AgriConnect is starting at http://127.0.0.1:$Port"
Write-Output 'Keep this window open while using the app. Press Ctrl+C to stop.'
& $venvPython -m flask --app app run --host 127.0.0.1 --port $Port
