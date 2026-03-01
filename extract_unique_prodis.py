import csv

INPUT_FILE = "snbt_master_dataset.csv"
OUTPUT_FILE = "ptn_prodi_list.csv"

def extract():
    print(f"Reading {INPUT_FILE}...")
    unique_pairs = set()
    
    try:
        with open(INPUT_FILE, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                # Extract university and program names
                ptn = row.get('PTN_Name', '').strip()
                prodi = row.get('Nama_Prodi', '').strip()
                
                if ptn and prodi:
                    unique_pairs.add((ptn, prodi))
    except FileNotFoundError:
        print(f"Error: {INPUT_FILE} not found.")
        return
    except Exception as e:
        print(f"An error occurred: {e}")
        return

    print(f"Found {len(unique_pairs)} unique university-program pairs.")
    
    # Sort by university, then by program
    sorted_pairs = sorted(list(unique_pairs))

    print(f"Writing to {OUTPUT_FILE}...")
    with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['Universitas', 'Jurusan'])
        for ptn, prodi in sorted_pairs:
            writer.writerow([ptn, prodi])

    print("Extraction complete!")

if __name__ == "__main__":
    extract()
