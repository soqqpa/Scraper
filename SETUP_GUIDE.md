# SNBT Data Scraper - Setup Guide

Complete guide to set up and run the SNBT data scraper on any Windows computer.

---

## 📋 Prerequisites

- Windows 10/11
- Internet connection
- Administrator access (for installations)

---

## 🔧 Step 1: Install Python 3.12

### Option A: Automated Installation (Recommended)

1. Download Python 3.12 installer:
   - Go to: https://www.python.org/downloads/
   - Download **Python 3.12.x** (latest 3.12 version)

2. Run the installer:
   - ✅ **CHECK** "Add Python to PATH" (IMPORTANT!)
   - Click "Install Now"
   - Wait for installation to complete

### Option B: Manual PATH Setup (if you forgot to check the box)

1. Open PowerShell as Administrator
2. Run:
```powershell
$pythonPath = "C:\Users\$env:USERNAME\AppData\Local\Programs\Python\Python312"
[Environment]::SetEnvironmentVariable("Path", $env:Path + ";$pythonPath;$pythonPath\Scripts", [EnvironmentVariableTarget]::User)
```

### Verify Installation

Open PowerShell and run:
```powershell
python --version
```

Should output: `Python 3.12.x`

---

## 📦 Step 2: Install Playwright

### Install Playwright Library

Open PowerShell and run:
```powershell
pip install playwright
```

### Install Playwright Browsers

After pip installation completes, run:
```powershell
playwright install chromium
```

This will download the Chromium browser for automation.

---

## 📂 Step 3: Copy Scraper Files

Copy these files to your new computer:

### Required Files:
```
Scraper/
├── scrape_snbt_browser.py          # Main scraper for basic data
├── scrape_prodi_provincial.py      # Provincial data scraper
└── SETUP_GUIDE.md                  # This file
```

### Optional Files (if you want to inspect/test):
```
├── inspect_provincial_table.py
├── test_prodi_direct.py
└── inspect_prodi_detail.py
```

---

## 🚀 Step 4: Run the Scrapers

### Phase 1: Scrape Basic Program Data

This scrapes all 4,010 study programs with basic info (name, capacity, applicants).

```powershell
cd path\to\Scraper
python scrape_snbt_browser.py
```

**Output:** `snbt_data_full.csv`

**Duration:** ~2-3 hours (with politeness delays)

**What you'll see:**
```
Launching browser...
Navigating to SNPMB website...
Found 85 PTN links
[1/85] Processing UNIVERSITAS SYIAH KUALA...
  Found 37 study programs
[2/85] Processing UNIVERSITAS SUMATERA UTARA...
...
```

---

### Phase 2: Scrape Provincial Data

This scrapes provincial applicant breakdown for each program.

**Prerequisites:** `snbt_data_full.csv` must exist (from Phase 1)

```powershell
python scrape_prodi_provincial.py
```

**Output:** `snbt_prodi_provincial_data.csv`

**Duration:** ~1-2 hours

**What you'll see:**
```
Reading snbt_data_full.csv...
Loaded 4010 study programs
Launching browser...
[1/4010] PENDIDIKAN DOKTER HEWAN (11111001)...
  Found 22 provinces
[2/4010] TEKNIK SIPIL (11111002)...
  Found 15 provinces
...
```

---

## 📊 Output Files

### `snbt_data_full.csv`
Contains basic program information:

| Column | Description |
|--------|-------------|
| PTN_ID | University ID |
| PTN_Name | University Name |
| Kode_Prodi | Program Code |
| Nama_Prodi | Program Name |
| Jenjang | Degree Level (Sarjana/Diploma) |
| Daya_Tampung_2026 | Capacity 2026 |
| Peminat_2025 | Applicants 2025 |

**Total rows:** ~4,010 programs

---

### `snbt_prodi_provincial_data.csv`
Contains provincial applicant breakdown:

| Column | Description |
|--------|-------------|
| PTN_ID | University ID |
| PTN_Name | University Name |
| Kode_Prodi | Program Code |
| Nama_Prodi | Program Name |
| Provinsi | Province/Region Name |
| Jumlah_Peminat | Number of Applicants |

**Total rows:** ~40,000-50,000 (varies by program)

---

## ⚙️ Configuration & Customization

### Adjust Scraping Speed

Edit the delay in the Python files:

**In `scrape_snbt_browser.py`:**
```python
# Line ~60
await asyncio.sleep(random.uniform(1, 3))  # Change to (0.5, 1.5) for faster
```

**In `scrape_prodi_provincial.py`:**
```python
# Line ~95
await asyncio.sleep(random.uniform(1, 2))  # Change to (0.5, 1) for faster
```

⚠️ **Warning:** Faster scraping may trigger rate limits!

---

### Run in Headless Mode (No Browser Window)

**In `scrape_snbt_browser.py`:**
```python
# Line ~15
browser = await p.chromium.launch(headless=True)  # Change False to True
```

**In `scrape_prodi_provincial.py`:**
```python
# Line ~18
browser = await p.chromium.launch(headless=True)  # Change False to True
```

---

## 🛠️ Troubleshooting

### Issue: "python is not recognized"

**Solution:** Python not in PATH. Reinstall Python with "Add to PATH" checked.

---

### Issue: "playwright: command not found"

**Solution:** Run:
```powershell
pip install playwright
playwright install chromium
```

---

### Issue: Browser doesn't launch

**Solution:** Reinstall Playwright browsers:
```powershell
playwright install --force chromium
```

---

### Issue: "No such file or directory: snbt_data_full.csv"

**Solution:** Run Phase 1 (`scrape_snbt_browser.py`) first before Phase 2.

---

### Issue: Scraper hangs or freezes

**Solution:** 
1. Press `Ctrl+C` to stop
2. Delete incomplete CSV file
3. Restart the scraper

---

### Issue: "Access Denied" or 429 errors

**Solution:** 
1. Increase delays in the code (see Configuration section)
2. Wait a few minutes before retrying
3. Check if the website is accessible in your browser

---

## 📝 Notes

### Data Freshness
- Data is scraped from: https://sidata-ptn-snpmb.bppp.kemdikbud.go.id/
- Data reflects SNBT 2026 capacity and 2025 applicant numbers
- Re-run scrapers periodically for updated data

### Politeness
- Scrapers include random delays (1-3 seconds) between requests
- This prevents overwhelming the server
- Total runtime: 3-5 hours for complete dataset

### Browser Visibility
- Scrapers run with visible browser by default (`headless=False`)
- You can watch progress in real-time
- Switch to headless mode for background operation

### Data Accuracy
- Provincial data may include "Luar Negeri" (Foreign countries)
- Some programs may have 0 applicants from certain provinces
- Data is extracted directly from official SNPMB website

---

## 🎯 Quick Start Checklist

- [ ] Install Python 3.12 (with PATH)
- [ ] Install Playwright: `pip install playwright`
- [ ] Install Chromium: `playwright install chromium`
- [ ] Copy scraper files to your computer
- [ ] Run Phase 1: `python scrape_snbt_browser.py`
- [ ] Wait for completion (~2-3 hours)
- [ ] Run Phase 2: `python scrape_prodi_provincial.py`
- [ ] Wait for completion (~1-2 hours)
- [ ] Open CSV files in Excel/Google Sheets

---

## 📞 Need Help?

If you encounter issues:
1. Check the Troubleshooting section above
2. Verify all prerequisites are installed
3. Make sure you have internet connection
4. Try running in Administrator mode

---

**Happy Scraping! 🚀**
