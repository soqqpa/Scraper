# Setup and Run Guide for SNBT Scraper

The SNPMB website has security protection that prevents simple script access. To scrape it, you need to run a "Full Browser Automation" script using Python.

## 1. Install Python
Since Python was not found on your system, please install it:
1.  Download Python from the Microsoft Store or [python.org](https://www.python.org/downloads/).
2.  **Important:** During installation, check the box **"Add Python to PATH"**.

## 2. Install Dependencies
Open your terminal (PowerShell or Command Prompt) in this folder and run:
```powershell
pip install playwright
playwright install chromium
```

## 3. Run the Scraper
Run the script to start the browser and scrape the data:
```powershell
python scrape_snbt_browser.py
```

## What to Expect
- A Chromium browser window will open (controlled by the script).
- It will visit the SNPMB website and click through each university.
- The data will be saved to `snbt_data_full.csv` in this folder.
- **Note:** The process might take 10-20 minutes as it needs to visit 75+ universities politely.
