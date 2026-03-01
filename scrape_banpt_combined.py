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

def expand_acronym(ptn):
    up_ptn = ptn.upper().strip()
    if 'BJ. HABIBIE' in up_ptn or 'BJ HABIBIE' in up_ptn:
        return 'INSTITUT TEKNOLOGI BACHARUDDIN JUSUF HABIBIE'
    if 'UPN "VETERAN"' in up_ptn or 'UPN VETERAN' in up_ptn:
        # Keep the suffix (Jakarta, Jawa Timur, Yogyakarta)
        return up_ptn.replace('UPN "VETERAN"', 'UNIVERSITAS PEMBANGUNAN NASIONAL VETERAN').replace('UPN VETERAN', 'UNIVERSITAS PEMBANGUNAN NASIONAL VETERAN')
    if up_ptn.startswith('UIN ') or ' UIN ' in up_ptn:
        return up_ptn.replace('UIN ', 'UNIVERSITAS ISLAM NEGERI ')
    if up_ptn.startswith('ISI ') or ' ISI ' in up_ptn:
        return up_ptn.replace('ISI ', 'INSTITUT SENI INDONESIA ')
    if up_ptn.startswith('ISBI ') or ' ISBI ' in up_ptn:
        return up_ptn.replace('ISBI ', 'INSTITUT SENI BUDAYA INDONESIA ')
    return ptn

def wait_for_loading(page, ptn, search_query):
    # Wait for processing indicator to appear (short timeout)
    try:
        page.wait_for_selector('div.dataTables_processing', state='visible', timeout=5000)
    except:
        pass # Might be fast or site is slow to show it
    
    # Wait for processing to disappear
    try:
        page.wait_for_selector('div.dataTables_processing', state='hidden', timeout=40000)
        time.sleep(3) # Heavy safety margin for DataTables reconciliation
        return True
    except:
        print(f"  Timeout waiting for results for {ptn}")
        return False

def scrape_combined():
    ptns = get_unique_ptns('ptn_prodi_list.csv')
    inst_file = 'ptn_accreditation_banpt.csv'
    prodi_file = 'prodi_accreditation_banpt.csv'
    prodi_headers = ['Universitas', 'Program_Studi', 'Jenjang', 'Wilayah', 'No_SK', 'Tahun_SK', 'Peringkat', 'Tanggal_Kedaluwarsa', 'Status_Kadaluarsa']
    inst_headers = ['Universitas', 'BAN-PT_Name', 'Peringkat', 'No_SK', 'Tahun_SK', 'Wilayah']

    # Phase 0: Build done sets once
    done_ptns_inst = set()
    if os.path.exists(inst_file):
        with open(inst_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                u = row.get('Universitas')
                banpt_name = row.get('BAN-PT_Name', '')
                if u and banpt_name != 'NOT FOUND' and banpt_name != '' and banpt_name != '-':
                    done_ptns_inst.add(u.upper().strip())

    done_ptns_prodi = set()
    if os.path.exists(prodi_file):
        with open(prodi_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                u = row.get('Universitas')
                p = row.get('Program_Studi')
                if u and p and p != 'NOT FOUND' and p != '':
                    done_ptns_prodi.add(u.upper().strip())
    
    print(f"Resuming. Found {len(done_ptns_inst)} PTNs already processed for institution.")
    print(f"Resuming. Found {len(done_ptns_prodi)} PTNs already processed for prodi.")

    if not os.path.exists(inst_file):
        with open(inst_file, 'w', encoding='utf-8', newline='') as f:
            csv.DictWriter(f, fieldnames=inst_headers).writeheader()
    if not os.path.exists(prodi_file):
        with open(prodi_file, 'w', encoding='utf-8', newline='') as f:
            csv.DictWriter(f, fieldnames=prodi_headers).writeheader()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()
        page.set_default_timeout(120000)

        # Phase 1: All Institutions
        print("\n--- PHASE 1: SCRAPING ALL INSTITUTIONS ---")
        for ptn in ptns:
            ptn_upper = ptn.upper().strip()
            if ptn_upper in done_ptns_inst:
                continue

            search_query = expand_acronym(ptn)
            # Remove abbreviations in parentheses for cleaner search
            if '(' in search_query:
                search_query = search_query.split('(')[0].strip()

            print(f"\nProcessing Institusi: {ptn}")
            try:
                page.goto("https://www.banpt.or.id/direktori/institusi/pencarian_institusi.php", timeout=120000)
                page.wait_for_selector('input[placeholder="Perguruan Tinggi"]', timeout=30000)
                search_input = page.locator('input[placeholder="Perguruan Tinggi"]')
                
                # Trial 1: Expanded/Cleaned Query
                search_input.fill('')
                search_input.type(search_query, delay=50)
                
                found_inst = False
                if wait_for_loading(page, ptn, search_query):
                    rows = page.query_selector_all('table#table tbody tr')
                    for row in rows:
                        cols = row.query_selector_all('td')
                        if len(cols) >= 5:
                            name = cols[0].inner_text().strip()
                            if name == 'No data available in table': continue
                            
                            # Use terms from expanded query for matching, as original PTN might have acronyms
                            match_query = expand_acronym(ptn).upper().replace('(', ' ').replace(')', ' ')
                            match_terms = match_query.split()
                            name_upper = name.upper()
                            
                            # Check if all long terms (>3 chars) from expansion are in the result name
                            # Or if the original PTN terms (excluding acronyms) are in the name
                            clean_ptn_terms = [t for t in ptn.upper().split() if t not in ['UIN', 'ISI', 'ISBI']]
                            
                            if all(term in name_upper for term in match_terms if len(term) > 3) or \
                               (clean_ptn_terms and all(term in name_upper for term in clean_ptn_terms if len(term) > 2)):
                                inst_data = {
                                    'Universitas': ptn,
                                    'BAN-PT_Name': name,
                                    'Peringkat': cols[1].inner_text().strip(),
                                    'No_SK': cols[2].inner_text().strip(),
                                    'Tahun_SK': cols[3].inner_text().strip(),
                                    'Wilayah': cols[4].inner_text().strip()
                                }
                                with open(inst_file, 'a', encoding='utf-8', newline='') as f:
                                    csv.DictWriter(f, fieldnames=inst_headers).writerow(inst_data)
                                print(f"    Institusi Found: {name}")
                                found_inst = True
                                break

                # Trial 2: Short name (First 3 words) if trial 1 failed
                if not found_inst:
                    short_query = " ".join(search_query.split()[:3])
                    if short_query != search_query and len(search_query.split()) > 1:
                        print(f"    Retrying with shorter query: {short_query}")
                        search_input.fill('')
                        search_input.type(short_query, delay=50)
                        if wait_for_loading(page, ptn, short_query):
                            rows = page.query_selector_all('table#table tbody tr')
                            for row in rows:
                                cols = row.query_selector_all('td')
                                if len(cols) >= 5:
                                    name = cols[0].inner_text().strip()
                                    if name == 'No data available in table': continue
                                    ptn_terms = ptn.upper().replace('(', ' ').replace(')', ' ').split()
                                    name_upper = name.upper()
                                    match_query = expand_acronym(ptn).upper().replace('(', ' ').replace(')', ' ')
                                    match_terms = match_query.split()
                                    clean_ptn_terms = [t for t in ptn.upper().split() if t not in ['UIN', 'ISI', 'ISBI']]

                                    if all(term in name_upper for term in match_terms if len(term) > 3) or \
                                       (clean_ptn_terms and all(term in name_upper for term in clean_ptn_terms if len(term) > 2)):
                                        inst_data = {
                                            'Universitas': ptn,'BAN-PT_Name': name,
                                            'Peringkat': cols[1].inner_text().strip(),
                                            'No_SK': cols[2].inner_text().strip(),
                                            'Tahun_SK': cols[3].inner_text().strip(),
                                            'Wilayah': cols[4].inner_text().strip()
                                        }
                                        with open(inst_file, 'a', encoding='utf-8', newline='') as f:
                                            csv.DictWriter(f, fieldnames=inst_headers).writerow(inst_data)
                                        print(f"    Institusi Found (Retry): {name}")
                                        found_inst = True
                                        break

                if not found_inst:
                    print(f"    Institusi Not found/Not yet published: {ptn}")
                    with open(inst_file, 'a', encoding='utf-8', newline='') as f:
                        csv.DictWriter(f, fieldnames=inst_headers).writerow({'Universitas': ptn, 'BAN-PT_Name': 'NOT FOUND', 'Peringkat': '-', 'No_SK': '-', 'Tahun_SK': '-', 'Wilayah': '-'})
                
                time.sleep(1)
            except Exception as e:
                print(f"    Error scraping Institusi for {ptn}: {e}")

        # Phase 2: All Prodi
        print("\n--- PHASE 2: SCRAPING ALL PRODI ---")
        page.goto("https://www.banpt.or.id/direktori/prodi/pencarian_prodi.php", timeout=120000)
        
        for ptn in ptns:
            ptn_upper = ptn.upper().strip()
            if ptn_upper in done_ptns_prodi:
                continue

            search_query = expand_acronym(ptn)
            # Remove abbreviations in parentheses for cleaner search
            if '(' in search_query:
                search_query = search_query.split('(')[0].strip()

            print(f"\nProcessing Prodi: {ptn}")
            try:
                page.wait_for_selector('input[placeholder="Perguruan Tinggi"]', timeout=30000)
                pt_input = page.locator('input[placeholder="Perguruan Tinggi"]')
                pt_input.fill('')
                pt_input.type(search_query, delay=50)

                if not wait_for_loading(page, ptn, search_query):
                    print(f"    Gave up on prodi for {ptn}")
                    continue

                # NEW: Try to set entries to 100 to reduce pagination "page by page"
                try:
                    if page.locator('select[name="table_length"]').is_visible(timeout=2000):
                        page.locator('select[name="table_length"]').select_option('100')
                        wait_for_loading(page, ptn, search_query)
                except:
                    pass # Not available or failed, continue with default

                empty_msg = page.query_selector('td.dataTables_empty')
                if empty_msg and 'no data available' in empty_msg.inner_text().lower():
                    # Retry with short name if expanded failed
                    short_query = " ".join(search_query.split()[:3])
                    if short_query != search_query and len(search_query.split()) > 1:
                        print(f"    Retrying Prodi with shorter name: {short_query}")
                        pt_input.fill('')
                        pt_input.type(short_query, delay=50)
                        wait_for_loading(page, ptn, short_query)
                        empty_msg = page.query_selector('td.dataTables_empty')

                if empty_msg and 'no data available' in empty_msg.inner_text().lower():
                    print(f"    No prodi found for {ptn}")
                    with open(prodi_file, 'a', encoding='utf-8', newline='') as f:
                        csv.DictWriter(f, fieldnames=prodi_headers).writerow({'Universitas': ptn, 'Program_Studi': 'NOT FOUND', 'Jenjang': '-', 'Wilayah': '-', 'No_SK': '-', 'Tahun_SK': '-', 'Peringkat': '-', 'Tanggal_Kedaluwarsa': '-', 'Status_Kadaluarsa': '-'})
                    continue

                has_next = True
                while has_next:
                    rows_locator = page.locator('table#table tbody tr:not(.child)')
                    count = rows_locator.count()
                    for i in range(count):
                        try:
                            row = page.locator('table#table tbody tr:not(.child)').nth(i)
                            cols = row.locator('td')
                            if cols.count() < 6: continue
                            
                            univ_text = cols.nth(0).inner_text().strip()
                            if univ_text == 'No data available in table': continue
                            
                            univ_upper = univ_text.upper()
                            ptn_terms = ptn.upper().replace('(', ' ').replace(')', ' ').split()
                            
                            match = all(term in univ_upper for term in ptn_terms if len(term) > 2)
                            if not match: continue

                            res = {
                                'Universitas': univ_text,
                                'Program_Studi': cols.nth(1).inner_text().strip(),
                                'Jenjang': cols.nth(2).inner_text().strip(),
                                'Wilayah': cols.nth(3).inner_text().strip(),
                                'No_SK': cols.nth(4).inner_text().strip(),
                                'Tahun_SK': cols.nth(5).inner_text().strip(),
                                'Peringkat': '-', 'Tanggal_Kedaluwarsa': '-', 'Status_Kadaluarsa': '-'
                            }
                            
                            cols.nth(0).click(force=True)
                            time.sleep(2)
                            child_row = page.locator('tr.child')
                            if child_row.count() > 0:
                                child_text = child_row.last.inner_text()
                                for line in child_text.split('\n'):
                                    if 'Peringkat:' in line: res['Peringkat'] = line.split('Peringkat:')[-1].strip()
                                    if 'Tanggal Kedaluwarsa:' in line: res['Tanggal_Kedaluwarsa'] = line.split('Tanggal Kedaluwarsa:')[-1].strip()
                                    if 'Status Kedaluwarsa:' in line: res['Status_Kadaluarsa'] = line.split('Status Kedaluwarsa:')[-1].strip()
                                cols.nth(0).click(force=True)
                                time.sleep(0.5)
                            
                            with open(prodi_file, 'a', encoding='utf-8', newline='') as f:
                                csv.DictWriter(f, fieldnames=prodi_headers).writerow(res)
                        except: pass

                    next_li = page.locator('li#table_next')
                    if next_li.count() > 0 and 'disabled' not in (next_li.get_attribute('class') or ""):
                        next_li.locator('a').click()
                        time.sleep(6)
                    else: has_next = False
            except Exception as e:
                print(f"    Error scraping Prodi for {ptn}: {e}")

        browser.close()
    print("Scraping finished.")

if __name__ == "__main__":
    scrape_combined()
