# Install the npu harness for Claude Code, Codex, Cursor and Antigravity.
# Usage: .\install.ps1 [--target all|claude|codex|cursor|antigravity] [--scope project|user]
#                      [--project-dir DIR] [--no-cli] [--dry-run]
# Run it from a clone of the repository; see scripts/install.py for details.
$ErrorActionPreference = "Stop"
$python = Get-Command python3 -ErrorAction SilentlyContinue
if (-not $python) { $python = Get-Command python -ErrorAction SilentlyContinue }
if (-not $python) {
    Write-Error "install.ps1: Python 3.11 or newer is required (python not found)."
    exit 1
}
& $python.Source (Join-Path $PSScriptRoot "scripts/install.py") @args
exit $LASTEXITCODE
