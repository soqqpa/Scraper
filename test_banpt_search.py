from playwright.sync_api import sync_playwright
import time

def test_search(search_term):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()
        print(f"Testing search for: {search_term}")
        try:
            page.goto("https://www.banpt.or.id/direktori/institusi/pencarian_institusi.php", timeout=60000)
            page.wait_for_selector('input[placeholder="Perguruan Tinggi"]', timeout=30000)
            search_input = page.locator('input[placeholder="Perguruan Tinggi"]')
            search_input.fill(search_term)
            time.sleep(5) # Wait for animation
            
            rows = page.query_selector_all('table#table tbody tr')
            print(f"Found {len(rows)} rows")
            for row in rows:
                print(f"Row content: {row.inner_text().strip()}")
                
            page.screenshot(path="test_search_result.png")
            print("Screenshot saved to test_search_result.png")
        except Exception as e:
            print(f"Error: {e}")
        finally:
            browser.close()

if __name__ == "__main__":
    test_search("POLITEKNIK NEGERI BENGKALIS")
