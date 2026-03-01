import asyncio
import csv
import random
import os
from playwright.async_api import async_playwright

# Configuration
BASE_URL = "https://sidatagrun-public-1076756628210.asia-southeast2.run.app/ptn_sb.php"
OUTPUT_FILE = "snbt_test_dataset.csv"
CATEGORIES = {
    "AKADEMIK": "",
    "VOKASI": "-2",
    "PT KIN": "-3"
}

def log(msg):
    print(msg, flush=True)

async def get_ptn_list(page, category_name, ptn_param):
    url = f"{BASE_URL}?ptn={ptn_param}" if ptn_param else BASE_URL
    log(f"Fetching PTN list for {category_name}...")
    await page.goto(url, timeout=60000)
    await page.wait_for_selector("table", timeout=30000)
    
    ptns = await page.evaluate('''() => {
        const links = Array.from(document.querySelectorAll('a[href*="?ptn="]'));
        return links
            .filter(a => !a.href.includes('ptn=-'))
            .map(a => ({
                url: a.href,
                name: a.innerText.trim() || a.textContent.trim(),
                id: a.href.split('ptn=')[1]
            }))
            .filter(p => p.name && isNaN(p.name))
            .filter((v, i, a) => a.findIndex(t => t.id === v.id) === i);
    }''')
    log(f"Found {len(ptns)} PTNs in {category_name}")
    return ptns[:1] # ONLY 1 PTN FOR TESTING

async def get_prodi_list(page, ptn):
    log(f"  Fetching prodi list for {ptn['name']}...")
    await page.goto(ptn['url'], timeout=60000)
    await page.wait_for_selector("table", timeout=30000)
    
    prodi_list = await page.evaluate('''() => {
        const rows = Array.from(document.querySelectorAll('tr'));
        const results = [];
        rows.forEach(tr => {
            const tds = tr.querySelectorAll('td');
            if (tds.length >= 6) {
                const prodiLink = tds[2].querySelector('a');
                if (prodiLink) {
                    results.push({
                        kode: tds[1].innerText.trim(),
                        nama: tds[2].innerText.trim(),
                        jenjang: tds[3].innerText.trim(),
                        id: tds[1].innerText.trim().slice(-6)
                    });
                }
            }
        });
        return results;
    }''')
    log(f"    Found {len(prodi_list)} prodi")
    return prodi_list[:2] # ONLY 2 PRODI FOR TESTING

async def scrape_prodi_details(page, ptn, prodi, category):
    url = f"{BASE_URL}?ptn={ptn['id']}&prodi={prodi['id']}&jenis=2"
    log(f"      Scraping {prodi['nama']} ({prodi['kode']})...")
    
    try:
        await page.goto(url, timeout=60000)
        await page.wait_for_selector("table", timeout=10000)
        
        data = await page.evaluate(r'''() => {
            const tables = Array.from(document.querySelectorAll('table'));
            let yearlyTotals = {};
            let provincialMap = new Map();
            
            const provinceKeywords = ['Aceh', 'Bali', 'Banten', 'Bengkulu', 'Gorontalo', 'Jakarta', 
                                     'Jambi', 'Jawa', 'Kalimantan', 'Lampung', 'Maluku', 'Nusa', 
                                     'Papua', 'Riau', 'Sulawesi', 'Sumatera', 'Yogyakarta', 'Luar Negeri'];

            for (const table of tables) {
                const headers = Array.from(table.querySelectorAll('thead th, thead td')).map(h => h.innerText.trim());
                if (headers.length === 0) continue;
                
                const yearColumns = {};
                headers.forEach((h, idx) => {
                    if (/^\d{4}$/.test(h)) yearColumns[idx] = h;
                });
                
                if (Object.keys(yearColumns).length === 0) continue;

                const rows = Array.from(table.querySelectorAll('tbody tr'));
                for (const row of rows) {
                    const cells = Array.from(row.querySelectorAll('td')).map(c => c.innerText.trim());
                    if (cells.length === 0) continue;
                    
                    const label = cells[0];
                    if (label === "Jumlah Peminat") {
                        Object.entries(yearColumns).forEach(([idx, year]) => {
                            if (!yearlyTotals[year]) yearlyTotals[year] = { peminat: '0', daya_tampung: '0' };
                            const val = cells[idx] || '0';
                            if (val !== '0' || yearlyTotals[year].peminat === '0') yearlyTotals[year].peminat = val;
                        });
                    } else if (label === "Daya Tampung") {
                        Object.entries(yearColumns).forEach(([idx, year]) => {
                            if (!yearlyTotals[year]) yearlyTotals[year] = { peminat: '0', daya_tampung: '0' };
                            const val = (cells[idx] || '0').split(/[\s\n(]/)[0];
                            if (val !== '0' || yearlyTotals[year].daya_tampung === '0') yearlyTotals[year].daya_tampung = val;
                        });
                    } else {
                        const isProvince = provinceKeywords.some(k => label.includes(k));
                        if (isProvince) {
                            Object.entries(yearColumns).forEach(([idx, year]) => {
                                const key = `${year}|${label}`;
                                const val = cells[idx] || '0';
                                if (!provincialMap.has(key) || val !== '0') provincialMap.set(key, val);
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
        
        results = []
        yearly_stats = data['yearlyStats']
        provincial_data = data['provincialData']
        
        if provincial_data:
            for row in provincial_data:
                year = row['year']
                stats = yearly_stats.get(year, {'peminat': '0', 'daya_tampung': '0'})
                results.append({
                    'PTN_ID': ptn['id'],
                    'PTN_Name': ptn['name'],
                    'Category': category,
                    'Kode_Prodi': prodi['kode'],
                    'Nama_Prodi': prodi['nama'],
                    'Jenjang': prodi['jenjang'],
                    'Year': year,
                    'Provinsi': row['provinsi'],
                    'Peminat_Provinsi': row['peminat'],
                    'Total_Peminat_Year': stats['peminat'],
                    'Daya_Tampung_Year': stats['daya_tampung']
                })
        else:
            for year, stats in yearly_stats.items():
                results.append({
                    'PTN_ID': ptn['id'],
                    'PTN_Name': ptn['name'],
                    'Category': category,
                    'Kode_Prodi': prodi['kode'],
                    'Nama_Prodi': prodi['nama'],
                    'Jenjang': prodi['jenjang'],
                    'Year': year,
                    'Provinsi': 'TOTAL',
                    'Peminat_Provinsi': stats['peminat'],
                    'Total_Peminat_Year': stats['peminat'],
                    'Daya_Tampung_Year': stats['daya_tampung']
                })
        
        return results

    except Exception as e:
        log(f"      Error scraping {prodi['nama']}: {e}")
        return []

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"
        )
        page = await context.new_page()

        fieldnames = ['PTN_ID', 'PTN_Name', 'Category', 'Kode_Prodi', 'Nama_Prodi', 'Jenjang', 'Year', 'Provinsi', 'Peminat_Provinsi', 'Total_Peminat_Year', 'Daya_Tampung_Year']
        with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()

        for cat_name, ptn_param in CATEGORIES.items():
            ptns = await get_ptn_list(page, cat_name, ptn_param)
            
            for ptn in ptns:
                prodi_list = await get_prodi_list(page, ptn)
                
                for prodi in prodi_list:
                    results = await scrape_prodi_details(page, ptn, prodi, cat_name)
                    
                    if results:
                        with open(OUTPUT_FILE, 'a', newline='', encoding='utf-8') as f:
                            writer = csv.DictWriter(f, fieldnames=fieldnames)
                            writer.writerows(results)
                    
                    await asyncio.sleep(0.5)

        await browser.close()
        log(f"Testing complete! Data saved to {OUTPUT_FILE}")

if __name__ == "__main__":
    asyncio.run(main())
