# ELITE AUTH PowerShell Example - ELITE SHIELD v5.1
Import-Module ".\Elite.psm1" -Force

Set-EliteAllowedHosts -Hosts @("www.eliteauth.online")
if (-not (Initialize-Elite)) {
    Write-Error "Init failed"
    exit 1
}

if (Invoke-EliteLogin -Username "demo_user" -Password "demo_pass") {
    Write-Host "Authenticated successfully!"
    $null = Set-EliteUserVar -VarKey "env" -VarValue "prod"
    Write-Host ("Cloud Var: " + (Get-EliteUserVar -VarKey "env"))
    $null = Get-EliteStats
    $null = Send-EliteLog -Message "PowerShell client started"
}
