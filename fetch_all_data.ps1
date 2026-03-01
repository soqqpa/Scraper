function Get-AllAchievements($jenjang) {
    $allData = @()
    $baseUrl = "https://simt.kemendikdasmen.go.id/api/leaderboard-jenjang-pendidikan"
    $perPage = 100
    $currentPage = 1
    
    Write-Host "Starting collection for ${jenjang}..."
    
    while ($true) {
        $url = "${baseUrl}?page=${currentPage}&per_page=${perPage}&jenjang_pendidikan=${jenjang}"
        try {
            # Added a small jitter to stay under the radar
            Start-Sleep -Milliseconds (Get-Random -Minimum 200 -Maximum 500)
            
            $resp = Invoke-RestMethod -Uri $url -Method Get
            if ($resp.status -and $resp.result.list) {
                $count = $resp.result.list.Count
                Write-Host "Fetched ${jenjang} Page $currentPage ($count records)..."
                
                foreach ($item in $resp.result.list) {
                    $obj = [PSCustomObject]@{
                        No              = $allData.Count + 1
                        NPSN            = $item.npsn
                        Nama_Sekolah    = $item.name
                        Jumlah_Prestasi = $item.score
                        Jenjang         = $jenjang
                    }
                    $allData += $obj
                }
                
                $totalPage = $resp.result.pagination.total_page
                if ($currentPage -ge $totalPage -or $count -lt $perPage) {
                    break
                }
                $currentPage++
            }
            else {
                Write-Warning "No more data or error in response structure for ${jenjang}."
                break
            }
        }
        catch {
            Write-Warning "Error fetching $url"
            break
        }
    }
    Write-Host "Completed ${jenjang}: total $($allData.Count) records."
    return $allData
}

$jenjangs = @("SMA", "SMP", "SD", "SMK")
$finalData = @()

foreach ($j in $jenjangs) {
    $data = Get-AllAchievements -jenjang $j
    $finalData += $data
}

if ($finalData.Count -gt 0) {
    $outputPath = "all_school_achievements.csv"
    $finalData | Export-Csv -Path $outputPath -NoTypeInformation -Encoding utf8
    Write-Host "SUCCESS: Saved ALL $($finalData.Count) records to $outputPath"
}
else {
    Write-Host "No data collected."
}
