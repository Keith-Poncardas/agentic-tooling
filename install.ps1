# Plug-and-play Windows installer for agentic-tooling (atool)
# Usage:
#   irm https://raw.githubusercontent.com/Keith-Poncardas/agentic-tooling/main/install.ps1 | iex
# Optional version pin:
#   $env:ATOOL_REF = "v0.1.0"; irm https://raw.githubusercontent.com/Keith-Poncardas/agentic-tooling/main/install.ps1 | iex

$ErrorActionPreference = "Stop"

$RepoBase = "https://github.com/Keith-Poncardas/agentic-tooling.git"
$Ref = $env:ATOOL_REF
$InstallSource = if ($Ref) { "git+$RepoBase@$Ref" } else { "git+$RepoBase" }
$LocalBin = Join-Path $env:USERPROFILE ".local\bin"

function Add-ToCurrentPath {
    param([string]$Dir)
    if ((Test-Path $Dir) -and (-not (($env:PATH -split ";") -contains $Dir))) {
        $env:PATH = "$Dir;$env:PATH"
    }
}

function Ensure-ProfilePath {
    param([string]$ProfilePath, [string]$Dir)
    $markerStart = "# >>> agentic-tooling (atool) PATH >>>"
    $markerEnd = "# <<< agentic-tooling (atool) PATH <<<"
    $snippet = @"
$markerStart
if ((Test-Path "$Dir") -and (-not ((`$env:PATH -split ";") -contains "$Dir"))) {
    `$env:PATH = "$Dir;`$env:PATH"
}
$markerEnd
"@
    $parent = Split-Path -Parent $ProfilePath
    if (-not (Test-Path $parent)) {
        New-Item -ItemType Directory -Path $parent -Force | Out-Null
    }
    if (-not (Test-Path $ProfilePath)) {
        Set-Content -Path $ProfilePath -Value $snippet -Encoding UTF8
        return
    }
    $existing = Get-Content -Path $ProfilePath -Raw -ErrorAction SilentlyContinue
    if ($existing -and ($existing -like "*$markerStart*")) {
        return
    }
    Add-Content -Path $ProfilePath -Value "`r`n$snippet" -Encoding UTF8
}

Write-Host "==> Installing agentic-tooling (atool)..." -ForegroundColor Cyan

# 1. Ensure uv is installed and on current PATH
Add-ToCurrentPath $LocalBin
Add-ToCurrentPath (Join-Path $env:LOCALAPPDATA "Microsoft\WinGet\Links")

if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Write-Host "==> 'uv' not found; installing uv..." -ForegroundColor Yellow
    Invoke-RestMethod "https://astral.sh/uv/install.ps1" | Invoke-Expression
    Add-ToCurrentPath $LocalBin
}

if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    throw "Could not locate 'uv' after installation. Please restart your terminal and re-run."
}

# 2. Install or upgrade atool directly from GitHub
Write-Host "==> Installing atool from $InstallSource" -ForegroundColor Cyan
uv tool install --reinstall --upgrade $InstallSource

# 3. Persist PATH for Windows User registry + current session + PowerShell profiles
uv tool update-shell | Out-Null
Add-ToCurrentPath $LocalBin

$docsDir = [Environment]::GetFolderPath("MyDocuments")
if ($docsDir) {
    Ensure-ProfilePath (Join-Path $docsDir "WindowsPowerShell\Microsoft.PowerShell_profile.ps1") $LocalBin
    Ensure-ProfilePath (Join-Path $docsDir "PowerShell\Microsoft.PowerShell_profile.ps1") $LocalBin
}

# 4. Verify immediately in this session
$versionOut = & atool --version
Write-Host ""
Write-Host "Successfully installed: $versionOut" -ForegroundColor Green
Write-Host "Ready to use right now (no PATH setup or IDE restart required):" -ForegroundColor Cyan
Write-Host "  atool init my-project --agent antigravity,claude"
Write-Host "  atool init --here --agent antigravity"
