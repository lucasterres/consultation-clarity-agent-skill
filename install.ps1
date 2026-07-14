param(
    [ValidateSet("claude", "codex", "all")][string]$Target = "all",
    [ValidateSet("user", "project")][string]$Scope = "user",
    [string]$ProjectPath = "."
)

$ErrorActionPreference = "Stop"
$SkillName = "consultation-clarity"
$Source = Join-Path $PSScriptRoot "skills\$SkillName"
if (-not (Test-Path (Join-Path $Source "SKILL.md"))) { throw "Skill source not found at $Source" }

if ($Scope -eq "project") {
    $Root = (Resolve-Path $ProjectPath).Path
    $ClaudeDestination = Join-Path $Root ".claude\skills\$SkillName"
    $CodexDestination = Join-Path $Root ".agents\skills\$SkillName"
} else {
    $ClaudeDestination = Join-Path $HOME ".claude\skills\$SkillName"
    $CodexDestination = Join-Path $HOME ".agents\skills\$SkillName"
}

function Install-Skill([string]$Destination) {
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $Destination) | Out-Null
    if (Test-Path $Destination) { Remove-Item -LiteralPath $Destination -Recurse -Force }
    Copy-Item -LiteralPath $Source -Destination $Destination -Recurse -Force
    Write-Host "Installed $SkillName to $Destination"
}

if ($Target -in @("claude", "all")) { Install-Skill $ClaudeDestination }
if ($Target -in @("codex", "all")) { Install-Skill $CodexDestination }
Write-Host "Installation complete."
