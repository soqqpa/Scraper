import csv

def extract_unique_ptns():
    print("Reading snbt_master_dataset.csv...")
    unique_ptns = {}
    
    with open('snbt_master_dataset.csv', 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            ptn_id = row['PTN_ID']
            ptn_name = row['PTN_Name']
            if ptn_id not in unique_ptns:
                unique_ptns[ptn_id] = ptn_name
                
    print(f"Found {len(unique_ptns)} unique PTNs.")
    
    # Sort by PTN_ID
    sorted_ptns = sorted(unique_ptns.items(), key=lambda x: int(x[0]))
    
    with open('snbt_ptn_list_complete.csv', 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['PTN_ID', 'PTN_Name'])
        for ptn_id, ptn_name in sorted_ptns:
            writer.writerow([ptn_id, ptn_name])
            
    print("Saved complete list to snbt_ptn_list_complete.csv")
    
if __name__ == "__main__":
    extract_unique_ptns()
