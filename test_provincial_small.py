import asyncio
import csv
from playwright.async_api import async_playwright

INPUT_CSV = "snbt_data_full.csv"

async def test_small():
    print("Step 1: Reading CSV...")
    prodi_list = []
    
    try:
        with open(INPUT_CSV, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for idx, row in enumerate(reader):
                if idx >= 3:  # Only read first 3 rows
                    break
                prodi_list.append({
                    'ptn_id': row['PTN_ID'],
                    'ptn_name': row['PTN_Name'],
                    'kode_prodi': row['Kode_Prodi'],
                    'nama_prodi': row['Nama_Prodi']
                })
        print(f"Step 2: Loaded {len(prodi_list)} programs")
        
        for p in prodi_list:
            print(f"  - {p['nama_prodi']} ({p['kode_prodi']})")
        
        print("Step 3: Launching browser...")
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(headless=False)
            page = await browser.new_page()
            print("Step 4: Browser launched successfully!")
            
            # Test one URL
            prodi_id = prodi_list[0]['kode_prodi'][-6:]
            url = f"https://sidatagrun-public-1076756628210.asia-southeast2.run.app/ptn_sb.php?ptn={prodi_list[0]['ptn_id']}&prodi={prodi_id}&jenis=2"
            print(f"Step 5: Navigating to {url}")
            
            await page.goto(url, timeout=60000)
            print("Step 6: Page loaded!")
            
            await browser.close()
            print("Step 7: Done!")
            
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_small())
