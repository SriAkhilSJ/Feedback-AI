$ErrorActionPreference = "Stop"

function Read-EnvFile($path) {
    $map = @{}
    if (Test-Path $path) {
        foreach ($line in Get-Content $path) {
            $trim = $line.Trim()
            if ($trim -eq "" -or $trim.StartsWith("#")) { continue }
            $idx = $trim.IndexOf("=")
            if ($idx -lt 1) { continue }
            $map[$trim.Substring(0, $idx).Trim()] = $trim.Substring($idx + 1).Trim()
        }
    }
    return $map
}

$envFile = "backend/.env"
$map = Read-EnvFile $envFile

Write-Host "== backend/.env =="
Write-Host ("exists: " + (Test-Path $envFile))

$url = $map["SUPABASE_URL"]
if ([string]::IsNullOrWhiteSpace($url)) {
    Write-Host "SUPABASE_URL: not set"
} else {
    $uri = $null
    if ([System.Uri]::TryCreate($url, [System.UriKind]::Absolute, [ref]$uri)) {
        Write-Host ("SUPABASE_URL host: " + $uri.Host + " port " + $uri.Port)
        $isLocal = $uri.Host -in @("localhost", "127.0.0.1", "::1")
        Write-Host ("looks local: " + $isLocal)
    } else {
        Write-Host "SUPABASE_URL: set but unparseable"
    }
}

Write-Host ("SUPABASE_KEY present: " + (-not [string]::IsNullOrWhiteSpace($map["SUPABASE_KEY"])))
Write-Host ("SUPABASE_SERVICE_ROLE_KEY present: " + (-not [string]::IsNullOrWhiteSpace($map["SUPABASE_SERVICE_ROLE_KEY"])))
Write-Host ("LLM_PROVIDER: " + $map["LLM_PROVIDER"])
Write-Host ("GEMINI_API_KEY present: " + (-not [string]::IsNullOrWhiteSpace($map["GEMINI_API_KEY"])))
Write-Host ("OPENAI_API_KEY present: " + (-not [string]::IsNullOrWhiteSpace($map["OPENAI_API_KEY"])))

Write-Host ""
Write-Host "== local Postgres =="
$listening = Get-NetTCPConnection -State Listen -LocalPort 5432 -ErrorAction SilentlyContinue
if ($listening) {
    Write-Host "something is listening on 5432: yes"
} else {
    Write-Host "something is listening on 5432: no"
}

$svc = Get-Service -Name "*postgres*" -ErrorAction SilentlyContinue
if ($svc) {
    foreach ($s in $svc) { Write-Host ("service: " + $s.Name + " -> " + $s.Status) }
} else {
    Write-Host "no Windows service named *postgres*"
}
