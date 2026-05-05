"""
Step 1: Scrape tech company data from Wikipedia
"""

import requests
from bs4 import BeautifulSoup
import json
import os
from typing import List, Dict

# Tech companies to scrape from Wikipedia
TECH_COMPANIES = [
    "Apple_Inc.",
    "Microsoft",
    "Google",
    "Amazon_(company)",
    "Meta_Platforms",
    "IBM",
    "Intel",
    "Nvidia",
    "Tesla_Inc.",
    "Netflix",
    "Adobe_Inc.",
    "Salesforce",
    "Oracle_Corporation",
    "Cisco_Systems",
    "Qualcomm",
    "AMD",
    "ASML_Holding",
    "Samsung_Electronics",
    "TSMC",
    "Broadcom"
]

def scrape_wikipedia_article(company_name: str) -> Dict[str, str]:
    """Scrape article content from Wikipedia"""
    try:
        url = f"https://en.wikipedia.org/wiki/{company_name}"
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Extract title
        title = soup.find('h1', class_='firstHeading')
        title = title.text if title else company_name
        
        # Extract main content paragraphs
        content_div = soup.find('div', {'id': 'mw-content-text'})
        paragraphs = []
        
        if content_div:
            for p in content_div.find_all('p')[:10]:  # First 10 paragraphs
                text = p.get_text(strip=True)
                if len(text) > 50:  # Only meaningful paragraphs
                    paragraphs.append(text)
        
        content = '\n'.join(paragraphs)
        
        return {
            'title': title,
            'url': url,
            'content': content,
            'source': 'Wikipedia'
        }
    except Exception as e:
        print(f"Error scraping {company_name}: {e}")
        return None

def scrape_all_companies() -> List[Dict]:
    """Scrape all tech companies"""
    companies_data = []
    
    print(f"Scraping {len(TECH_COMPANIES)} tech company Wikipedia articles...")
    for i, company in enumerate(TECH_COMPANIES, 1):
        print(f"[{i}/{len(TECH_COMPANIES)}] Scraping {company}...")
        data = scrape_wikipedia_article(company)
        if data:
            companies_data.append(data)
    
    return companies_data

def save_scraped_data(data: List[Dict], output_path: str = "data/raw_companies.json"):
    """Save scraped data to JSON file"""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"✓ Saved {len(data)} companies to {output_path}")
    return output_path

def main():
    """Main scraping function"""
    print("=" * 60)
    print("STEP 1: SCRAPE TECH COMPANY DATA")
    print("=" * 60)
    
    # Check if data already exists
    if os.path.exists("data/raw_companies.json"):
        print("Data already scraped. Loading from file...")
        with open("data/raw_companies.json", 'r', encoding='utf-8') as f:
            companies_data = json.load(f)
        print(f"✓ Loaded {len(companies_data)} companies from file")
    else:
        companies_data = scrape_all_companies()
        save_scraped_data(companies_data)
    
    # Print summary
    print("\nSummary:")
    for company in companies_data:
        content_preview = company['content'][:100] + "..."
        print(f"- {company['title']}: {len(company['content'])} characters")
    
    return companies_data

if __name__ == "__main__":
    main()
