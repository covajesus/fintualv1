<#
.SYNOPSIS
  Windows equivalent of the Makefile.
.EXAMPLE
  ./scripts/tasks.ps1 setup
  ./scripts/tasks.ps1 up          # MySQL-backed backend + frontend
  ./scripts/tasks.ps1 up-memory   # no database needed (data lives in memory)
  ./scripts/tasks.ps1 test
#>
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('setup', 'migrate', 'up', 'up-memory', 'test', 'test-backend', 'test-frontend', 'e2e', 'lint', 'typecheck', 'format')]
    [string]$Task
)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root 'backend'
$Frontend = Join-Path $Root 'frontend'
$Venv = Join-Path $Backend '.venv\Scripts'

function Invoke-Step([string]$Directory, [scriptblock]$Block) {
    Push-Location $Directory
    try {
        & $Block
        if ($LASTEXITCODE -ne 0) { throw "Step failed with exit code $LASTEXITCODE" }
    }
    finally { Pop-Location }
}

function Start-Servers([hashtable]$BackendEnv) {
    $envPrefix = ($BackendEnv.GetEnumerator() | ForEach-Object { "`$env:$($_.Key)='$($_.Value)';" }) -join ' '
    Start-Process powershell -ArgumentList '-NoExit', '-Command', "cd '$Backend'; $envPrefix & '$Venv\uvicorn.exe' app.api.main:app --reload --port 8000"
    Start-Process powershell -ArgumentList '-NoExit', '-Command', "cd '$Frontend'; npm run dev"
    Write-Host 'Backend:  http://127.0.0.1:8000/docs'
    Write-Host 'Frontend: http://localhost:5173'
}

switch ($Task) {
    'setup' {
        Invoke-Step $Backend { python -m venv .venv; & "$Venv\python.exe" -m pip install -e '.[dev]' }
        Invoke-Step $Frontend { npm ci; npx playwright install chromium }
    }
    'migrate' { Invoke-Step $Backend { & "$Venv\alembic.exe" upgrade head } }
    'up' {
        Invoke-Step $Backend { & "$Venv\alembic.exe" upgrade head }
        Start-Servers @{}
    }
    'up-memory' { Start-Servers @{ PERSISTENCE_BACKEND = 'memory' } }
    'test-backend' {
        Invoke-Step $Backend { & "$Venv\python.exe" -m pytest --cov=app --cov-report=term-missing }
        Invoke-Step $Backend { & "$Venv\python.exe" -m pytest tests/unit/domain --cov=app/domain --cov-fail-under=95 -q }
    }
    'test-frontend' { Invoke-Step $Frontend { npm run test:unit } }
    'e2e' { Invoke-Step $Frontend { npm run test:e2e } }
    'test' {
        & $PSCommandPath test-backend
        & $PSCommandPath test-frontend
        & $PSCommandPath e2e
    }
    'lint' {
        Invoke-Step $Backend { & "$Venv\ruff.exe" check .; & "$Venv\ruff.exe" format --check . }
        Invoke-Step $Frontend { npm run lint }
    }
    'typecheck' {
        Invoke-Step $Backend { & "$Venv\mypy.exe" app }
        Invoke-Step $Frontend { npm run typecheck }
    }
    'format' {
        Invoke-Step $Backend { & "$Venv\ruff.exe" check --fix .; & "$Venv\ruff.exe" format . }
        Invoke-Step $Frontend { npm run format }
    }
}
