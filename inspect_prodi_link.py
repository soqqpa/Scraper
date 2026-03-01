import asyncio
from playwright.async_api import async_playwright

PTN_URL = "https://sidata-ptn-snpmb.bppp.kemdikbud.go.id/ptn_sb.php?ptn=111"

async def inspect():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()
        
        print(f"Navigating to ROOT...")
        await page.goto("https://sidata-ptn-snpmb.bppp.kemdikbud.go.id/ptn_sb.php", timeout=60000)
        await page.wait_for_selector("table", timeout=30000)

        print("Searching for 'Universitas Syiah Kuala' link...")
        # Find the link and click it
        ptn_clicked = await page.evaluate('''() => {
            const links = Array.from(document.querySelectorAll('a'));
            const target = links.find(a => a.innerText.includes("SYIAH KUALA"));
            if (target) {
                target.click();
                return true;
            }
            return false;
        }''')
        
        if not ptn_clicked:
            print("Could not find USK link.")
            return

        print("Clicked USK. Waiting for navigation...")
        await page.wait_for_load_state("networkidle")
        await asyncio.sleep(5) # Extra buffer
        
        print("Auditing links in first 10 rows of DETAIL page...")
        rows_data = await page.evaluate('''() => {
            const rows = Array.from(document.querySelectorAll('tr'));
            const results = [];
            // Skip first few if they are headers (heuristic)
            for (let i = 0; i < Math.min(rows.length, 15); i++) {
                const tr = rows[i];
                const tds = Array.from(tr.querySelectorAll('td'));
                const links = Array.from(tr.querySelectorAll('a')).map(a => ({
                    text: a.innerText.trim(),
                    href: a.href,
                    parent_idx: tds.findIndex(td => td.contains(a))
                }));
                
                if (tds.length > 0) {
                    results.push({
                        row_idx: i,
                        text_sample: tr.innerText.substring(0, 50),
                        links: links
                    });
                }
            }
            return results;
        }''')

        target_link = None
        for r in rows_data:
            print(f"Row {r['row_idx']}: {r['text_sample']}...")
            for l in r['links']:
                print(f"  - Link (Col {l['parent_idx']}): '{l['text']}' -> {l['href']}")
                # Heuristic: Find a link that is NOT the PTN link and looks like a Prodi Code or Name
                if "ptn=" in l['href'] and "prodi=" not in l['href']:
                     # This is likely the current page link (useless)
                     pass
                elif "prodi=" in l['href']:
                     target_link = l['href']
                     print(f"    [MATCH] Found Prodi Parameter!")
                
        # If we didn't find 'prodi=', maybe it's cleaner. 
        # But let's look for ANY link that isn't just '?ptn=111'
        
        await browser.close()

if __name__ == "__main__":
    asyncio.run(inspect())
