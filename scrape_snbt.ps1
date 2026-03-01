$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

# Configuration
$BaseUrl = "https://sidata-ptn-snpmb.bppp.kemdikbud.go.id"
$ListUrl = "$BaseUrl/ptn_sb.php"
$OutputFile = "snbt_data.csv"
$TestMode = $true # Set to false to scrape ALL data
$MaxPTNsToScrape = 3

# Initialize CSV
"PTN_ID,PTN_Name,Kode_Prodi,Nama_Prodi,Jenjang,Daya_Tampung_2026,Peminat_2025,Link_Detail" | Out-File -FilePath $OutputFile -Encoding utf8

Write-Host "Fetching PTN List form $ListUrl..."
try {
    $ListResponse = Invoke-WebRequest -Uri $ListUrl -Method Get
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

$Counter = 0
foreach ($Id in $UniquePTNs.Keys) {
    if ($TestMode -and $Counter -ge $MaxPTNsToScrape) {
        Write-Host "Test limit reached. Stopping."
        break
    }

    $PTNId = $Id
    $PTNName = $UniquePTNs[$Id]
    
    Write-Host "[$($Counter+1)/$($UniquePTNs.Count)] Processing $PTNName ($PTNId)..."
    
    $DetailUrl = "$BaseUrl/ptn_sb.php?ptn=$PTNId"
    try {
        $DetailResponse = Invoke-WebRequest -Uri $DetailUrl -Method Get
        $DetailContent = $DetailResponse.Content
        
        # Regex for Table Rows is tricky without DOM.
        # Structure typically:
        # <tr>
        #   <td>NO</td>
        #   <td>CODE</td>
        #   <td>NAME</td>
        #   <td>JENJANG</td>
        #   <td>DAYA TAMPUNG</td>
        #   <td>PEMINAT 2024</td> (Usually implies historic)
        #   <td>PORTFOLIO?</td>
        # </tr>
        
        # We will split by <tr> to process row by row
        $Rows = $DetailContent -split "<tr>"
        
        foreach ($Row in $Rows) {
            # Basic cleanup
            $CleanRow = $Row -replace "`n", "" -replace "`r", ""
            
            # Look for rows that have 'prodi=' link which implies a valid study program row
            if ($CleanRow -match 'prodi=(\d+)') {
                $ProdiCode = $Matches[1]
                
                # Extract Name (anchor text typically)
                # <a href="?ptn=111&prodi=1111014">PENDIDIKAN DOKTER HEWAN</a>
                if ($CleanRow -match '>([^<]+)</a>') {
                    $ProdiName = $Matches[1]
                }
                else { $ProdiName = "Unknown" }

                # Jenjang (D3/D4/S1)
                # usually in a <td>...</td>
                if ($CleanRow -match '<td>(S1|D4|D3)</td>') {
                    $Jenjang = $Matches[1]
                }
                else { $Jenjang = "Unknown" }

                # Digits extraction for numeric columns
                # We assume the order: code, name, jenjang, daya_tampung, peminat
                # Let's match all <td>(.*?)</td> cells
                $Cells = [regex]::Matches($CleanRow, '<td>(.*?)</td>')
                
                # Careful mapping indices. Assuming standard layout based on common php table structures
                # Cell 0: No
                # Cell 1: Code
                # Cell 2: Name (with Link)
                # Cell 3: Jenjang
                # Cell 4: Daya Tampung
                # Cell 5: Peminat
                # Cell 6: Portofolio
                
                if ($Cells.Count -ge 6) {
                    $DayaTampung = $Cells[4].Groups[1].Value -replace '[^0-9]', ''
                    $Peminat = $Cells[5].Groups[1].Value -replace '[^0-9]', ''
                    
                    # CSV Escape
                    $CsvLine = "$PTNId,`"$PTNName`",$ProdiCode,`"$ProdiName`",$Jenjang,$DayaTampung,$Peminat,`"$DetailUrl`""
                    $CsvLine | Out-File -FilePath $OutputFile -Append -Encoding utf8
                }
            }
        }
        
        # Sleep to be polite
        Start-Sleep -Milliseconds 500
    }
    catch {
        Write-Warning "Failed to fetch details for $PTNName : $_"
    }

    $Counter++
}

Write-Host "Scraping completed. Results saved to $OutputFile"
