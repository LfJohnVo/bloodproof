<#
.SYNOPSIS
    Zero-dependency PowerShell installer for https://github.com/LfJohnVo/type-o
.EXAMPLE
    .\scripts\install.ps1 -Local -Client all -Target "$env:TEMP\type-o-smoke"
#>
[CmdletBinding()]
param(
    [ValidateSet("antigravity", "claude", "opencode", "cursor", "codex", "all")]
    [string]$Client = "all",
    [string]$Skill = "all",
    [string]$Version = "main",
    [string]$Target = (Get-Location).Path,
    [switch]$Local
)

$ErrorActionPreference = "Stop"
$RepoUrl = "https://github.com/LfJohnVo/type-o"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$TempDir = $null

function Get-ClientDest {
    param([string]$ClientName, [string]$BaseTarget)
    switch ($ClientName) {
        "antigravity" { return Join-Path $BaseTarget ".gemini\antigravity\skills" }
        "claude"      { return Join-Path $BaseTarget ".claude\skills" }
        "opencode"    { return Join-Path $BaseTarget ".opencode\skills" }
        "cursor"      { return Join-Path $BaseTarget ".cursor\skills" }
        "codex"       { return Join-Path $BaseTarget ".agents\skills" }
        default       { throw "Unsupported client: $ClientName" }
    }
}

try {
    if ($Local) {
        $SourceSkills = Join-Path (Split-Path -Parent $ScriptDir) "skills"
    }
    else {
        $TempDir = Join-Path ([System.IO.Path]::GetTempPath()) ("type-o-" + [Guid]::NewGuid().ToString("N"))
        New-Item -ItemType Directory -Path $TempDir | Out-Null
        $ZipPath = Join-Path $TempDir "type-o.zip"
        if ($Version -eq "main") {
            $DownloadUrl = "$RepoUrl/archive/refs/heads/main.zip"
        }
        else {
            $DownloadUrl = "$RepoUrl/archive/refs/tags/$Version.zip"
        }
        Write-Host "Downloading $DownloadUrl ..."
        Invoke-WebRequest -Uri $DownloadUrl -OutFile $ZipPath -UseBasicParsing
        Expand-Archive -Path $ZipPath -DestinationPath $TempDir -Force
        $SkillsMatch = Get-ChildItem -Path $TempDir -Recurse -Directory -Filter "skills" | Select-Object -First 1
        if (-not $SkillsMatch) {
            throw "Could not locate skills/ directory inside archive."
        }
        $SourceSkills = $SkillsMatch.FullName
    }

    if (-not (Test-Path -LiteralPath $SourceSkills)) {
        throw "Source skills directory not found: $SourceSkills"
    }

    if ($Client -eq "all") {
        $Clients = @("antigravity", "claude", "opencode", "cursor", "codex")
    }
    else {
        $Clients = @($Client)
    }

    if ($Skill -eq "all") {
        $SkillDirs = Get-ChildItem -LiteralPath $SourceSkills -Directory
    }
    else {
        $SinglePath = Join-Path $SourceSkills $Skill
        if (-not (Test-Path -LiteralPath $SinglePath)) {
            throw "Skill not found: $Skill"
        }
        $SkillDirs = @(Get-Item -LiteralPath $SinglePath)
    }

    foreach ($c in $Clients) {
        $DestRoot = Get-ClientDest -ClientName $c -BaseTarget $Target
        New-Item -ItemType Directory -Path $DestRoot -Force | Out-Null
        foreach ($sd in $SkillDirs) {
            $DestSkill = Join-Path $DestRoot $sd.Name
            $Nonce = [Guid]::NewGuid().ToString("N")
            $StageSkill = Join-Path $DestRoot (".$($sd.Name).tmp.$Nonce")
            $BackupSkill = Join-Path $DestRoot (".$($sd.Name).bak.$Nonce")
            try {
                Copy-Item -LiteralPath $sd.FullName -Destination $StageSkill -Recurse -Force
                $HadPrevious = Test-Path -LiteralPath $DestSkill
                if ($HadPrevious) {
                    Rename-Item -LiteralPath $DestSkill -NewName (Split-Path -Leaf $BackupSkill)
                }
                try {
                    Rename-Item -LiteralPath $StageSkill -NewName $sd.Name
                }
                catch {
                    if ($HadPrevious -and (Test-Path -LiteralPath $BackupSkill)) {
                        Rename-Item -LiteralPath $BackupSkill -NewName $sd.Name
                    }
                    throw
                }
                if (Test-Path -LiteralPath $BackupSkill) {
                    Remove-Item -LiteralPath $BackupSkill -Recurse -Force
                }
            }
            finally {
                if (Test-Path -LiteralPath $StageSkill) {
                    Remove-Item -LiteralPath $StageSkill -Recurse -Force
                }
            }
            Write-Host "Installed $($sd.Name) -> $DestSkill"
        }
    }
}
finally {
    if ($TempDir -and (Test-Path -LiteralPath $TempDir)) {
        Remove-Item -LiteralPath $TempDir -Recurse -Force
    }
}
