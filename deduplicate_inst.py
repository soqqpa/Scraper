import csv
import os

def clean_and_deduplicate(filename):
    if not os.path.exists(filename):
        return
    
    with open(filename, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames
        rows = list(reader)
    
    # Prioritize entries that are not 'NOT FOUND'
    ptn_map = {}
    for row in rows:
        univ = row['Universitas'].upper().strip()
        status = row.get('BAN-PT_Name', '')
        
        if univ not in ptn_map:
            ptn_map[univ] = row
        else:
            # Overwrite if current is 'NOT FOUND' and new is not
            if ptn_map[univ].get('BAN-PT_Name') == 'NOT FOUND' and status != 'NOT FOUND':
                ptn_map[univ] = row
            # If both are valid, maybe keep the most recent or just stick with one
    
    # Also remove 'NOT FOUND' entries if we want to retry them
    final_rows = [row for row in ptn_map.values() if row.get('BAN-PT_Name') != 'NOT FOUND']
    
    with open(filename, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=headers, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(final_rows)
    print(f"Cleaned and deduplicated {filename}. Remaining: {len(final_rows)}")

def clean_and_deduplicate_prodi(filename):
    if not os.path.exists(filename):
        return
    
    with open(filename, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames
        rows = list(reader)
    
    prodi_map = {}
    for row in rows:
        key = (row['Universitas'].upper().strip(), 
               row['Program_Studi'].upper().strip(), 
               row['Jenjang'].upper().strip(),
               row['No_SK'].upper().strip())
        
        # Keep valid entries over NOT FOUND
        status = row.get('Program_Studi', '')
        if key not in prodi_map:
            prodi_map[key] = row
        else:
            if prodi_map[key].get('Program_Studi') == 'NOT FOUND' and status != 'NOT FOUND':
                prodi_map[key] = row

    final_rows = [row for row in prodi_map.values() if row.get('Program_Studi') != 'NOT FOUND']
    
    with open(filename, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=headers, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(final_rows)
    print(f"Cleaned and deduplicated {filename}. Remaining: {len(final_rows)}")

if __name__ == "__main__":
    clean_and_deduplicate('ptn_accreditation_banpt.csv')
    clean_and_deduplicate_prodi('prodi_accreditation_banpt.csv')
