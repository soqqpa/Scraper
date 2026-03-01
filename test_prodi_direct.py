import asyncio
from playwright.async_api import async_playwright

# URL found in inspection
BASE_URL = "https://sidatagrun-public-1076756628210.asia-southeast2.run.app/ptn_sb.php?ptn=111&prodi=11111010&jenis={}"

async def test_direct():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context()
        page = await context.new_page()
        
        for j in [0, 1, 2]:
            url = BASE_URL.format(j)
            print(f"\nChecking Jenis={j}: {url}")
            await page.goto(url, timeout=60000)
            
            # Check content
            content = await page.content()
            if "Provinsi" in content:
                print(f"  [MATCH] Found 'Provinsi' in content!")
            else:
                print(f"  No 'Provinsi' found.")

            # Dump tables
            tables = await page.evaluate('''() => {
                 return Array.from(document.querySelectorAll('table')).map(t => ({
                     headers: Array.from(t.querySelectorAll('th')).map(h => h.innerText.trim()).join('|'),
                     sample: t.innerText.substring(0, 50).replace(/\\n/g, ' ')
                 }));
             }''')
            for i, t in enumerate(tables):
                 print(f"  Table {i}: Headers[{t['headers']}] Content[{t['sample']}...]")

        await browser.close()

if __name__ == "__main__":
    asyncio.run(test_direct())
