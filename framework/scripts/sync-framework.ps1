<#
.SYNOPSIS
    Install or update shared framework files. Never mirror a customer directory.
.EXAMPLE
    .\framework\scripts\sync-framework.ps1 -Targets C:\ws\machine -DryRun
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string[]]$Targets,
    [switch]$DryRun,
    [bool]$IncludeAgentsMd = $true
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$sourceRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\..')).Path
$shared = @('CLAUDE.md')
if ($IncludeAgentsMd) { $shared += 'AGENTS.md' }
# Only these skills belong to the framework. The toolchain adapter is seeded once.
$sharedDirs = @('framework', '.agents\skills\create-fb', '.agents\skills\fb-dev-pipeline', '.agents\skills\ashelp')
$seed = @{
    'customer\config\profile.md' = 'framework\templates\profile.md'
    'customer\config\warning-baseline.md' = 'framework\templates\warning-baseline.md'
    'customer\project.md' = 'framework\templates\project.md'
    'customer\README.md' = 'framework\templates\customer-guide.md.in'
    'README.md' = 'framework\templates\start.md.in'
    'todo.md' = 'framework\templates\todo.md.in'
    'delivery\README.md' = 'framework\templates\delivery-guide.md.in'
    '.gitignore' = 'framework\templates\gitignore.in'
}
$legacy = @{
    'customer\config\profile.md' = 'docs\spec\project-profile.md'
    'customer\config\warning-baseline.md' = 'docs\spec\warning-baseline.md'
}
function Get-FrameworkFiles([string]$relative) {
    $directory = Join-Path $sourceRoot $relative
    foreach ($item in Get-ChildItem -LiteralPath $directory -Force) {
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Source link: $item" }
        if ($item.Name -in @('__pycache__','.git','.venv') -or $item.Extension -in @('.pyc','.pyo')) { continue }
        $path = Join-Path $relative $item.Name
        if ($item.PSIsContainer) { Get-FrameworkFiles $path } else { $path }
    }
}
function Assert-FrameworkPath([string]$root, [string]$relative) {
    $current = $root
    foreach ($part in $relative.Split('\')) {
        $current = Join-Path $current $part
        if (Test-Path -LiteralPath $current) {
            $item = Get-Item -LiteralPath $current -Force
            if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Refusing linked path: $current" }
        }
    }
}
function Get-FrameworkHash([string]$path) {
    $sha = [Security.Cryptography.SHA256]::Create()
    $stream = [IO.File]::OpenRead($path)
    try { [BitConverter]::ToString($sha.ComputeHash($stream)) }
    finally { $stream.Dispose(); $sha.Dispose() }
}
foreach ($dir in $sharedDirs) { $shared += @(Get-FrameworkFiles $dir) }
$adapter = '.agents\skills\br-plc-toolchain'
$directories = @('tests','delivery\reports','delivery\tasks','delivery\evidence',
    'customer\standards','customer\interfaces','customer\requirements','customer\references')
foreach ($target in $Targets) {
    $root = (Get-Item -LiteralPath $target).FullName.TrimEnd('\')
    if (!(Test-Path -LiteralPath $root -PathType Container) -or $root.Length -le 3 -or
        $root -eq $sourceRoot -or $root.StartsWith($sourceRoot + '\',[StringComparison]::OrdinalIgnoreCase) -or
        $sourceRoot.StartsWith($root + '\',[StringComparison]::OrdinalIgnoreCase)) { throw "Invalid target: $target" }
    if ((Get-Item -LiteralPath $root).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Linked target: $root" }
    Write-Output "Target: $root DryRun=$DryRun"
    $files = @{}
    foreach ($file in $shared) { $files[$file] = Join-Path $sourceRoot $file }
    Assert-FrameworkPath $root $adapter
    if (!(Test-Path -LiteralPath (Join-Path $root "$adapter\SKILL.md"))) {
        foreach ($file in Get-FrameworkFiles $adapter) {
            if (!(Test-Path -LiteralPath (Join-Path $root $file))) { $files[$file] = Join-Path $sourceRoot $file }
        }
    }
    foreach ($file in $seed.Keys) {
        Assert-FrameworkPath $root $file
        if (Test-Path -LiteralPath (Join-Path $root $file)) { continue }
        $files[$file] = Join-Path $sourceRoot $seed[$file]
        if ($legacy.ContainsKey($file)) {
            Assert-FrameworkPath $root $legacy[$file]
            $old = Join-Path $root $legacy[$file]
            if (Test-Path -LiteralPath $old -PathType Leaf) { $files[$file] = $old }
        }
    }
    $gitkeeps = @()
    foreach ($dir in $directories) {
        $dst = Join-Path $root $dir
        if (!(Test-Path -LiteralPath $dst) -or @(Get-ChildItem -LiteralPath $dst -Force).Count -eq 0) {
            $gitkeeps += (Join-Path $dir '.gitkeep')
        }
    }
    foreach ($path in ($directories + @($files.Keys) + $gitkeeps)) { Assert-FrameworkPath $root $path }
    foreach ($dir in $directories) {
        $dst = Join-Path $root $dir
        if (!(Test-Path -LiteralPath $dst)) {
            Write-Output "[MKDIR] $dir"
            if (!$DryRun) { [IO.Directory]::CreateDirectory($dst) | Out-Null }
        }
    }
    $changes = 0
    foreach ($keep in ($gitkeeps | Sort-Object)) {
        Write-Output "[ADD] $keep"
        $changes++
        if (!$DryRun) {
            $dst = Join-Path $root $keep
            [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($dst)) | Out-Null
            [IO.File]::WriteAllText($dst, '')
        }
    }
    foreach ($file in ($files.Keys | Sort-Object)) {
        $src = $files[$file]
        $dst = Join-Path $root $file
        if (Test-Path -LiteralPath $dst) {
            if ((Get-FrameworkHash $src) -eq (Get-FrameworkHash $dst)) { continue }
            Write-Output "[UPDATE] $file"
        } else { Write-Output "[ADD] $file" }
        $changes++
        if (!$DryRun) {
            [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($dst)) | Out-Null
            [IO.File]::Copy($src,$dst,($file -in $shared))
        }
    }
    Write-Output "Changed files: $changes"
}
