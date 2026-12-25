# second-brain setup (Windows). Safe to re-run.
# Optional: -ClaudeDir <path> to target a folder other than ~/.claude (for testing).
# Optional: -DryRun to only print what would happen, without changing anything.
# Optional: -Update to run only "update:" lines (can combine with -DryRun and -Only).
# Optional: -Only <list> to run only matching item name(s) (can combine with -Update and -DryRun).
# Optional: -InstallClients <list> to install chosen missing CLIs from claude,codex,agy (can combine with -DryRun).
param([string]$ClaudeDir = (Join-Path $HOME ".claude"), [switch]$DryRun, [switch]$Update,
      [switch]$Doctor, [switch]$Backup, [string]$Restore, [string]$Remove, [switch]$Apply,
      [switch]$SkipInstalls, [switch]$Uninstall, [string[]]$InstallClients, [string[]]$Only)

# plugin installs/updates clone over HTTPS; SSH fails on machines with no GitHub host key
$env:CLAUDE_CODE_PLUGIN_PREFER_HTTPS = "1"
$repo = $PSScriptRoot
$hasRestore = $PSBoundParameters.ContainsKey('Restore')
$hasRemove = $PSBoundParameters.ContainsKey('Remove')
$hasInstallClients = $PSBoundParameters.ContainsKey('InstallClients')
$hasOnly = $PSBoundParameters.ContainsKey('Only')
$maintOrSkip = [int]$Doctor.IsPresent + [int]$Backup.IsPresent + [int]$hasRestore + [int]$hasRemove + [int]$SkipInstalls.IsPresent + [int]$Uninstall.IsPresent
$setupMode = [int]($Update.IsPresent -or $DryRun.IsPresent -or $hasInstallClients -or $hasOnly)
if (($maintOrSkip + $setupMode) -gt 1 -or ($Update -and $hasInstallClients) -or ($hasOnly -and $hasInstallClients) -or
    ($Apply -and -not ($hasRestore -or $hasRemove -or $Uninstall)) -or
    ($hasRestore -and [string]::IsNullOrWhiteSpace($Restore)) -or
    ($hasRemove -and [string]::IsNullOrWhiteSpace($Remove)) -or $args.Count) {
    throw "Use one setup action (-Update/-Only or -InstallClients can combine with -DryRun, not with each other). -Apply requires -Restore ID, -Remove NAME or -Uninstall."
}
$onlyItems = @()
$matchedOnly = 0
if ($hasOnly) {
    foreach ($part in ($Only -join ',') -split ',') {
        $trimmed = $part.Trim()
        if ([string]::IsNullOrWhiteSpace($trimmed)) { throw "Invalid -Only list" }
        $onlyItems += $trimmed
    }
    if (-not $onlyItems.Count) { throw "Invalid -Only list" }
}
$helper = Join-Path $repo "install\scripts\maintenance.py"
$agySkills = Join-Path $HOME ".gemini\config\skills.json"
function Test-SetupPython {
    if (-not (Get-Command python -ErrorAction SilentlyContinue)) { return $false }
    & python -c "import sys; sys.exit(sys.version_info < (3, 8))"
    return ($LASTEXITCODE -eq 0)
}
function Update-SetupPath {
    $registry = @(([Environment]::GetEnvironmentVariable('Path', 'Machine'),
                   [Environment]::GetEnvironmentVariable('Path', 'User')) -join ';' -split ';' | Where-Object { $_ })
    $extra = @($env:Path -split ';' | Where-Object { $_ -and $_ -notin $registry })
    $env:Path = ($extra + $registry) -join ';'
}
Update-SetupPath
$hasPython = Test-SetupPython
$clientList = ""
$plannedClients = @()
$clientsInstalled = $false
function Install-RequestedClients {
    if (-not $hasInstallClients -or $script:clientsInstalled) { return }
    if ($DryRun) {
        & python $helper --claude $ClaudeDir "--install-clients=$clientList" --preview
        if ($LASTEXITCODE -ne 0) { throw "Client install preview failed" }
        $script:clientsInstalled = $true
        return
    }
    Update-SetupPath
    if (-not (Test-SetupPython)) { throw "Setup needs Python 3.8+" }
    if (-not $script:plannedClients.Count) {
        $resolved = & python $helper "--resolve-clients=$clientList"
        if ($LASTEXITCODE -ne 0) { throw "Invalid -InstallClients value" }
        $script:plannedClients = @($resolved -split '\s+' | Where-Object { $_ })
    }
    & python $helper --claude $ClaudeDir "--install-clients=$clientList"
    if ($LASTEXITCODE -ne 0) { throw "Client installation failed" }
    Update-SetupPath
    foreach ($vendor in $script:plannedClients) {
        if (-not (Get-Command $vendor -ErrorAction SilentlyContinue)) {
            throw "Requested client not found on PATH after install: $vendor"
        }
    }
    $script:clientsInstalled = $true
}
if ($hasInstallClients) {
    $clientList = $InstallClients -join ','
    if ([string]::IsNullOrWhiteSpace($clientList)) { throw "Invalid client list (valid: claude, codex, agy)" }
    if ($hasPython) {
        $resolved = & python $helper "--resolve-clients=$clientList"
        if ($LASTEXITCODE -ne 0) { throw "Invalid -InstallClients value" }
        $plannedClients = @($resolved -split '\s+' | Where-Object { $_ })
    } elseif ($DryRun) {
        throw "Preview needs Python 3.8+"
    } else {
        foreach ($p in ($clientList -split ',')) {
            if ([string]::IsNullOrWhiteSpace($p)) { throw "Invalid client list (valid: claude, codex, agy)" }
            if ($p.Trim().ToLowerInvariant() -notin 'claude', 'codex', 'agy') {
                throw "Unknown client: $p (valid: claude, codex, agy)"
            }
        }
    }
}
if ($DryRun) {
    if (-not $hasPython -and (Get-Command python -ErrorAction SilentlyContinue)) { throw "Preview needs Python 3.8+" }
    Write-Host "DRY RUN: nothing will be changed"
    Write-Host "[dry-run] would back up existing settings before changes"
} else {
    if ($Doctor -or $Backup -or $hasRestore -or $hasRemove -or $Uninstall) {
        if (-not $hasPython) { throw "Maintenance needs Python 3.8+" }
        [array]$options = if ($Uninstall) { "--uninstall" } elseif ($Doctor) { "--doctor" } elseif ($Backup) { "--backup" } elseif ($hasRemove) { "--remove", $Remove } else { "--restore", $Restore }
        if ($Apply) { $options += "--apply" }
        & python $helper --claude $ClaudeDir @options
        exit $LASTEXITCODE
    }
    if ($hasPython) {
        [array]$prepareOpts = @("--prepare")
        if ($hasInstallClients) { $prepareOpts += "--clients=$clientList" }
        & python $helper --claude $ClaudeDir @prepareOpts
        if ($LASTEXITCODE -ne 0) { throw "Settings backup failed" }
    } else {
        foreach ($file in "$ClaudeDir\CLAUDE.md", "$ClaudeDir\settings.json", "$HOME\.codex\AGENTS.md",
                          "$HOME\.codex\config.toml", "$HOME\.gemini\AGENTS.md", $agySkills) {
            if (Test-Path -LiteralPath $file) { throw "Existing settings require Python 3.8+ for backup" }
        }
    }
}

function Invoke-InstallList([string]$ListPath) {
    $failed = @()
    $items = @()
    foreach ($line in Get-Content -LiteralPath $ListPath -Encoding UTF8 -ErrorAction Stop) {
        $line = $line.Trim()
        if ($line -eq "" -or $line.StartsWith("#") -or $line -match '^mac:') { continue }
        if ($line.StartsWith("win:")) { $line = $line.Substring(4).Trim() }
        if ($line.StartsWith("remove:")) { continue }
        $isUpdate = $line.StartsWith("update:")
        if ($isUpdate) { $line = $line.Substring(7).Trim() }
        if ($isUpdate -ne $Update.IsPresent) { continue }
        $name, $command = $line -split "\|", 2
        $name = $name.Trim(); $command = "$command".Trim()
        if ($command -eq "") { Write-Warning "$name has no install command"; continue }
        if ($hasOnly -and ($onlyItems -notcontains $name)) { continue }
        $items += [pscustomobject]@{ Name = $name; Command = $command }
    }
    $total = $items.Count
    if ($total -eq 0) { return }
    $script:matchedOnly += $total
    for ($i = 0; $i -lt $total; $i++) {
        $name = $items[$i].Name
        $command = $items[$i].Command
        $step = "[$($i + 1)/$total]"
        if ($name -eq "skillshare-sync") { Install-RequestedClients }
        if ($DryRun) { Write-Host "[dry-run] $name : $command"; continue }
        $started = Get-Date -Format "HH:mm:ss"
        $sw = [System.Diagnostics.Stopwatch]::StartNew()
        Write-Host "== $step $name ($started)"
        $global:LASTEXITCODE = 0
        try {
            # Run in a child scope so external installers (e.g. irm ... | iex) cannot clobber $repo or $helper.
            & { Invoke-Expression $command -ErrorAction Stop }
            # -1978335189 = winget "no newer version"; -1978335135 = winget "already installed" (--no-upgrade)
            if ($LASTEXITCODE -notin 0, -1978335189, -1978335135) { throw "exit code $LASTEXITCODE" }
            # pick up tools that installers just added to PATH (e.g. claude, uv)
            Update-SetupPath
            $sw.Stop()
            Write-Host "OK $step $name ($([int]$sw.Elapsed.TotalSeconds)s)"
        } catch {
            $sw.Stop()
            Write-Warning "FAIL $step $name (failed after $([int]$sw.Elapsed.TotalSeconds)s): $_"
            $failed += $name
        }
    }

    if ($failed.Count) { Write-Warning "Failed: $($failed -join ', ')"; exit 1 }
}
if (-not $SkipInstalls) {
    Invoke-InstallList (Join-Path $repo "install\shared\setup.txt")
}
if (-not $hasOnly) {
    if ($DryRun) {
        if ($hasInstallClients) {
            Install-RequestedClients
            & python $helper --claude $ClaudeDir --configure --preview "--clients=$clientList"
            if ($LASTEXITCODE -ne 0) { throw "Preview failed" }
        } elseif ($hasPython) {
            & python $helper --claude $ClaudeDir --configure --preview
            if ($LASTEXITCODE -ne 0) { throw "Preview failed" }
        }
    } else {
        if (-not (Test-SetupPython)) { throw "Setup needs Python 3.8+" }
        Install-RequestedClients
        & python $helper --claude $ClaudeDir --configure
        if ($LASTEXITCODE -ne 0) { throw "Configuration failed" }
    }
}
if (-not $SkipInstalls) {
    foreach ($vendor in "claude", "codex", "agy") {
        $list = Join-Path $repo "install\$vendor\setup.txt"
        $present = [bool](Get-Command $vendor -ErrorAction SilentlyContinue)
        if (($present -or ($DryRun -and ($plannedClients -contains $vendor))) -and (Test-Path -LiteralPath $list)) {
            Invoke-InstallList $list
        }
    }
}
if ($hasOnly -and $script:matchedOnly -eq 0) {
    throw "No matching setup item for -Only: $($onlyItems -join ', ')"
}
Write-Host "Done."
