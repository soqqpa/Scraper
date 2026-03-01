$ErrorActionPreference = "Stop"
$UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
$Url_Main = "https://sidata-ptn-snpmb.bppp.kemdikbud.go.id/ptn_sb.php"
$Url_Detail = "https://sidata-ptn-snpmb.bppp.kemdikbud.go.id/ptn_sb.php?ptn=921"

Write-Host "Initializing Session..."
try {
    Invoke-WebRequest -Uri $Url_Main -SessionVariable pv -UserAgent $UA -UseBasicParsing | Out-Null
    
    Write-Host "Fetching Detail..."
    $R = Invoke-WebRequest -Uri $Url_Detail -WebSession $pv -UserAgent $UA -UseBasicParsing
    
    if ($R.Content -match "AGRIBISNIS") { 
        Write-Host "Success: Found 'AGRIBISNIS'" 
    }
    else { 
        Write-Host "Failed: Content does not contain key term."
        Write-Host "Title: $(($R.Content -split '<title>')[1] -split '</title>')[0]"
    }
}
catch {
    Write-Error $_
}
