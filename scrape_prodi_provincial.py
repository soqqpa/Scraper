import asyncio
import csv
import random
import sys
from playwright.async_api import async_playwright

INPUT_CSV = "snbt_data_full.csv"
OUTPUT_CSV = "snbt_prodi_provincial_data.csv"
BASE_URL = "https://sidatagrun-public-1076756628210.asia-southeast2.run.app/ptn_sb.php?ptn={}&prodi={}&jenis=2"

def log(msg):
    print(msg, flush=True)

async def scrape_provincial_data():
    log(f"Reading {INPUT_CSV}...")
    prodi_list = []
    
    with open(INPUT_CSV, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            prodi_list.append({
                'ptn_id': row['PTN_ID'],
                'ptn_name': row['PTN_Name'],
                'kode_prodi': row['Kode_Prodi'],
                'nama_prodi': row['Nama_Prodi']
            })
    
    log(f"Loaded {len(prodi_list)} study programs")
    log("Launching browser...")
    
    # Prepare output file
    output_file = open(OUTPUT_CSV, 'w', newline='', encoding='utf-8')
    fieldnames = ['PTN_ID', 'PTN_Name', 'Kode_Prodi', 'Nama_Prodi', 'Provinsi', 'Jumlah_Peminat']
    writer = csv.DictWriter(output_file, fieldnames=fieldnames)
    writer.writeheader()
    output_file.flush()
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context()
        page = await context.new_page()
        
        for idx, prodi in enumerate(prodi_list):
            log(f"[{idx+1}/{len(prodi_list)}] {prodi['nama_prodi']} ({prodi['kode_prodi']})...")
            
            # Extract prodi ID from kode_prodi (last 6 digits)
            prodi_id = prodi['kode_prodi'][-6:]
            url = BASE_URL.format(prodi['ptn_id'], prodi_id)
            
            try:
                await page.goto(url, timeout=60000)
                await page.wait_for_selector("table", timeout=10000)
                
                # Extract provincial data
                # Look for table with years 2021-2025 in headers (this is the provincial breakdown)
                provincial_rows = await page.evaluate('''() => {
                    const tables = Array.from(document.querySelectorAll('table'));
                    
                    // Common province keywords to filter valid rows
                    const provinceKeywords = ['Aceh', 'Bali', 'Banten', 'Bengkulu', 'Gorontalo', 'Jakarta', 
                                             'Jambi', 'Jawa', 'Kalimantan', 'Lampung', 'Maluku', 'Nusa', 
                                             'Papua', 'Riau', 'Sulawesi', 'Sumatera', 'Yogyakarta', 'Luar Negeri'];
                    
                    // Find table with year headers (2021, 2022, 2023, 2024, 2025)
                    for (const table of tables) {
                        const headers = Array.from(table.querySelectorAll('th')).map(h => h.innerText.trim());
                        const headerText = headers.join('|');
                        
                        // Check if this table has the year pattern
                        if (headerText.includes('2021') && headerText.includes('2025')) {
                            const rows = Array.from(table.querySelectorAll('tr'));
                            const data = [];
                            
                            // Skip header row, process data rows
                            for (let i = 1; i < rows.length; i++) {
                                const cells = Array.from(rows[i].querySelectorAll('td, th')).map(c => c.innerText.trim());
                                
                                // First cell should be province name
                                if (cells.length >= 2 && cells[0]) {
                                    const firstCell = cells[0];
                                    
                                    // Only include if it matches province keywords
                                    const isProvince = provinceKeywords.some(keyword => firstCell.includes(keyword));
                                    
                                    if (isProvince) {
                                        const provinsi = firstCell;
                                        const peminat_2025 = cells[cells.length - 1] || '0';  // Last column
                                        
                                        data.push({
                                            provinsi: provinsi,
                                            jumlah: peminat_2025
                                        });
                                    }
                                }
                            }
                            
                            return data;
                        }
                    }
                    return [];
                }''')
                
                if provincial_rows:
                    log(f"  Found {len(provincial_rows)} provinces")
                    for row in provincial_rows:
                        writer.writerow({
                            'PTN_ID': prodi['ptn_id'],
                            'PTN_Name': prodi['ptn_name'],
                            'Kode_Prodi': prodi['kode_prodi'],
                            'Nama_Prodi': prodi['nama_prodi'],
                            'Provinsi': row['provinsi'],
                            'Jumlah_Peminat': row['jumlah']
                        })
                    output_file.flush()
                else:
                    log(f"  No provincial data found")
                
                # Politeness delay
                await asyncio.sleep(random.uniform(0.3, 0.8))
                
            except Exception as e:
                log(f"  Error: {e}")
                continue
        
        await browser.close()
    
    output_file.close()
    log(f"\nDone! Data saved to {OUTPUT_CSV}")

if __name__ == "__main__":
    asyncio.run(scrape_provincial_data())
