import asyncio
import csv
import os
import random
from playwright.async_api import async_playwright

# Configuration
BASE_URL = "https://sidata-ptn-snpmb.bppp.kemdikbud.go.id/ptn_sb.php"
OUTPUT_FILE = "snbt_data_full.csv"
MAX_RETRIES = 3

async def scrape_snbt():
    async with async_playwright() as p:
        # Launch browser (headless=False so you can see it working and debug if needed)
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"
        )
        page = await context.new_page()

        print(f"Navigating to {BASE_URL}...")
        await page.goto(BASE_URL, timeout=60000)
        
        # Wait for the table to load
        await page.wait_for_selector("table", timeout=30000)

        # Extract PTN Links
        ptn_links = await page.evaluate('''() => {
            const links = Array.from(document.querySelectorAll('a[href*="?ptn="]'));
            return links
                .filter(a => !a.href.includes('ptn=-'))
                .map(a => {
                    // Sometimes text is inside a child span or similar
                    let name = a.innerText.trim();
                    if (!name) name = a.textContent.trim();
                    return {
                        url: a.href,
                        name: name,
                        id: a.href.split('ptn=')[1]
                    };
                })
                .filter(pd => pd.name.length > 0) // Ensure we have a name
                .filter(pd => isNaN(pd.name)) // Filter out numeric names (Project ID links)
                .filter((v,i,a)=>a.findIndex(t=>(t.id===v.id))===i); // Deduplicate
        }''')
        
        print(f"Found {len(ptn_links)} PTNs.")
        
        # Initialize CSV
        with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['PTN_ID', 'PTN_Name', 'Kode_Prodi', 'Nama_Prodi', 'Jenjang', 'Daya_Tampung_2026', 'Peminat_2025', 'Link_Detail'])

        # Iterate through PTNs
        for idx, ptn in enumerate(ptn_links):
            print(f"[{idx+1}/{len(ptn_links)}] Processing {ptn['name']} ({ptn['id']})...")
            
            # Navigate to detail page
            try:
                await page.goto(ptn['url'], timeout=45000)
                
                # Check if we were redirected back to the main list
                # The server often blocks by redirecting. 
                # Playwright handling: The browser should maintain session state.
                
                # Wait for potential table
                try:
                    await page.wait_for_selector("table", state="visible", timeout=10000)
                except:
                    print(f"  Warning: No table found for {ptn['name']}. Possible block or empty.")
                    continue

                # Scrape Rows
                # Row structure assumption based on typical SNPMB layout
                data = await page.evaluate('''() => {
                    const rows = Array.from(document.querySelectorAll('tr'));
                    const results = [];
                    rows.forEach(tr => {
                        const tds = tr.querySelectorAll('td');
                        if (tds.length >= 6) {
                            // Heuristic: check if column 2 contains a link (Prodi Name usually linked)
                            const prodiLink = tds[2].querySelector('a');
                            if (prodiLink) {
                                results.push({
                                    kode_prodi: tds[1].innerText.trim(),
                                    nama_prodi: tds[2].innerText.trim(),
                                    jenjang: tds[3].innerText.trim(),
                                    daya_tampung: tds[4].innerText.trim(),
                                    peminat: tds[5].innerText.trim()
                                });
                            }
                        }
                    });
                    return results;
                }''')
                
                if data:
                    print(f"  Extracted {len(data)} prodi.")
                    with open(OUTPUT_FILE, 'a', newline='', encoding='utf-8') as f:
                        writer = csv.writer(f)
                        for row in data:
                            writer.writerow([
                                ptn['id'], 
                                ptn['name'], 
                                row['kode_prodi'], 
                                row['nama_prodi'], 
                                row['jenjang'], 
                                row['daya_tampung'], 
                                row['peminat'], 
                                ptn['url']
                            ])
                else:
                    print("  No data rows found.")

            except Exception as e:
                print(f"  Error processing {ptn['name']}: {e}")

            # Politeness delay
            await asyncio.sleep(random.uniform(1.0, 3.0))

        await browser.close()
        print(f"\nDone! Data saved to {OUTPUT_FILE}")

if __name__ == "__main__":
    asyncio.run(scrape_snbt())
