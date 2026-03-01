import csv
import os

INPUT_FILE = "snbt_master_dataset.csv"
OUTPUT_FILE = "snbt_master_dataset_cleaned.csv"

def clean_data():
    if not os.path.exists(INPUT_FILE):
        print(f"Error: {INPUT_FILE} not found.")
        return

    print(f"Reading {INPUT_FILE}...")
    
    # Using a dictionary to store unique entries
    # Key: (Kode_Prodi, Year, Provinsi)
    # Value: The row with the most complete data
    cleaned_rows = {}

    with open(INPUT_FILE, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        
        for row in reader:
            # Key components
            kode = row['Kode_Prodi']
            year = row['Year']
            prov = row['Provinsi']
            key = (kode, year, prov)
            
            # Numeric values for comparison
            try:
                peminat_prov = int(row['Peminat_Provinsi'].replace('.', '').replace(',', ''))
            except:
                peminat_prov = 0
                
            if key not in cleaned_rows:
                cleaned_rows[key] = row
            else:
                # If we already have this entry, compare which one is better
                # Rule: Prefer rows with non-zero Peminat_Provinsi
                # Rule: If both non-zero, the data is likely identical or one has better totals
                existing_row = cleaned_rows[key]
                try:
                    existing_peminat = int(existing_row['Peminat_Provinsi'].replace('.', '').replace(',', ''))
                except:
                    existing_peminat = 0
                
                if peminat_prov > existing_peminat:
                    cleaned_rows[key] = row
                elif peminat_prov == existing_peminat:
                    # If provincial data is the same, check if total_peminat is better
                    try:
                        total_new = int(row['Total_Peminat_Year'].replace('.', '').replace(',', ''))
                        total_ext = int(existing_row['Total_Peminat_Year'].replace('.', '').replace(',', ''))
                        if total_new > total_ext:
                            cleaned_rows[key] = row
                    except:
                        pass

    print(f"Cleaned {len(cleaned_rows)} unique prodi/year/province combinations.")
    
    # Sort for better readability
    sorted_rows = sorted(cleaned_rows.values(), key=lambda x: (x['Category'], x['PTN_Name'], x['Nama_Prodi'], x['Year'], x['Provinsi']))

    with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(sorted_rows)

    print(f"Clean data saved to {OUTPUT_FILE}")

if __name__ == "__main__":
    clean_data()
