param(
    [string]$WslDistro = "Ubuntu",
    [string]$AisaqRootWsl = "/home/$env:USERNAME/aisaq-diskann",
    [string]$Query = "Find the Q3 2025 contract that mentions penalty clauses"
)

$ErrorActionPreference = "Stop"
$ts = Get-Date -Format "yyyyMMdd_HHmmss"
New-Item -ItemType Directory -Force -Path "audits" | Out-Null

# Build WSL path for current workspace.
$workspaceWin = (Get-Location).Path
$workspaceDrive = $workspaceWin.Substring(0,1).ToLower()
$workspaceRest = $workspaceWin.Substring(2).Replace("\","/")
$workspaceWsl = "/mnt/$workspaceDrive/$workspaceRest"

# Preflight: require at least one installed WSL distro.
$installedDistros = @(wsl -l -q 2>$null | ForEach-Object { $_.Trim() } | Where-Object { $_ })
if ($installedDistros.Count -eq 0) {
    throw @"
No WSL distributions are installed yet.
Run:
  wsl.exe --list --online
  wsl.exe --install Ubuntu
Then run this script again.
"@
}
if (-not ($installedDistros -contains $WslDistro)) {
    throw "WSL distro '$WslDistro' not found. Installed distros: $($installedDistros -join ', '). Re-run with -WslDistro <name>."
}

# 1) Build AiSAQ in WSL (idempotent).
$buildLog = "audits/demo_wsl_build_$ts.log"
wsl -d $WslDistro bash -lc "AISAQ_ROOT=$AisaqRootWsl bash $workspaceWsl/scripts/setup_wsl_aisaq.sh" 2>&1 | Tee-Object -FilePath $buildLog
if ($LASTEXITCODE -ne 0) {
    throw "WSL build step failed. See $buildLog"
}

# 2) Build index from Windows-side script using WSL-mounted AiSAQ path.
$aisaqRootWin = "\\wsl.localhost\$WslDistro$($AisaqRootWsl -replace '/','\')"

$indexLog = "audits/demo_index_$ts.log"
.venv\Scripts\python scripts\build_aisaq_index.py --root data/sample_drive --aisaq-root $aisaqRootWin --index-dir data/aisaq_index 2>&1 | Tee-Object -FilePath $indexLog
if ($LASTEXITCODE -ne 0) {
    throw "Index build failed. See $indexLog"
}

# 3) Smoke query.
$smokeLog = "audits/demo_smoke_$ts.log"
.venv\Scripts\python scripts\run_query.py $Query --aisaq-root $aisaqRootWin 2>&1 | Tee-Object -FilePath $smokeLog
if ($LASTEXITCODE -ne 0) {
    throw "Smoke query failed. See $smokeLog"
}

Write-Host "Demo helper completed."
Write-Host "Logs:"
Write-Host "  $buildLog"
Write-Host "  $indexLog"
Write-Host "  $smokeLog"
