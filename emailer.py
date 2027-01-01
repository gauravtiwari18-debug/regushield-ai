import os
import smtplib
import markdown
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from dotenv import load_dotenv

load_dotenv()

def send_email(summary_content, recipient=None, is_already_html=False):
    if not is_already_html:
        html_body = markdown.markdown(summary_content, extensions=['extra', 'nl2br'])
        html_content = f"<html><body>{html_body}</body></html>"
    else:
        html_content = summary_content
    
    sender = os.getenv("GMAIL_ADDRESS")
    password = os.getenv("GMAIL_APP_PASSWORD")
    to_addr = recipient or sender
    
    if sender and password and sender != "test@example.com":
        try:
            msg = MIMEMultipart()
            msg['Subject'] = "Daily Market Briefing"
            msg['From'] = sender
            msg['To'] = to_addr
            msg.attach(MIMEText(html_content, 'html'))
            
            with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
                server.login(sender, password)
                server.sendmail(sender, to_addr, msg.as_string())
            print(f"Email sent successfully to {to_addr}.")
            return True
        except Exception as e:
            print(f"Email send failed: {e}")
            return False
    else:
        print("Skipping SMTP send.")
        return False
