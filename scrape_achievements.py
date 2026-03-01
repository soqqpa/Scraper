import json
import csv
import time
from scrapling import Fetcher

def scrape_school_achievements(education_level='SMA', total_pages=5):
    """
    Scrapes school achievement data from SIMT API using Scrapling.
    
    Args:
        education_level (str): 'SD', 'SMP', 'SMA', 'SMK', etc.
        total_pages (int): Number of pages to scrape.
    """
    base_url = "https://simt.kemendikdasmen.go.id/api/leaderboard-jenjang-pendidikan"
    all_data = []
    
    print(f"Starting scrape for {education_level}...")
    
    for page in range(1, total_pages + 1):
        params = {
            'page': page,
            'per_page': 20,
            'jenjang_pendidikan': education_level
        }
        
        print(f"Fetching page {page}...")
        
        try:
            # Using Scrapling's Fetcher to simulate a browser request
            fetcher = Fetcher(base_url)
            response = fetcher.get(params=params)
            
            if response.status == 200:
                # Scrapling response handles content automatically
                data = response.json()
                
                if 'result' in data and 'list' in data['result']:
                    schools = data['result']['list']
                    if not schools:
                        print("No more data found.")
                        break
                        
                    for school in schools:
                        all_data.append({
                            'No': len(all_data) + 1,
                            'NPSN': school.get('npsn'),
                            'Nama Sekolah': school.get('name'),
                            'Jumlah Prestasi': school.get('score'),
                            'Jenjang': education_level
                        })
                else:
                    print(f"Unexpected data format on page {page}")
                    break
            else:
                print(f"Failed to fetch page {page}. Status: {response.status}")
                break
                
        except Exception as e:
            print(f"Error on page {page}: {e}")
            break
            
        # Polite delay
        time.sleep(1)

    # Save to CSV
    filename = f"school_achievements_{education_level.lower()}.csv"
    if all_data:
        keys = all_data[0].keys()
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            dict_writer = csv.DictWriter(f, fieldnames=keys)
            dict_writer.writeheader()
            dict_writer.writerows(all_data)
        print(f"Successfully saved {len(all_data)} schools to {filename}")
    else:
        print("No data collected.")

if __name__ == "__main__":
    # Example: Scrape top 5 pages of SMA achievements
    # You can change 'SMA' to 'SMP' or 'SD' as needed
    scrape_school_achievements(education_level='SMA', total_pages=5)
