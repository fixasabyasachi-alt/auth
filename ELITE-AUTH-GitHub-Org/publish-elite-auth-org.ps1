param(
    [string]$OrgName = "EliteAuth",
    [string]$Token = ""
)

$ErrorActionPreference = "Stop"

if (-not $Token) {
    $sec = Read-Host -Prompt "Paste your GitHub Personal Access Token (classic repo + admin:org scope)" -AsSecureString
    $ptr = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
    try { $Token = [System.Runtime.InteropServices.Marshal]::PtrToStringAuto($ptr) } finally { [System.Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
}
if (-not $Token) { throw "GitHub token is required." }

$headers = @{
    Authorization = "Bearer $Token"
    Accept        = "application/vnd.github+json"
    "User-Agent"  = "ELITE-AUTH-Publisher"
}

Write-Host "1. Updating Organization metadata for https://github.com/$OrgName ..." -ForegroundColor Cyan
$orgPatch = @{
    name        = "ELITE-AUTH"
    description = "ELITE-AUTH delivers Full-Body Ed25519 software licensing, HWID locking, and ELITE SHIELD v6.0 zero-dependency SDKs."
    blog        = "https://www.eliteauth.online"
    email       = "support@eliteauth.online"
} | ConvertTo-Json
try {
    Invoke-RestMethod -Uri "https://api.github.com/orgs/$OrgName" -Method Patch -Headers $headers -Body $orgPatch -ContentType "application/json" | Out-Null
    Write-Host "   Org metadata updated." -ForegroundColor Green
} catch {
    Write-Warning "Could not patch org metadata (ensure org '$OrgName' exists on GitHub first: https://github.com/organizations/plan)."
}

$reposRoot = Join-Path $PSScriptRoot "repos"
$repoMeta = @{
    ".github"                        = "Official GitHub Organization Profile for ELITE-AUTH (https://www.eliteauth.online)"
    "ELITE-SDKs"                     = "All ELITE SHIELD v6.0 single-file SDKs (C++, Python, C#, Java, Lua, PowerShell)"
    "ELITE-AUTH-CPP-Example"         = "Official C++ single-header WinHTTP + Ed25519 SDK and example for ELITE AUTH"
    "ELITE-AUTH-Python-Example"      = "Official Python ELITE SHIELD v6.0 SDK and example for ELITE AUTH"
    "ELITE-AUTH-CSharp-Example"      = "Official C# .NET ELITE SHIELD v6.0 SDK and example for ELITE AUTH"
    "ELITE-AUTH-Java-Example"        = "Official Java 11+ ELITE SHIELD v6.0 SDK and example for ELITE AUTH"
    "ELITE-AUTH-Lua-Example"         = "Official Lua ELITE SHIELD v6.0 SDK and example for ELITE AUTH"
    "ELITE-AUTH-PowerShell-Example"  = "Official PowerShell ELITE SHIELD v6.0 module and example for ELITE AUTH"
}

foreach ($repoName in $repoMeta.Keys) {
    $localPath = Join-Path $reposRoot $repoName
    if (-not (Test-Path $localPath)) { continue }

    Write-Host "2. Creating/syncing $OrgName/$repoName ..." -ForegroundColor Cyan
    $createBody = @{
        name        = $repoName
        description = $repoMeta[$repoName]
        homepage    = "https://www.eliteauth.online"
        private     = $false
        auto_init   = $false
    } | ConvertTo-Json
    try {
        Invoke-RestMethod -Uri "https://api.github.com/orgs/$OrgName/repos" -Method Post -Headers $headers -Body $createBody -ContentType "application/json" | Out-Null
    } catch {
        # Repo may already exist
    }

    $tmpStage = Join-Path $env:TEMP ("elite_org_pub_" + [guid]::NewGuid().ToString("N"))
    New-Item -ItemType Directory -Force -Path $tmpStage | Out-Null
    Copy-Item (Join-Path $localPath "*") $tmpStage -Recurse -Force -Exclude ".git"

    $prevErr = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    Push-Location $tmpStage
    try {
        git init -b main 2>$null | Out-Null
        if ($LASTEXITCODE -ne 0) {
            git init | Out-Null
            git checkout -B main 2>$null | Out-Null
        }
        git add -A 2>$null | Out-Null
        git -c user.name="ELITE-AUTH" -c user.email="support@eliteauth.online" commit -m "feat: publish ELITE SHIELD v6.0" 2>$null | Out-Null
        $remoteUrl = "https://x-access-token:$Token@github.com/$OrgName/$repoName.git"
        git remote add origin $remoteUrl 2>$null
        if ($LASTEXITCODE -ne 0) { git remote set-url origin $remoteUrl 2>$null }
        $pushOut = git -c credential.helper= push -u origin main --force 2>&1
        if ($LASTEXITCODE -ne 0) {
            throw ("git push failed for ${repoName}: " + ($pushOut -join "`n"))
        }
        Write-Host "   Published -> https://github.com/$OrgName/$repoName" -ForegroundColor Green
    } finally {
        Pop-Location
        $ErrorActionPreference = $prevErr
        Remove-Item -Recurse -Force $tmpStage -ErrorAction SilentlyContinue
    }
}

Write-Host "`nDONE! Visit https://github.com/$OrgName and upload elite-auth-logo-avatar.png under Org Settings -> Profile picture!" -ForegroundColor Yellow
