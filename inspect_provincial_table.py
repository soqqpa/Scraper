import asyncio
from playwright.async_api import async_playwright

# Test URL from earlier inspection
TEST_URL = "https://sidatagrun-public-1076756628210.asia-southeast2.run.app/ptn_sb.php?ptn=111&prodi=111001&jenis=2"

async def inspect_tables():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()
        
        print(f"Navigating to {TEST_URL}")
        await page.goto(TEST_URL, timeout=60000)
        await page.wait_for_selector("table", timeout=10000)
        
        # Dump all tables with more detail
        tables_info = await page.evaluate('''() => {
            const tables = Array.from(document.querySelectorAll('table'));
            return tables.map((t, idx) => {
                const headers = Array.from(t.querySelectorAll('th')).map(h => h.innerText.trim());
                const rows = Array.from(t.querySelectorAll('tr'));
                const firstRow = rows.length > 1 ? Array.from(rows[1].querySelectorAll('td, th')).map(c => c.innerText.trim()) : [];
                
                return {
                    index: idx,
                    headers: headers,
                    rowCount: rows.length,
                    firstRowSample: firstRow,
                    containsProvinsi: t.innerText.toLowerCase().includes('provinsi'),
                    textSnippet: t.innerText.substring(0, 200)
                };
            });
        }''')
        
        print("\n=== TABLE ANALYSIS ===")
        for t in tables_info:
            print(f"\nTable {t['index']}:")
            print(f"  Rows: {t['rowCount']}")
            print(f"  Headers: {t['headers']}")
            print(f"  First Row: {t['firstRowSample']}")
            print(f"  Contains 'Provinsi': {t['containsProvinsi']}")
            if t['containsProvinsi']:
                print(f"  Text snippet: {t['textSnippet'][:100]}...")
        
        await browser.close()

if __name__ == "__main__":
    asyncio.run(inspect_tables())
