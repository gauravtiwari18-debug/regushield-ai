import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
import asyncio
import json
import os
import requests
import feedparser
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright
from datetime import datetime

DATA_FILE = 'data/regulatory_db.json'

INDIAN_FEEDS = {
    'RBI': 'https://rbi.org.in/Scripts/RSS/PressReleases.aspx',
    'SEBI': 'https://www.sebi.gov.in/sebiweb/home/RSS.do',
    'MeitY': 'https://www.meity.gov.in/writereaddata/files/rss.xml',
    'MCA': 'https://www.mca.gov.in/content/mca/global/en/rss-feed.html',
    'CBIC': 'https://www.cbic.gov.in/resources//htdocs-cbec/press-release/press-release.xml',
}

DEFAULT_USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'

def get_headers():
    return {'User-Agent': DEFAULT_USER_AGENT}

def load_db():
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, 'r') as f:
            return json.load(f)
    except:
        return []

def save_db(db):
    os.makedirs('data', exist_ok=True)
    db.sort(key=lambda x: x.get('date', '0000-00-00'), reverse=True)
    with open(DATA_FILE, 'w') as f:
        json.dump(db, f, indent=4)

def normalize_and_deduplicate(new_items):
    db = load_db()
    existing_urls = {item['url'] for item in db}
    today = datetime.now().strftime("%Y-%m-%d")
    scraped_at = datetime.now().isoformat()
    
    added_count = 0
    for item in new_items:
        if item['url'] not in existing_urls:
            item.setdefault('date', today)
            item.setdefault('scraped_at', scraped_at)
            db.append(item)
            existing_urls.add(item['url'])
            added_count += 1
            
    save_db(db)
    return {'total_records': len(db), 'added_count': added_count}

def scrape_indian_feeds():
    data = []
    today = datetime.now().strftime("%Y-%m-%d")
    scraped_at = datetime.now().isoformat()
    for authority, url in INDIAN_FEEDS.items():
        try:
            resp = requests.get(url, headers=get_headers(), verify=False, timeout=10)
            feed = feedparser.parse(resp.content)
            for entry in feed.entries[:5]:
                data.append({
                    'authority': authority,
                    'title': entry.title,
                    'url': entry.link,
                    'summary': entry.description if 'description' in entry else '',
                    'date': today,
                    'scraped_at': scraped_at
                })
        except Exception as e:
            print(f"Error scraping {authority}: {e}")
    return data

async def scrape_hacker_news():
    data = []
    today = datetime.now().strftime("%Y-%m-%d")
    scraped_at = datetime.now().isoformat()
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch()
            page = await browser.new_page()
            await page.goto("https://news.ycombinator.com/")
            items = await page.query_selector_all(".athing")
            for item in items[:5]:
                title_element = await item.query_selector(".titleline > a")
                if title_element:
                    data.append({
                        'authority': 'Tech',
                        'source': 'Hacker News',
                        'title': await title_element.inner_text(),
                        'url': await title_element.get_attribute('href'),
                        'summary': '',
                        'date': today,
                        'scraped_at': scraped_at
                    })
            await browser.close()
    except Exception as e:
        print(f"HN Scrape Error: {e}")
    return data

def scrape_techcrunch_rss():
    data = []
    today = datetime.now().strftime("%Y-%m-%d")
    scraped_at = datetime.now().isoformat()
    try:
        resp = requests.get('https://techcrunch.com/feed/', headers=get_headers(), verify=False, timeout=10)
        soup = BeautifulSoup(resp.content, 'xml')
        for item in soup.find_all('item')[:5]:
            data.append({
                'authority': 'Tech',
                'source': 'TechCrunch',
                'title': item.find('title').text,
                'url': item.find('link').text,
                'summary': item.find('description').text if item.find('description') else '',
                'date': today,
                'scraped_at': scraped_at
            })
    except Exception as e:
        print(f"TC Scrape Error: {e}")
    return data

async def run_full_sync():
    logs = [{'level': 'info', 'message': 'Sync started', 'timestamp': datetime.now().isoformat()}]
    indian_data = scrape_indian_feeds()
    hn_data = await scrape_hacker_news()
    tc_data = scrape_techcrunch_rss()
    
    all_new = indian_data + hn_data + tc_data
    result = normalize_and_deduplicate(all_new)
    logs.append({'level': 'success', 'message': f'Sync complete. Added {result["added_count"]} items.'})
    return {'logs': logs, 'stats': result}

async def scrape_news():
    indian_data = scrape_indian_feeds()
    hn_data = await scrape_hacker_news()
    tc_data = scrape_techcrunch_rss()
    all_data = indian_data + hn_data + tc_data
    normalize_and_deduplicate(all_data)
    return all_data
