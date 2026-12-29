# Links every skill of this repository into the personal skills folder of Claude Code. Usage: install.ps1 [-Skills <folder>]
param([string]$Skills = "$HOME\.claude\skills")
New-Item -ItemType Directory -Force $Skills | Out-Null
foreach ($skill in Get-ChildItem "$PSScriptRoot\skills" -Directory) {
    $link = Join-Path $Skills $skill.Name
    if (Test-Path $link) { Write-Host "exists, left alone: $link"; continue }
    New-Item -ItemType Junction -Path $link -Target $skill.FullName | Out-Null
    Write-Host "linked $link"
}
