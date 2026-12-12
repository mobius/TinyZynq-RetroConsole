[CmdletBinding()]
param(
    [string[]]$Targets = @(),
    [string]$Cache,
    [string]$N64Upstream,
    [string]$Distribution = "Ubuntu",
    [switch]$Offline,
    [switch]$KeepWork
)
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
function ConvertTo-RetroLinuxPath([string]$Path) {
    $resolved = (Resolve-Path -LiteralPath $Path).Path.Replace('\','/')
    $value = & wsl.exe -d $Distribution --exec wslpath -a $resolved
    if ($LASTEXITCODE -ne 0 -or !$value) { throw "Invalid WSL path: $Path" }
    return $value
}
$options = @()
if ($Cache) { $options += @("--cache",(ConvertTo-RetroLinuxPath $Cache)) }
if ($N64Upstream) { $options += @("--n64-upstream",(ConvertTo-RetroLinuxPath $N64Upstream)) }
if ($Offline) { $options += "--offline" }
if ($KeepWork) { $options += "--keep-work" }
& wsl.exe -d $Distribution --cd $root --exec python3 tools/retrobuild.py @options @Targets
if ($LASTEXITCODE -ne 0) { throw "Build failed. See out/<timestamp> for logs." }
