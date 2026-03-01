function Get-Achievements($jenjang, $pages) {
    $allData = @()
    $baseUrl = "https://simt.kemendikdasmen.go.id/api/leaderboard-jenjang-pendidikan"
    
    for ($page = 1; $page -le $pages; $page++) {
        Write-Host "Fetching $jenjang Page $page..."
        $url = "${baseUrl}?page=${page}&per_page=100&jenjang_pendidikan=${jenjang}"
        try {
            $resp = Invoke-RestMethod -Uri $url -Method Get
            if ($resp.status -and $resp.result.list) {
                foreach ($item in $resp.result.list) {
                    $obj = [PSCustomObject]@{
                        No = $allData.Count + 1
                        NPSN = $item.npsn
                        Nama_Sekolah = $item.name
                        Jumlah_Prestasi = $item.score
                        Jenjang = $jenjang
                    }
                    $allData += $obj
                }
                if ($resp.result.list.Count -lt 100) { break }
            } else {
                break
            }
        } catch {
            Write-Warning "Error fetching $url"
            break
        }
    }
    return $allData
}

$jenjangs = @("SMA", "SMP", "SD", "SMK")
$totalPages = 1 

$finalData = @()
foreach ($j in $jenjangs) {
    $data = Get-Achievements -jenjang $j -pages $totalPages
    $finalData += $data
}

if ($finalData.Count -gt 0) {
    $finalData | Export-Csv -Path "all_school_achievements.csv" -NoTypeInformation -Encoding utf8
    Write-Host "Successfully saved $($finalData.Count) records to all_school_achievements.csv"
} else {
    Write-Host "No data collected."
}
