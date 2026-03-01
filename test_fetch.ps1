$Url = "https://sidata-ptn-snpmb.bppp.kemdikbud.go.id/ptn_sb.php?ptn=383"
Write-Host "Fetching $Url..."
try {
    $R = Invoke-WebRequest -Uri $Url -UseBasicParsing -UserAgent "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    if ($R.Content -match "MANAJEMEN") { 
        Write-Host "Success: Found 'MANAJEMEN'" 
    }
    else { 
        Write-Host "Failed: Content does not contain key term."
        Write-Host "First 500 chars:"
        Write-Host $R.Content.Substring(0, 500)
        
        Write-Host "Checking for list indicators..."
        if ($R.Content -match "DAFTAR PTN") { Write-Host "Response seems to be the PTN List." }
    }
}
catch { 
    Write-Error $_ 
}
