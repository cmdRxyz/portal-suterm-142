<#
.SYNOPSIS
    Automated server bootstrap for Portal SUTERM Seccion 142 (Windows).
.DESCRIPTION
    Installs and verifies system dependencies (Python 3.12, Node.js LTS, Git,
    Docker, Ollama) via Scoop/Winget, installs Python (pip) and frontend (npm)
    packages, pulls Ollama RAG models, starts PostgreSQL 16 via Docker Compose,
    and runs Alembic migrations + initial seed.
#>
param(
    [switch]$SkipSystemInstall,
    [switch]$SkipOllamaPull,
    [switch]$SkipDatabaseBootstrap
)

$ErrorActionPreference = 'Stop'
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Set-Location $RepoRoot

function Ensure-Command {
    param([string]$Name, [string]$ScoopPkg, [string]$WingetId)
    if (Get-Command $Name -ErrorAction SilentlyContinue) {
        Write-Host "[OK] $Name already installed." -ForegroundColor Green
        return
    }
    if ($SkipSystemInstall) {
        throw "Missing required tool '$Name' (rerun without -SkipSystemInstall)."
    }
    if ($ScoopPkg -and (Get-Command scoop -ErrorAction SilentlyContinue)) {
        Write-Host "[INSTALL] Installing $ScoopPkg via Scoop..." -ForegroundColor Cyan
        scoop install $ScoopPkg
    } elseif ($WingetId -and (Get-Command winget -ErrorAction SilentlyContinue)) {
        Write-Host "[INSTALL] Installing $WingetId via Winget..." -ForegroundColor Cyan
        winget install --id $WingetId --exact --accept-source-agreements --accept-package-agreements
    } else {
        throw "Cannot auto-install '$Name'. Install Scoop or Winget, or install $Name manually."
    }
}

Write-Host "=== 1. System dependencies ===" -ForegroundColor Yellow
Ensure-Command -Name 'git'    -ScoopPkg 'git'         -WingetId 'Git.Git'
Ensure-Command -Name 'python' -ScoopPkg 'python'      -WingetId 'Python.Python.3.12'
Ensure-Command -Name 'node'   -ScoopPkg 'nodejs-lts'  -WingetId 'OpenJS.NodeJS.LTS'
Ensure-Command -Name 'docker' -ScoopPkg ''            -WingetId 'Docker.DockerDesktop'
Ensure-Command -Name 'ollama' -ScoopPkg 'ollama'      -WingetId 'Ollama.Ollama'

Write-Host "=== 2. Environment file ===" -ForegroundColor Yellow
if (-not (Test-Path (Join-Path $RepoRoot '.env'))) {
    Copy-Item (Join-Path $RepoRoot '.env.example') (Join-Path $RepoRoot '.env')
    Write-Host "[WARN] Created .env from .env.example. Update production secrets before go-live!" -ForegroundColor DarkYellow
}

Write-Host "=== 3. Python virtual environment & pip requirements ===" -ForegroundColor Yellow
$VenvDir = Join-Path $RepoRoot '.venv'
$PythonExe = Join-Path $VenvDir 'Scripts\python.exe'
if (-not (Test-Path $PythonExe)) {
    python -m venv $VenvDir
}
& $PythonExe -m pip install --upgrade pip
& $PythonExe -m pip install -r (Join-Path $RepoRoot 'requirements.txt')

Write-Host "=== 4. Frontend dependencies & production build ===" -ForegroundColor Yellow
Push-Location (Join-Path $RepoRoot 'frontend')
try {
    npm.cmd ci
    npm.cmd run build
} finally {
    Pop-Location
}

if (-not $SkipOllamaPull) {
    Write-Host "=== 5. Ollama RAG models ===" -ForegroundColor Yellow
    ollama pull qwen3-embedding
    ollama pull qwen3:0.6b
}

if (-not $SkipDatabaseBootstrap) {
    Write-Host "=== 6. PostgreSQL 16 (Docker Compose) + Alembic + Seed ===" -ForegroundColor Yellow
    docker compose up -d
    Start-Sleep -Seconds 3
    Push-Location (Join-Path $RepoRoot 'backend')
    try {
        & $PythonExe -m alembic upgrade head
        & $PythonExe seed.py
    } finally {
        Pop-Location
    }
}

Write-Host "=== 7. Backend unit test verification ===" -ForegroundColor Yellow
Push-Location (Join-Path $RepoRoot 'backend')
try {
    & $PythonExe -B -m unittest discover -s tests -v
} finally {
    Pop-Location
}

Write-Host "`n[DONE] Server bootstrap complete. Review docs/DESPLIEGUE_SERVIDOR_CTM.md before go-live." -ForegroundColor Green
