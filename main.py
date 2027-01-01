import asyncio
import os
import webbrowser
from scraper import run_full_sync, load_db
from summarizer import summarize_news
from emailer import send_email

async def main():
    print("Starting full regulatory sync...")
    sync_results = await run_full_sync()
    
    db = load_db()
    articles = sorted(db, key=lambda x: x.get('date', '0000-00-00'), reverse=True)[:15]
    
    print("Summarizing content...")
    summarize_news(articles)
    
    print("Sending/Saving briefing...")
    with open("briefing.html", "r", encoding="utf-8") as f:
        summary_html = f.read()
    
    send_email(summary_html, is_already_html=True)
    
    path = os.path.abspath("briefing.html")
    webbrowser.open(f"file://{path}")
    print("Done. Briefing opened in browser.")

if __name__ == "__main__":
    asyncio.run(main())
