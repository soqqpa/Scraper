import csv
import os

def clean_csv(filename, expected_cols):
    if not os.path.exists(filename):
        return
        
    cleaned_rows = []
    seen_ptns = set()
    
    with open(filename, 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        header = next(reader, None)
        if not header: return
        
        for row in reader:
            if len(row) == expected_cols:
                # Basic validation: ensure no weird truncation artifacts
                if any(col.startswith('ul,') or col.startswith('PTAN') for col in row):
                    continue
                # Keep it
                cleaned_rows.append(row)
            else:
                # Try to fix truncated/merged lines by just skipping them if they are broken
                # Or if it's clearly a merged line like: PTN, NOT FOUND, -, -, -, -, DATA...
                # We just skip broken lines for safety.
                pass

    with open(filename, 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(cleaned_rows)
    print(f"Cleaned {filename}")

if __name__ == "__main__":
    clean_csv('ptn_accreditation_banpt.csv', 6)
    clean_csv('prodi_accreditation_banpt.csv', 9)
