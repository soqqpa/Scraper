import asyncio
import csv
import random
import os
from playwright.async_api import async_playwright

# Configuration
BASE_URL = "https://sidatagrun-public-1076756628210.asia-southeast2.run.app/ptn_sb.php"
OUTPUT_FILE = "snbt_master_dataset.csv"
CATEGORIES = {
    "AKADEMIK": "",
    "VOKASI": "-2",
    "PT KIN": "-3"
}

def log(msg):
    print(msg, flush=True)

def get_finished_ptns():
    """Returns a set of PTN IDs that have already been scraped."""
    if not os.path.exists(OUTPUT_FILE):
        return set()
    
    finished = set()
    try:
        with open(OUTPUT_FILE, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row.get('PTN_ID'):
                    finished.add(row['PTN_ID'])
    except Exception as e:
        log(f"Warning: Could not read {OUTPUT_FILE} for resume: {e}")
    
    return finished

async def get_ptn_list(page, category_name, ptn_param):
    url = f"{BASE_URL}?ptn={ptn_param}" if ptn_param else BASE_URL
    log(f"Fetching PTN list for {category_name}...")
    await page.goto(url, timeout=60000)
    await page.wait_for_selector("table", timeout=30000)
    
    ptns = await page.evaluate('''() => {
        const links = Array.from(document.querySelectorAll('a[href*="?ptn="]'));
        return links
            .filter(a => !a.href.includes('ptn=-')) // Filter out category tabs
            .map(a => ({
                url: a.href,
                name: a.innerText.trim() || a.textContent.trim(),
                id: a.href.split('ptn=')[1]
            }))
            .filter(p => p.name && isNaN(p.name))
            .filter((v, i, a) => a.findIndex(t => t.id === v.id) === i);
    }''')
    log(f"Found {len(ptns)} PTNs in {category_name}")
    return ptns

async def get_prodi_list(page, ptn):
    log(f"  Fetching prodi list for {ptn['name']}...")
    await page.goto(ptn['url'], timeout=60000)
    await page.wait_for_selector("table", timeout=30000)
    
    prodi_list = await page.evaluate(r'''() => {
        const tables = Array.from(document.querySelectorAll('table'));
        const results = [];
        
        // Find the table that actually has the prodi list (not the wrapper)
        const prodiTable = tables.find(t => {
            const rows = t.querySelectorAll('tr');
            if (rows.length < 2) return false; 
            
            const headerText = t.innerText.toUpperCase();
            return headerText.includes('KODE') && headerText.includes('NAMA') && headerText.includes('JENJANG') && !headerText.includes('DAFTAR PRODI');
        });
        
        if (!prodiTable) return [];
        
        const rows = Array.from(prodiTable.querySelectorAll('tr'));
        rows.forEach(tr => {
            const tds = tr.querySelectorAll('td');
            if (tds.length >= 6) {
                const kode = tds[1].innerText.trim();
                const nama = tds[2].innerText.trim();
                
                if (kode === "KODE" || isNaN(kode)) return;

                const prodiLink = tr.querySelector('a[href*="prodi="]');
                let pId = "";
                if (prodiLink) {
                    try {
                        const params = new URLSearchParams(prodiLink.href.split('?')[1]);
                        pId = params.get("prodi");
                    } catch(e) {}
                }
                
                if (!pId) {
                    pId = kode.slice(-6);
                }

                results.push({
                    kode: kode,
                    nama: nama,
                    jenjang: tds[3].innerText.trim(),
                    id: pId
                });
            }
        });
        return results;
    }''')
    log(f"    Found {len(prodi_list)} prodi")
    return prodi_list

async def scrape_prodi_details(page, ptn, prodi, category):
    # jenis=2 is for provincial breakdown which often also includes historical data
    # We will try to extract both from the panels
    url = f"{BASE_URL}?ptn={ptn['id']}&prodi={prodi['id']}&jenis=2"
    log(f"      Scraping {prodi['nama']} ({prodi['kode']})...")
    
    try:
        await page.goto(url, timeout=30000)
        await page.wait_for_selector("table", timeout=15000)
        # Small delay to ensure table content (AJAX) is fully rendered
        await page.wait_for_timeout(1000)
        
        # Extract everything in one go from the page
        data = await page.evaluate(r'''() => {
            const tables = Array.from(document.querySelectorAll('table'));
            let yearlyTotals = {}; // year -> {peminat, daya_tampung}
            let provincialMap = new Map(); // "year|provinsi" -> peminat
            
            const provinceKeywords = ['Aceh', 'Bali', 'Banten', 'Bengkulu', 'Gorontalo', 'Jakarta', 
                                     'Jambi', 'Jawa', 'Kalimantan', 'Lampung', 'Maluku', 'Nusa', 
                                     'Papua', 'Riau', 'Sulawesi', 'Sumatera', 'Yogyakarta', 'Luar Negeri'];

            for (const table of tables) {
                // Ignore hidden or tiny tables
                if (table.offsetWidth === 0 || table.offsetHeight === 0) continue;
                
                const headerRows = Array.from(table.querySelectorAll('thead tr'));
                if (headerRows.length === 0) continue;

                // Find the header row that actually contains the years
                let yearColumns = {}; // columnIndex -> year
                let foundYears = false;
                
                for (const hRow of headerRows) {
                    const headers = Array.from(hRow.querySelectorAll('th, td')).map(h => h.innerText.trim());
                    headers.forEach((h, idx) => {
                        if (/^\d{4}$/.test(h)) {
                            yearColumns[idx] = h;
                            foundYears = true;
                        }
                    });
                    if (foundYears) break;
                }
                
                if (!foundYears) continue;

                const rows = Array.from(table.querySelectorAll('tbody tr'));
                for (const row of rows) {
                    const cells = Array.from(row.querySelectorAll('td')).map(c => c.innerText.trim());
                    if (cells.length === 0) continue;
                    
                    const label = cells[0];
                    if (!label) continue;
                    
                    if (label === "Jumlah Peminat") {
                        Object.entries(yearColumns).forEach(([idx, year]) => {
                            const val = (cells[idx] || '').trim();
                            if (val && !isNaN(val.replace(/[.,]/g, ''))) {
                                if (!yearlyTotals[year]) yearlyTotals[year] = { peminat: '0', daya_tampung: '0' };
                                if (val !== '0' || yearlyTotals[year].peminat === '0') {
                                    yearlyTotals[year].peminat = val;
                                }
                            }
                        });
                    } else if (label === "Daya Tampung") {
                        Object.entries(yearColumns).forEach(([idx, year]) => {
                            const rawVal = (cells[idx] || '').trim();
                            if (rawVal) {
                                const val = rawVal.split(/[\s\n(]/)[0];
                                if (!isNaN(val.replace(/[.,]/g, ''))) {
                                    if (!yearlyTotals[year]) yearlyTotals[year] = { peminat: '0', daya_tampung: '0' };
                                    if (val !== '0' || yearlyTotals[year].daya_tampung === '0') {
                                        yearlyTotals[year].daya_tampung = val;
                                    }
                                }
                            }
                        });
                    } else {
                        const isProvince = provinceKeywords.some(k => label.includes(k));
                        if (isProvince) {
                            Object.entries(yearColumns).forEach(([idx, year]) => {
                                const val = (cells[idx] || '').trim();
                                if (val && !isNaN(val.replace(/[.,]/g, ''))) {
                                    const key = `${year}|${label}`;
                                    if (!provincialMap.has(key) || val !== '0') {
                                        provincialMap.set(key, val);
                                    }
                                }
                            });
                        }
                    }
                }
            }
            
            const provincialData = Array.from(provincialMap.entries()).map(([key, peminat]) => {
                const [year, provinsi] = key.split('|');
                return { year, provinsi, peminat };
            });
            
            return { yearlyStats: yearlyTotals, provincialData };
        }''')
        
        # Process and return the rows
        all_labels = [
            'Aceh', 'Bali', 'Banten', 'Bengkulu', 'DI Yogyakarta', 'DKI Jakarta', 
            'Gorontalo', 'Jambi', 'Jawa Barat', 'Jawa Tengah', 'Jawa Timur', 
            'Kalimantan Barat', 'Kalimantan Selatan', 'Kalimantan Tengah', 
            'Kalimantan Timur', 'Kalimantan Utara', 'Kepulauan Riau', 'Lampung', 
            'Luar Negeri', 'Maluku', 'Maluku Utara', 'Nusa Tenggara Barat', 
            'Nusa Tenggara Timur', 'Papua', 'Papua Barat', 'Riau', 'Sulawesi Barat', 
            'Sulawesi Selatan', 'Sulawesi Tengah', 'Sulawesi Tenggara', 'Sulawesi Utara', 
            'Sumatera Barat', 'Sumatera Selatan', 'Sumatera Utara'
        ]

        results = []
        yearly_stats = data['yearlyStats']
        prov_map = data['provincialData'] # This is an array of {year, provinsi, peminat}
        
        # Create a lookup for found provincial data
        lookup = {}
        for p_data in prov_map:
            key = f"{p_data['year']}|{p_data['provinsi']}"
            lookup[key] = p_data['peminat']

        # Ensure every year found has a full set of provincial rows
        for year, stats in yearly_stats.items():
            for prov in all_labels:
                val = lookup.get(f"{year}|{prov}", '0')
                results.append({
                    'PTN_ID': ptn['id'],
                    'PTN_Name': ptn['name'],
                    'Category': category,
                    'Kode_Prodi': prodi['kode'],
                    'Nama_Prodi': prodi['nama'],
                    'Jenjang': prodi['jenjang'],
                    'Year': year,
                    'Provinsi': prov,
                    'Peminat_Provinsi': val,
                    'Total_Peminat_Year': stats['peminat'],
                    'Daya_Tampung_Year': stats['daya_tampung']
                })
        
        return results

    except Exception as e:
        log(f"      Error scraping {prodi['nama']}: {e}")
        return []

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"
        )
        page = await context.new_page()

        finished_ptns = get_finished_ptns()
        if finished_ptns:
            log(f"Resuming: Skipping {len(finished_ptns)} already scraped PTNs.")

        # Initialize CSV if not exists or write header if empty
        fieldnames = ['PTN_ID', 'PTN_Name', 'Category', 'Kode_Prodi', 'Nama_Prodi', 'Jenjang', 'Year', 'Provinsi', 'Peminat_Provinsi', 'Total_Peminat_Year', 'Daya_Tampung_Year']
        file_exists = os.path.exists(OUTPUT_FILE)
        
        if not file_exists:
            with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()

        for cat_name, ptn_param in CATEGORIES.items():
            ptns = await get_ptn_list(page, cat_name, ptn_param)
            
            for ptn in ptns:
                if ptn['id'] in finished_ptns:
                    log(f"  Skipping {ptn['name']} (Already done)")
                    continue
                    
                prodi_list = await get_prodi_list(page, ptn)
                
                for prodi in prodi_list:
                    results = await scrape_prodi_details(page, ptn, prodi, cat_name)
                    
                    if results:
                        with open(OUTPUT_FILE, 'a', newline='', encoding='utf-8') as f:
                            writer = csv.DictWriter(f, fieldnames=fieldnames)
                            writer.writerows(results)
                    
                    await asyncio.sleep(random.uniform(0.1, 0.4)) # Politeness

        await browser.close()
        log(f"Scraping complete! Data saved to {OUTPUT_FILE}")

if __name__ == "__main__":
    asyncio.run(main())
