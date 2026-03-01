import asyncio
from playwright.async_api import async_playwright

PTN_URL = "https://sidata-ptn-snpmb.bppp.kemdikbud.go.id/ptn_sb.php?ptn=111"

async def inspect():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()
        
        print(f"Navigating to {PTN_URL}...")
        await page.goto(PTN_URL, timeout=60000)
        await page.wait_for_selector("table", timeout=30000)

        # 1. Find the correct link for a Prodi
        # The table usually has headers. We want the body.
        # Column 3 (index 2) is usually Nama Prodi
        print("Searching for Prodi link in table...")
        prodi_info = await page.evaluate('''() => {
            const rows = Array.from(document.querySelectorAll('tr'));
            for (const tr of rows) {
                const tds = tr.querySelectorAll('td');
                if (tds.length > 3) {
                    // Try to find a link in the 3rd column (Nama Prodi)
                    const link = tds[2].querySelector('a'); 
                    if (link) {
                        return {
                            text: link.innerText.trim(),
                            href: link.href,
                            html: link.outerHTML
                        };
                    }
                }
            }
            return null;
        }''')

        if prodi_info:
            print(f"Found Target Prodi: {prodi_info['text']}")
            print(f"URL: {prodi_info['href']}")
            
            # Navigate to it
            await page.goto(prodi_info['href'])
            await page.wait_for_load_state("domcontentloaded")
            
            # Inspect the tables on the Detail Page
            print("\n--- Detail Page Analysis ---")
            
            # Check for "Sebaran Data" or similar headers
            page_text = await page.evaluate("document.body.innerText")
            if "Peminat" in page_text: print("Found word 'Peminat' in body.")
            if "Sebaran" in page_text: print("Found word 'Sebaran' in body.")

            # Dump tables
            tables_data = await page.evaluate('''() => {
                const tables = Array.from(document.querySelectorAll('table'));
                return tables.map((t, i) => {
                    const rows = Array.from(t.querySelectorAll('tr'));
                    const headers = Array.from(t.querySelectorAll('th')).map(h => h.innerText.trim());
                    const first_row = rows.length > 1 ? rows[1].innerText.trim() : "No data row";
                    return {
                        index: i,
                        headers: headers,
                        row_count: rows.length,
                        sample: first_row
                    };
                });
            }''')
            
            for t in tables_data:
                print(f"Table {t['index']}: Rows={t['row_count']}")
                print(f"  Headers: {t['headers']}")
                print(f"  Sample: {t['sample'][:100]}...")

        else:
            print("Could not find a Prodi link in the table.")

        await browser.close()

if __name__ == "__main__":
    asyncio.run(inspect())
