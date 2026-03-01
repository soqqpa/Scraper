$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

# Configuration
$BaseUrl = "https://sidata-ptn-snpmb.bppp.kemdikbud.go.id"
$ListUrl = "$BaseUrl/ptn_sb.php"
$OutputFile = "snbt_ptn_list.csv"

# Initialize CSV
"PTN_ID,PTN_Name,Detail_Link" | Out-File -FilePath $OutputFile -Encoding utf8

Write-Host "Fetching PTN List form $ListUrl..."
try {
    $UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    $ListResponse = Invoke-WebRequest -Uri $ListUrl -Method Get -UseBasicParsing -UserAgent $UA
    $ListContent = $ListResponse.Content
}
catch {
    Write-Error "Failed to fetch PTN list: $_"
    exit 1
}

# Regex to find PTNs: <td><a href="?ptn=921">UNIVERSITAS PAPUA</a>
# The href is relative "?ptn=..."
$PTNRegex = 'href="\?ptn=(\d+)">([A-Z0-9\s"''\.\-&]+)</a>'
$PTNMatches = [regex]::Matches($ListContent, $PTNRegex)

Write-Host "Found $($PTNMatches.Count) matches (includes duplicates for ID/Name)."

# Deduplicate matches based on ID
$UniquePTNs = @{}
foreach ($Match in $PTNMatches) {
    if ($Match.Groups[2].Value -match '^\d+$') { continue } # Skip numeric ID links
    $Id = $Match.Groups[1].Value
    if (-not $UniquePTNs.ContainsKey($Id)) {
        $UniquePTNs[$Id] = $Match.Groups[2].Value
    }
}
Write-Host "Found $($UniquePTNs.Count) unique PTNs."

foreach ($Id in $UniquePTNs.Keys) {
    $PTNName = $UniquePTNs[$Id]
    $DetailUrl = "$BaseUrl/ptn_sb.php?ptn=$Id"
    
    # Save to CSV
    "$Id,`"$PTNName`",`"$DetailUrl`"" | Out-File -FilePath $OutputFile -Append -Encoding utf8
}

Write-Host "Scraping list completed. Results saved to $OutputFile"
