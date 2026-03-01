import csv
import time
import os
from playwright.sync_api import sync_playwright

def get_unique_ptns(input_file):
    ptns = set()
    with open(input_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            ptns.add(row['Universitas'])
    return sorted(list(ptns))

def scrape_institusi():
    ptns = get_unique_ptns('ptn_prodi_list.csv')
    output_file = 'ptn_accreditation_banpt.csv'
    
    # Resume capability
    done_ptns = set()
    if os.path.exists(output_file):
        with open(output_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row['BAN-PT_Name'] != 'NOT FOUND' and row['BAN-PT_Name'] != '':
                    done_ptns.add(row['Universitas'])
        print(f"Resuming. Found {len(done_ptns)} PTNs already processed.")
    else:
        with open(output_file, 'w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=['Universitas', 'BAN-PT_Name', 'Peringkat', 'No_SK', 'Tahun_SK', 'Wilayah'])
            writer.writeheader()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()
        page.set_default_timeout(100000)
        
        print("Navigating to BAN-PT directory...")
        try:
            page.goto("https://www.banpt.or.id/direktori/institusi/pencarian_institusi.php", timeout=120000)
            page.wait_for_selector('input[placeholder="Perguruan Tinggi"]', timeout=60000)
        except Exception as e:
            print(f"Failed to load page: {e}")
            browser.close()
            return

        for ptn in ptns:
            if ptn in done_ptns:
                continue
                
            search_query = ptn
            up_ptn = ptn.upper().strip()
            if 'BJ. HABIBIE' in up_ptn or 'BJ HABIBIE' in up_ptn:
                search_query = 'INSTITUT TEKNOLOGI BACHARUDDIN JUSUF HABIBIE'
            elif up_ptn.startswith('UIN ') or ' UIN ' in up_ptn:
                search_query = up_ptn.replace('UIN ', 'UNIVERSITAS ISLAM NEGERI ')
            elif up_ptn.startswith('ISI ') or ' ISI ' in up_ptn:
                search_query = up_ptn.replace('ISI ', 'INSTITUT SENI INDONESIA ')
            elif up_ptn.startswith('ISBI ') or ' ISBI ' in up_ptn:
                search_query = up_ptn.replace('ISBI ', 'INSTITUT SENI BUDAYA INDONESIA ')
            
            if search_query != ptn:
                print(f"Expanding acronym for search: {ptn} -> {search_query}")

            print(f"Searching for: {search_query}")
            try:
                search_input = page.locator('input[placeholder="Perguruan Tinggi"]')
                search_input.fill('')
                search_input.type(search_query, delay=50)
                
                # Wait for potential loading with refresh retry
                success = False
                for refresh_attempt in range(2):
                    try:
                        time.sleep(2)
                        page.wait_for_selector('div.dataTables_processing', state='hidden', timeout=20000)
                        success = True
                        break
                    except:
                        print(f"Slow loading for {ptn}, refreshing page (Attempt {refresh_attempt+1})...")
                        page.reload()
                        page.wait_for_selector('input[placeholder="Perguruan Tinggi"]', timeout=60000)
                        search_input = page.locator('input[placeholder="Perguruan Tinggi"]')
                        search_input.fill('')
                        search_input.type(search_query, delay=50)
                
                if not success:
                    print(f"Gave up on {ptn} after refreshes.")
                    continue
                    
                empty_msg = page.query_selector('td.dataTables_empty')
                if empty_msg:
                    # If full expansion fails, try a shorter version but keep the expansion
                    short_terms = search_query.split()
                    short_name = " ".join(short_terms[:3]) if len(short_terms) > 3 else search_query
                    print(f"Retrying with: {short_name}")
                    search_input.fill('')
                    search_input.type(short_name, delay=50)
                    try:
                        page.wait_for_selector('div.dataTables_processing', state='hidden', timeout=20000)
                    except:
                        pass
                    empty_msg = page.query_selector('td.dataTables_empty')

                rows = page.query_selector_all('table#table tbody tr')
                
                found = False
                for row in rows:
                    cols = row.query_selector_all('td')
                    if len(cols) >= 5:
                        name = cols[0].inner_text().strip()
                        if name == 'No data available in table': continue
                            
                        search_terms = search_query.lower().split()
                        name_lower = name.lower()
                        if all(term in name_lower for term in search_terms if len(term) > 2) or ptn.lower() in name_lower:
                            res = {
                                'Universitas': ptn,
                                'BAN-PT_Name': name,
                                'Peringkat': cols[1].inner_text().strip(),
                                'No_SK': cols[2].inner_text().strip(),
                                'Tahun_SK': cols[3].inner_text().strip(),
                                'Wilayah': cols[4].inner_text().strip()
                            }
                            with open(output_file, 'a', encoding='utf-8', newline='') as f:
                                writer = csv.DictWriter(f, fieldnames=['Universitas', 'BAN-PT_Name', 'Peringkat', 'No_SK', 'Tahun_SK', 'Wilayah'])
                                writer.writerow(res)
                            print(f"Found: {name} - {cols[1].inner_text().strip()}")
                            found = True
                            break
                
                if not found:
                    print(f"Not found: {ptn}")
                    with open(output_file, 'a', encoding='utf-8', newline='') as f:
                        writer = csv.DictWriter(f, fieldnames=['Universitas', 'BAN-PT_Name', 'Peringkat', 'No_SK', 'Tahun_SK', 'Wilayah'])
                        writer.writerow({'Universitas': ptn, 'BAN-PT_Name': 'NOT FOUND', 'Peringkat': '-', 'No_SK': '-', 'Tahun_SK': '-', 'Wilayah': '-'})
                    
            except Exception as e:
                print(f"Error searching {ptn}: {e}")
                
        browser.close()
        print("Scraping finished.")

if __name__ == "__main__":
    scrape_institusi()
