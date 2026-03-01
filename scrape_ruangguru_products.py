"""
Ruangguru Product & Feature Scraper
Scrapes all products and their features from Ruangguru's website
"""

import asyncio
from playwright.async_api import async_playwright
import csv
import json
from datetime import datetime

# Product URLs to scrape
PRODUCT_URLS = {
    # Main products
    'ruangbelajar': 'https://www.ruangguru.com/ruangbelajar',
    'brain_academy_center': 'https://www.brainacademy.id',
    'brain_academy_online': 'https://kelas.brainacademy.id',
    'roboguru': 'https://roboguru.ruangguru.com',
    'roboguru_plus': 'https://www.ruangguru.com/roboguruplus',
    'english_academy': 'https://www.english-academy.id',
    'ruangguru_privat': 'https://www.ruangguru.com/privat',
    'utbk_center': 'https://www.ruangguru.com/utbk-snbt',
    'tryout': 'https://www.ruangguru.com/ruanguji',
    
    # Kids products
    'dafa_lulu': 'https://www.ruangguru.com/dafa-lulu',
    'ruangguru_for_kids': 'https://www.ruangguru.com/for-kids',
    'alta_school': 'https://www.altaschool.id',
    'kalananti': 'https://www.kalananti.id',
    'math_champs': 'https://www.ruangguru.com/mathchamps',
    
    # Other products
    'schoters': 'https://www.schoters.com/id',
    'skill_academy': 'https://skillacademy.com',
    'ruangkerja': 'https://www.ruangkerja.id',
    'tka': 'https://www.ruangguru.com/tka',
}

async def extract_page_features(page, url, product_name):
    """Extract features from a product page"""
    print(f"\n[{product_name}] Navigating to {url}...")
    
    try:
        await page.goto(url, wait_until='load', timeout=60000)
        await asyncio.sleep(3)
        
        # Extract all text content
        content = await page.evaluate('''() => {
            const data = {
                title: document.title,
                headings: [],
                features: [],
                bullets: [],
                descriptions: []
            };
            
            // Get all headings
            const headings = document.querySelectorAll('h1, h2, h3, h4');
            headings.forEach(h => {
                const text = h.innerText.trim();
                if (text && text.length < 200) {
                    data.headings.push({
                        level: h.tagName,
                        text: text
                    });
                }
            });
            
            // Get all list items (features often in lists)
            const lists = document.querySelectorAll('ul li, ol li');
            lists.forEach(li => {
                const text = li.innerText.trim();
                if (text && text.length < 300 && !text.includes('\\n\\n')) {
                    data.bullets.push(text);
                }
            });
            
            // Get paragraphs that might describe features
            const paragraphs = document.querySelectorAll('p');
            paragraphs.forEach(p => {
                const text = p.innerText.trim();
                if (text && text.length > 20 && text.length < 500) {
                    data.descriptions.push(text);
                }
            });
            
            // Look for common feature keywords
            const featureKeywords = ['fitur', 'feature', 'fasilitas', 'benefit', 'keunggulan', 
                                    'kelebihan', 'tersedia', 'includes', 'mendapatkan'];
            const allText = document.body.innerText.toLowerCase();
            
            // Find sections with feature keywords
            const sections = document.querySelectorAll('section, div[class*="feature"], div[class*="benefit"]');
            sections.forEach(section => {
                const sectionText = section.innerText.toLowerCase();
                const hasKeyword = featureKeywords.some(kw => sectionText.includes(kw));
                
                if (hasKeyword) {
                    const items = section.querySelectorAll('li, p, div[class*="item"]');
                    items.forEach(item => {
                        const text = item.innerText.trim();
                        if (text && text.length > 10 && text.length < 300) {
                            data.features.push(text);
                        }
                    });
                }
            });
            
            return data;
        }''')
        
        print(f"  [OK] Extracted {len(content['headings'])} headings, {len(content['features'])} features, {len(content['bullets'])} bullets")
        
        return {
            'product_name': product_name,
            'url': url,
            'title': content['title'],
            'headings': content['headings'],
            'features': content['features'],
            'bullets': content['bullets'],
            'descriptions': content['descriptions'][:10],  # Limit descriptions
            'scraped_at': datetime.now().isoformat()
        }
        
    except Exception as e:
        print(f"  [ERROR] Error scraping {product_name}: {str(e)[:100]}")
        return {
            'product_name': product_name,
            'url': url,
            'error': str(e),
            'scraped_at': datetime.now().isoformat()
        }

async def main():
    print("=" * 80)
    print("RUANGGURU PRODUCT & FEATURE SCRAPER")
    print("=" * 80)
    print(f"\nTotal products to scrape: {len(PRODUCT_URLS)}")
    
    all_products = []
    
    async with async_playwright() as p:
        print("\nLaunching browser...")
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()
        
        for idx, (product_name, url) in enumerate(PRODUCT_URLS.items(), 1):
            print(f"\n[{idx}/{len(PRODUCT_URLS)}] Processing: {product_name}")
            
            product_data = await extract_page_features(page, url, product_name)
            all_products.append(product_data)
            
            # Politeness delay
            await asyncio.sleep(2)
        
        await browser.close()
    
    # Save to JSON (detailed data)
    json_file = 'ruangguru_products_detailed.json'
    with open(json_file, 'w', encoding='utf-8') as f:
        json.dump(all_products, f, ensure_ascii=False, indent=2)
    print(f"\n[OK] Saved detailed data to {json_file}")
    
    # Save to CSV (summary)
    csv_file = 'ruangguru_products_summary.csv'
    with open(csv_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['Product Name', 'URL', 'Title', 'Feature Count', 'Bullet Count', 'Key Features'])
        
        for product in all_products:
            if 'error' not in product:
                # Get top 5 features/bullets
                all_features = product['features'] + product['bullets']
                top_features = ' | '.join(all_features[:5]) if all_features else 'N/A'
                
                writer.writerow([
                    product['product_name'],
                    product['url'],
                    product['title'],
                    len(product['features']),
                    len(product['bullets']),
                    top_features
                ])
            else:
                writer.writerow([
                    product['product_name'],
                    product['url'],
                    'ERROR',
                    0,
                    0,
                    product['error']
                ])
    
    print(f"[OK] Saved summary to {csv_file}")
    
    # Create a readable markdown report
    md_file = 'ruangguru_products_report.md'
    with open(md_file, 'w', encoding='utf-8') as f:
        f.write("# Ruangguru Products & Features Report\n\n")
        f.write(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write(f"**Total Products:** {len(all_products)}\n\n")
        f.write("---\n\n")
        
        for product in all_products:
            if 'error' in product:
                f.write(f"## {product['product_name']}\n\n")
                f.write(f"**URL:** {product['url']}\n\n")
                f.write(f"**Status:** ❌ Error - {product['error']}\n\n")
                f.write("---\n\n")
                continue
            
            f.write(f"## {product['product_name']}\n\n")
            f.write(f"**URL:** {product['url']}\n\n")
            f.write(f"**Page Title:** {product['title']}\n\n")
            
            # Main headings
            if product['headings']:
                f.write("### Main Sections\n\n")
                for heading in product['headings'][:10]:
                    f.write(f"- **{heading['level']}:** {heading['text']}\n")
                f.write("\n")
            
            # Features
            if product['features']:
                f.write("### Features\n\n")
                for feature in product['features'][:15]:
                    f.write(f"- {feature}\n")
                f.write("\n")
            
            # Bullets
            if product['bullets']:
                f.write("### Key Points\n\n")
                for bullet in product['bullets'][:15]:
                    f.write(f"- {bullet}\n")
                f.write("\n")
            
            f.write("---\n\n")
    
    print(f"[OK] Saved readable report to {md_file}")
    
    print("\n" + "=" * 80)
    print("SCRAPING COMPLETE!")
    print("=" * 80)
    print(f"\nGenerated files:")
    print(f"  1. {json_file} - Detailed JSON data")
    print(f"  2. {csv_file} - Summary CSV")
    print(f"  3. {md_file} - Readable markdown report")
    print("\nYou can now review these files to see all Ruangguru products and features!")

if __name__ == '__main__':
    asyncio.run(main())
