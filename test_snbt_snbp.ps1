$UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
$Url_SNBT = "https://sidata-ptn-snpmb.bppp.kemdikbud.go.id/ptn_sb.php?ptn=383"
$Url_SNBP = "https://sidata-ptn-snpmb.bppp.kemdikbud.go.id/ptn_sn.php?ptn=383"

try {
    Write-Host "Fetching SNBT (383)..."
    $R1 = Invoke-WebRequest -Uri $Url_SNBT -UseBasicParsing -UserAgent $UA
    if ($R1.Content -match "MANAJEMEN") { "SNBT: Success (Found MANAJEMEN)" } 
    elseif ($R1.Content -match "DAFTAR PTN") { "SNBT: Failed (Returned List)" }
    else { "SNBT: Unknown Content (Length: $($R1.Content.Length))" }

    Write-Host "Fetching SNBP (383)..."
    $R2 = Invoke-WebRequest -Uri $Url_SNBP -UseBasicParsing -UserAgent $UA
    if ($R2.Content -match "MANAJEMEN") { "SNBP: Success (Found MANAJEMEN)" } 
    elseif ($R2.Content -match "DAFTAR PTN") { "SNBP: Failed (Returned List)" }
    else { "SNBP: Unknown Content (Length: $($R2.Content.Length))" }

}
catch { Write-Error $_ }
