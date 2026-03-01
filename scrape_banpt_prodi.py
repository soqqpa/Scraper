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

def scrape_prodi():
    ptns = get_unique_ptns('ptn_prodi_list.csv')
    output_file = 'prodi_accreditation_banpt.csv'
    headers = ['Universitas', 'Program_Studi', 'Jenjang', 'Wilayah', 'No_SK', 'Tahun_SK', 'Peringkat', 'Tanggal_Kedaluwarsa', 'Status_Kadaluarsa']
    
    done_ptns = set()
    if os.path.exists(output_file):
        try:
            with open(output_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                # If header is broken, this might fail or mis-read.
                # We'll just check if the last few PTNs in the file are done.
                for row in reader:
                    u = row.get('Universitas')
                    p = row.get('Program_Studi')
                    if u and p and p != 'NOT FOUND' and p != '':
                        done_ptns.add(u.upper().strip())
        except Exception as e:
            print(f"Error reading existing file for resume: {e}")
            # If it's very broken, we might want to overwrite header
            pass
            
        print(f"Resuming. Found {len(done_ptns)} PTNs already processed.")
        # If header was wrong, let's fix it by rewriting the file with a new header if empty or just appending correctly
        # But if we just start appending now with the correct DictWriter, it will mismatch the old header.
        # It's better to fix the header once.
    else:
        with open(output_file, 'w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            writer.writeheader()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()
        page.set_default_timeout(100000)
        
        print("Navigating to BAN-PT Prodi directory...")
        max_retries = 3
        for attempt in range(max_retries):
            try:
                page.goto("https://www.banpt.or.id/direktori/prodi/pencarian_prodi.php", wait_until="load", timeout=120000)
                page.wait_for_selector('input[placeholder="Perguruan Tinggi"]', timeout=60000)
                break
            except Exception as e:
                print(f"Attempt {attempt+1} failed: {e}")
                if attempt == max_retries - 1:
                    browser.close()
                    return
                time.sleep(5)

        for ptn in ptns:
            ptn_upper = ptn.upper().strip()
            if ptn_upper in done_ptns:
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

            print(f"\nScraping prodi for: {search_query}")
            try:
                pt_input = page.locator('input[placeholder="Perguruan Tinggi"]')
                pt_input.fill('')
                pt_input.type(search_query, delay=50)
                
                # Wait for potential loading with refresh retry
                success = False
                for refresh_attempt in range(2):
                    try:
                        # Short wait first
                        time.sleep(2) 
                        page.wait_for_selector('div.dataTables_processing', state='hidden', timeout=20000)
                        success = True
                        break
                    except:
                        print(f"  Slow loading for {ptn}, refreshing page (Attempt {refresh_attempt+1})...")
                        page.reload()
                        page.wait_for_selector('input[placeholder="Perguruan Tinggi"]', timeout=60000)
                        pt_input = page.locator('input[placeholder="Perguruan Tinggi"]')
                        pt_input.fill('')
                        pt_input.type(search_query, delay=50)
                
                if not success:
                    print(f"  Gave up on {ptn} after refreshes.")
                    continue

                time.sleep(1) # Extra stability

                empty_msg = page.query_selector('td.dataTables_empty')
                if empty_msg:
                    clean_name = search_query.split('(')[0].strip()
                    if clean_name != search_query:
                        pt_input.fill('')
                        pt_input.type(clean_name, delay=50)
                        try:
                            page.wait_for_selector('div.dataTables_processing', state='hidden', timeout=20000)
                        except:
                            pass
                        empty_msg = page.query_selector('td.dataTables_empty')

                if empty_msg:
                    short_terms = search_query.split()
                    short_name = " ".join(short_terms[:3]) if len(short_terms) > 3 else search_query
                    print(f"Retrying with: {short_name}")
                    pt_input.fill('')
                    pt_input.type(short_name, delay=50)
                    try:
                        page.wait_for_selector('div.dataTables_processing', state='hidden', timeout=20000)
                    except:
                        pass
                    empty_msg = page.query_selector('td.dataTables_empty')
                
                if empty_msg:
                    msg_text = empty_msg.inner_text().lower()
                    if 'no data available' in msg_text:
                        print(f"No prodi found for {ptn}")
                        with open(output_file, 'a', encoding='utf-8', newline='') as f:
                            writer = csv.DictWriter(f, fieldnames=headers)
                            writer.writerow({'Universitas': ptn, 'Program_Studi': 'NOT FOUND', 'Jenjang': '-', 'Wilayah': '-', 'No_SK': '-', 'Tahun_SK': '-', 'Peringkat': '-', 'Tanggal_Kedaluwarsa': '-', 'Status_Kadaluarsa': '-'})
                        continue

                has_next = True
                page_num = 1
                while has_next:
                    rows_locator = page.locator('table#table tbody tr:not(.child)')
                    count = rows_locator.count()
                    print(f"  Page {page_num}, Rows: {count}")
                    
                    for i in range(count):
                        try:
                            row = page.locator('table#table tbody tr:not(.child)').nth(i)
                            cols = row.locator('td')
                            if cols.count() < 6: continue
                            
                            univ_text = cols.nth(0).inner_text().strip()
                            if univ_text == 'No data available in table': continue
                            
                            # Matching check
                            univ_lower = univ_text.lower()
                            search_terms = search_query.lower().split()
                            # Allow matching if all significant terms of search query are in univ_text
                            # or if original ptn name is in univ_text
                            if not (all(term in univ_lower for term in search_terms if len(term) > 2) or ptn.lower() in univ_lower):
                                continue

                            res = {
                                'Universitas': univ_text,
                                'Program_Studi': cols.nth(1).inner_text().strip(),
                                'Jenjang': cols.nth(2).inner_text().strip(),
                                'Wilayah': cols.nth(3).inner_text().strip(),
                                'No_SK': cols.nth(4).inner_text().strip(),
                                'Tahun_SK': cols.nth(5).inner_text().strip(),
                                'Peringkat': '-',
                                'Tanggal_Kedaluwarsa': '-',
                                'Status_Kadaluarsa': '-'
                            }
                            
                            # Click PT name to expand
                            cols.nth(0).click(force=True)
                            time.sleep(2.5) # Wait for expansion
                            
                            child_row = page.locator('tr.child')
                            if child_row.count() > 0:
                                child_text = child_row.last.inner_text()
                                for line in child_text.split('\n'):
                                    if 'Peringkat:' in line:
                                        res['Peringkat'] = line.split('Peringkat:')[-1].strip()
                                    if 'Tanggal Kedaluwarsa:' in line:
                                        res['Tanggal_Kedaluwarsa'] = line.split('Tanggal Kedaluwarsa:')[-1].strip()
                                    if 'Status Kedaluwarsa:' in line:
                                        res['Status_Kadaluarsa'] = line.split('Status Kedaluwarsa:')[-1].strip()
                                
                                # Close
                                cols.nth(0).click(force=True)
                                time.sleep(0.5)
                            
                            with open(output_file, 'a', encoding='utf-8', newline='') as f:
                                writer = csv.DictWriter(f, fieldnames=headers)
                                writer.writerow(res)
                                
                        except Exception as row_error:
                            print(f"    Error in row {i} for {ptn}: {row_error}")

                    # Next button
                    next_li = page.locator('li#table_next')
                    if next_li.count() > 0:
                        class_attr = next_li.get_attribute('class') or ""
                        if 'disabled' in class_attr:
                            has_next = False
                        else:
                            try:
                                next_li.locator('a').click(timeout=15000)
                                time.sleep(10) 
                                page_num += 1
                            except Exception as nav_error:
                                print(f"    Nav error: {nav_error}")
                                has_next = False
                    else:
                        has_next = False
                        
            except Exception as e:
                print(f"Error for {ptn}: {e}")
                
        browser.close()
        print("Scraping finished.")

if __name__ == "__main__":
    scrape_prodi()
