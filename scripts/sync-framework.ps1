<#
.SYNOPSIS
    Sync shared AI prompts, skills, coding specs, and templates from this base repo
    to one or more downstream B&R AS6 projects without overwriting project-private files.

.EXAMPLE
    # Preview changes on two projects without modifying files
    .\scripts\sync-framework.ps1 -Targets "C:\ws\p007_beizisuo_tension","C:\ws\p008_demo" -DryRun

.EXAMPLE
    # Apply sync to a downstream project
    .\scripts\sync-framework.ps1 -Targets "C:\ws\p007_beizisuo_tension"
#>

[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string[]]$Targets,

    [switch]$DryRun,

    [bool]$IncludeAgentsMd = $true
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$SourceRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path

# Directories mirrored from base (adds, updates, and removes obsolete files inside these dirs)
$MirrorDirs = @(
    ".agents\skills",
    "docs\templates",
    "tests\templates"
)

# Individual shared files synced (added or updated)
$SharedFiles = @(
    "CLAUDE.md",
    "docs\spec\coding-spec.md",
    "docs\spec\plc-command-status-design-guide.md"
)
if ($IncludeAgentsMd) {
    $SharedFiles = @("AGENTS.md") + $SharedFiles
}

# Files created only once if missing in target; never overwritten once present
$InitOnceFiles = @(
    "docs\spec\project-profile.md"
)

function Get-FileSha256 {
    param([string]$FilePath)
    $sha = [System.Security.Cryptography.SHA256]::Create()
    $stream = [System.IO.File]::OpenRead($FilePath)
    try {
        $hashBytes = $sha.ComputeHash($stream)
        return ([System.BitConverter]::ToString($hashBytes) -replace "-", "")
    }
    finally {
        $stream.Dispose()
        $sha.Dispose()
    }
}

function Get-RelativeFileMap {
    param([string]$BaseDir)
    $map = @{}
    if (-not (Test-Path $BaseDir)) {
        return $map
    }
    $rootNorm = (Resolve-Path $BaseDir).Path.TrimEnd("\")
    Get-ChildItem -Path $rootNorm -Recurse -File | ForEach-Object {
        $rel = $_.FullName.Substring($rootNorm.Length + 1)
        if ($rel -match '(^|\\)__pycache__(\\|$)' -or $_.Extension -in @('.pyc', '.pyo')) {
            return
        }
        $map[$rel] = $_.FullName
    }
    return $map
}

function Remove-EmptyDirectories {
    param([string]$RootDir)
    if (-not (Test-Path $RootDir)) {
        return
    }
    Get-ChildItem -Path $RootDir -Recurse -Directory |
        Sort-Object { $_.FullName.Length } -Descending |
        ForEach-Object {
            if (@(Get-ChildItem -Path $_.FullName -Force).Count -eq 0) {
                Remove-Item -Path $_.FullName -Force
            }
        }
}

function Sync-SingleFile {
    param(
        [string]$SrcFile,
        [string]$DstFile,
        [string]$RelLabel,
        [bool]$InitOnce,
        [hashtable]$Stats
    )
    if (-not (Test-Path $SrcFile)) {
        throw "Source file missing in base repo: $SrcFile"
    }

    if (Test-Path $DstFile) {
        if ($InitOnce) {
            $Stats.KeptPrivate++
            Write-Output "  [KEEP_PRIVATE] $RelLabel"
            return
        }
        $srcHash = Get-FileSha256 $SrcFile
        $dstHash = Get-FileSha256 $DstFile
        if ($srcHash -eq $dstHash) {
            $Stats.Unchanged++
            return
        }
        $Stats.Updated++
        Write-Output "  [UPDATE]       $RelLabel"
        if (-not $DryRun) {
            Copy-Item -Path $SrcFile -Destination $DstFile -Force
        }
    }
    else {
        if ($InitOnce) {
            $Stats.InitOnce++
            Write-Output "  [INIT_ONCE]    $RelLabel"
        }
        else {
            $Stats.Added++
            Write-Output "  [ADD]          $RelLabel"
        }
        if (-not $DryRun) {
            $parent = Split-Path -Path $DstFile -Parent
            if (-not (Test-Path $parent)) {
                New-Item -ItemType Directory -Path $parent -Force | Out-Null
            }
            Copy-Item -Path $SrcFile -Destination $DstFile -Force
        }
    }
}

$modeLabel = if ($DryRun) { "DRY-RUN (no files written)" } else { "APPLY" }
Write-Output "=== Framework Sync [$modeLabel] ==="
Write-Output "Source: $SourceRoot"

$failedTargets = 0

foreach ($rawTarget in $Targets) {
    if (-not (Test-Path $rawTarget)) {
        Write-Error "Target directory does not exist: $rawTarget"
        $failedTargets++
        continue
    }

    $targetRoot = (Resolve-Path $rawTarget).Path
    if ($targetRoot.TrimEnd("\").ToLowerInvariant() -eq $SourceRoot.TrimEnd("\").ToLowerInvariant()) {
        Write-Error "Target cannot be the same directory as the source base repo: $targetRoot"
        $failedTargets++
        continue
    }

    Write-Output ""
    Write-Output "--- Target: $targetRoot ---"
    $stats = @{
        Added       = 0
        Updated     = 0
        Deleted     = 0
        InitOnce    = 0
        KeptPrivate = 0
        Unchanged   = 0
    }

    # 1. Sync individual shared files
    foreach ($relFile in $SharedFiles) {
        $src = Join-Path $SourceRoot $relFile
        $dst = Join-Path $targetRoot $relFile
        Sync-SingleFile -SrcFile $src -DstFile $dst -RelLabel $relFile -InitOnce $false -Stats $stats
    }

    # 2. Init-once files (never overwritten if already present)
    foreach ($relFile in $InitOnceFiles) {
        $src = Join-Path $SourceRoot $relFile
        $dst = Join-Path $targetRoot $relFile
        Sync-SingleFile -SrcFile $src -DstFile $dst -RelLabel $relFile -InitOnce $true -Stats $stats
    }

    # 3. Mirror shared directories (add/update + remove obsolete files)
    foreach ($relDir in $MirrorDirs) {
        $srcDir = Join-Path $SourceRoot $relDir
        $dstDir = Join-Path $targetRoot $relDir

        if (-not (Test-Path $srcDir)) {
            throw "Source directory missing in base repo: $srcDir"
        }

        $srcMap = Get-RelativeFileMap $srcDir
        $dstMap = Get-RelativeFileMap $dstDir

        foreach ($relKey in ($srcMap.Keys | Sort-Object)) {
            $srcFile = $srcMap[$relKey]
            $dstFile = Join-Path $dstDir $relKey
            $label = Join-Path $relDir $relKey
            Sync-SingleFile -SrcFile $srcFile -DstFile $dstFile -RelLabel $label -InitOnce $false -Stats $stats
        }

        foreach ($relKey in ($dstMap.Keys | Sort-Object)) {
            if (-not $srcMap.ContainsKey($relKey)) {
                $obsoleteFile = $dstMap[$relKey]
                $label = Join-Path $relDir $relKey
                $stats.Deleted++
                Write-Output "  [DELETE]       $label"
                if (-not $DryRun) {
                    Remove-Item -Path $obsoleteFile -Force
                }
            }
        }

        if (-not $DryRun) {
            Remove-EmptyDirectories $dstDir
        }
    }

    $summary = "Summary: Added=$($stats.Added), Updated=$($stats.Updated), Deleted=$($stats.Deleted), InitOnce=$($stats.InitOnce), KeptPrivate=$($stats.KeptPrivate), Unchanged=$($stats.Unchanged)"
    Write-Output "  $summary"
}

if ($failedTargets -gt 0) {
    exit 1
}
exit 0
