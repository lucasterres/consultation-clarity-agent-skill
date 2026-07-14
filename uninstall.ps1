param(
    [ValidateSet("claude", "codex", "all")][string]$Target = "all",
    [ValidateSet("user", "project")][string]$Scope = "user",
    [string]$ProjectPath = "."
)

$ErrorActionPreference = "Stop"
$SkillName = "consultation-clarity"
if ($Scope -eq "project") {
    $Root = (Resolve-Path $ProjectPath).Path
    $ClaudeDestination = Join-Path $Root ".claude\skills\$SkillName"
    $CodexDestination = Join-Path $Root ".agents\skills\$SkillName"
} else {
    $ClaudeDestination = Join-Path $HOME ".claude\skills\$SkillName"
    $CodexDestination = Join-Path $HOME ".agents\skills\$SkillName"
}

function Remove-Skill([string]$Destination) {
    if (Test-Path $Destination) { Remove-Item -LiteralPath $Destination -Recurse -Force; Write-Host "Removed $Destination" }
    else { Write-Host "Not installed at $Destination" }
}

if ($Target -in @("claude", "all")) { Remove-Skill $ClaudeDestination }
if ($Target -in @("codex", "all")) { Remove-Skill $CodexDestination }
