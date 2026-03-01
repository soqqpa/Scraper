$UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
$Base = "https://sidata-ptn-snpmb.bppp.kemdikbud.go.id/ptn_sb.php"
$Regex = 'href="\?ptn=(\d+)"'

foreach ($Region in @("-1", "-2", "-3", "-4")) {
    $Url = "$Base?ptn=$Region"
    try {
        $R = Invoke-WebRequest -Uri $Url -UseBasicParsing -UserAgent $UA
        $Count = ([regex]::Matches($R.Content, $Regex)).Count
        Write-Host "Region $Region : Found $Count PTNs"
    }
    catch {
        Write-Host "Region $Region : Failed"
    }
}

# Default
$R = Invoke-WebRequest -Uri $Base -UseBasicParsing -UserAgent $UA
$Count = ([regex]::Matches($R.Content, $Regex)).Count
Write-Host "Default   : Found $Count PTNs"
