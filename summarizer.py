import os
import json
import re
from datetime import datetime
from openai import OpenAI
from scraper import load_db

def get_client():
    return OpenAI(
        base_url=os.getenv('FREE_LLM_API_BASE_URL', 'http://127.0.0.1:31415/v1'),
        api_key=os.getenv('FREE_LLM_API_KEY', 'dummy')
    )

def get_relevant_records(query: str, db_records: list, top_k: int = 10) -> list:
    query_lower = query.lower()
    query_terms = set(re.findall(r'\w+', query_lower))
    
    scored_records = []
    for record in db_records:
        searchable_text = ' '.join([
            record.get('title', ''),
            record.get('summary', ''),
            record.get('authority', '')
        ]).lower()
        
        record_terms = set(re.findall(r'\w+', searchable_text))
        overlap = len(query_terms & record_terms)
        if overlap > 0:
            scored_records.append((overlap, record))
    
    scored_records.sort(key=lambda x: x[0], reverse=True)
    return [r for _, r in scored_records[:top_k]]

def generate_swot_analysis(articles, sector):
    prompt = f'''Analyze the following regulatory and tech updates for the sector: {sector}.
Return a valid JSON object with the following structure:
{{
    "strengths": ["point1", "point2", "point3"],
    "weaknesses": ["point1", "point2", "point3"],
    "opportunities": ["point1", "point2", "point3"],
    "threats": ["point1", "point2", "point3"],
    "sector_health_score": 75,
    "rationale": "Brief 1-sentence explanation"
}}
Data: {json.dumps(articles[:10])}
'''
    try:
        client = get_client()
        response = client.chat.completions.create(
            model=os.getenv('FREE_LLM_MODEL', 'default'),
            messages=[{'role': 'system', 'content': 'You are a regulatory expert. Return ONLY valid JSON.'},
                      {'role': 'user', 'content': prompt}],
            temperature=0.3
        )
        return json.loads(response.choices[0].message.content)
    except Exception as e:
        return {'error': str(e), 'strengths': [], 'weaknesses': [], 'opportunities': [], 'threats': [], 'sector_health_score': 0}

def answer_compliance_query(query, db_records):
    relevant_records = get_relevant_records(query, db_records, top_k=15)
    if not relevant_records:
        return "No relevant records found."
    
    context = '\n\n'.join([
        f"Source: {r.get('authority')} - {r.get('title')} ({r.get('url')})\nSummary: {r.get('summary', 'No summary')}"
        for i, r in enumerate(relevant_records)
    ])
    
    prompt = f'''Using the following records, answer: {query}
Records: {context}
Answer:'''
    try:
        client = get_client()
        response = client.chat.completions.create(
            model=os.getenv('FREE_LLM_MODEL', 'default'),
            messages=[{'role': 'system', 'content': 'Answer based on provided records.'},
                      {'role': 'user', 'content': prompt}],
            temperature=0.2
        )
        return response.choices[0].message.content
    except Exception as e:
        return f'Service unavailable: {str(e)}'

def verify_document_draft(draft_text, db_records):
    return "Audit requested: " + draft_text[:50] + "..."

def generate_briefing(articles, sector="All Sectors & Indian Regulatory Market"):
    today_str = datetime.now().strftime('%B %d, %Y')
    file_date = datetime.now().strftime('%Y-%m-%d')
    
    try:
        client = get_client()
        prompt = f"""Create a magazine-style executive briefing based on the following market intelligence articles.
        Sector: {sector}
        Date: {today_str}
        
        Format as HTML with:
        <h1>Executive Briefing - {sector}</h1>
        <h3>{today_str}</h3>
        <h2>Executive Summary</h2>
        <p>[Summary]</p>
        <h2>Key Regulatory & Tech Developments</h2>
        <ul>[Detailed list]</ul>
        <h2>Strategic Market Impact</h2>
        <p>[Analysis]</p>
        <h2>Source Links</h2>
        <ul>[List of clickable links]</ul>
        
        Data: {json.dumps([{'title': a.get('title'), 'authority': a.get('authority'), 'summary': a.get('summary'), 'url': a.get('url')} for a in articles[:15]])}
        """
        response = client.chat.completions.create(
            model=os.getenv('FREE_LLM_MODEL', 'default'),
            messages=[{'role': 'system', 'content': 'Return ONLY the raw HTML code.'},
                      {'role': 'user', 'content': prompt}],
            temperature=0.3
        )
        html_content = response.choices[0].message.content
    except:
        items_html = "".join([f"<li><strong>{a.get('authority', 'N/A')}</strong>: <a href='{a.get('url', '#')}'>{a.get('title')}</a></li>" for a in articles[:15]])
        html_content = f"<h1>Executive Briefing - {sector}</h1><p><em>{today_str}</em></p><ul>{items_html}</ul>"
    
    html_page = f"<html><body style='font-family: sans-serif; padding: 20px;'>{html_content}</body></html>"
    
    with open('briefing.html', 'w', encoding='utf-8') as f:
        f.write(html_page)
    
    os.makedirs('reports', exist_ok=True)
    archive_path = f'reports/briefing_{file_date}.html'
    with open(archive_path, 'w', encoding='utf-8') as f:
        f.write(html_page)
    
    return html_page

def summarize_news(news_data, focus_topic="All Sectors & Indian Regulatory Market"):
    return generate_briefing(news_data, focus_topic)
