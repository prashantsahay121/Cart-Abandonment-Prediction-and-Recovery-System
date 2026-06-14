import sys
import os
import pandas as pd
import requests
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr

# Sender configuration constants
YOUR_EMAIL = 'techtesting524@gmail.com'
YOUR_PASSWORD = 'unzoqjpzdrahdmtd'  # Gmail App Password
YOUR_NAME = 'Flipkart Team'
YOUR_POSITION = 'Business Development Manager'
YOUR_COMPANY_NAME = 'Flipkart'
YOUR_CONTACT_EMAIL = 'prashant@techinnovators.com'
YOUR_LOCATION = 'New Delhi, India'

SMTP_SERVER = 'smtp.gmail.com'
SMTP_PORT = 587

# Template options
TEMPLATE_OPTIONS = {
    "reminder": "Reminder_Email.html",
    "discount10": "10%_Discount.html",
    "free_shipping": "free_shipping.html",
    "loyalty20": "20%_Loyalty_Points.html"
}

def send_emails(file_path: str, template_name: str):
    # 1. Load File
    try:
        if file_path.endswith('.csv'):
            data = pd.read_csv(file_path)
        elif file_path.endswith(('.xls', '.xlsx')):
            data = pd.read_excel(file_path)
        else:
            print(f"[ERROR] Unsupported file format: {file_path}")
            return
        data.columns = data.columns.str.strip()
        print(f"[SUCCESS] File '{file_path}' loaded successfully.")
    except:
        print(f"[ERROR] Failed to load file '{file_path}'")
        return

    # 2. Load HTML Template
    template_path = TEMPLATE_OPTIONS.get(template_name.lower())
    if not template_path or not os.path.exists(template_path):
        print(f"[ERROR] Template '{template_name}' not found.")
        return

    try:
        with open(template_path, 'r', encoding='utf-8') as file:
            html_template = file.read()
        print(f"[SUCCESS] '{template_name}' template loaded successfully.")
    except:
        print(f"[ERROR] Failed to read HTML template.")
        return

    # 3. SMTP Setup
    try:
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(YOUR_EMAIL, YOUR_PASSWORD)
        print("[SUCCESS] SMTP Server login successful.")
    except:
        print("[ERROR] SMTP Server login failed.")
        return

    # 4. Send Emails
    for index, row in data.iterrows():
        try:
            name = str(row.get('Name', 'Customer')).strip()
            product = str(row.get('Product Name', 'your item')).strip()
            receiver_email = str(row.get('Email')).strip()

            # Tracking
            open_tracking_url = f"https://7tt34gp6-5000.inc1.devtunnels.ms/track/open?email={receiver_email}"
            click_tracking_url = f"https://7tt34gp6-5000.inc1.devtunnels.ms/track/click?email={receiver_email}"
            server_url = f"https://7tt34gp6-5000.inc1.devtunnels.ms/send_email?email={receiver_email}"

            # Log email send
            try:
                response = requests.get(server_url)
                if response.status_code == 200:
                    print(f"[LOGGED] Email record for {receiver_email}")
                else:
                    print(f"[WARNING] Logging failed for {receiver_email}")
            except:
                print(f"[ERROR] Email logging failed for {receiver_email}")

            # Prepare email
            email_html = (
                html_template
                .replace('[Name]', name)
                .replace('[Product Name]', product)
                .replace('[Email]', receiver_email)
                .replace('[Location]', YOUR_LOCATION)
                .replace('[Open Tracking URL]', open_tracking_url)
                .replace('[Click Tracking URL]', click_tracking_url)
            )

            plain_text = f"""Hi {name},\n\nThis is a reminder about {product} in your cart. Don't forget to check it out!\n\n- Flipkart"""

            msg = MIMEMultipart('alternative')
            msg['From'] = formataddr((YOUR_NAME, YOUR_EMAIL))
            msg['To'] = receiver_email
            msg['Subject'] = f"{product} is waiting in your Flipkart cart!"
            msg.attach(MIMEText(plain_text, 'plain'))
            msg.attach(MIMEText(email_html, 'html'))

            server.sendmail(YOUR_EMAIL, receiver_email, msg.as_string())
            print(f"[SENT] Email sent to {receiver_email}")
        except:
            print(f"[ERROR] Email send failed for {receiver_email}")

    # 5. Close SMTP
    try:
        server.quit()
        print("[CLOSED] SMTP connection closed.")
    except:
        print("[WARNING] SMTP close failed.")

    # 6. Append Hot Leads
    try:
        lead_data = pd.read_csv("Advanced_Lead_Scoring_Report.csv")
        hot_leads = lead_data[lead_data['Lead Status (Predicted)'] == 'Hot Lead'].copy()

        if not hot_leads.empty:
            hot_leads.loc[:, 'offer_sent'] = template_name
            hot_leads.loc[:, 'recovery_rate'] = "100%"
            hot_leads.loc[:, 'recovered'] = "✅ Hot Lead"
            hot_leads.loc[:, 'revenue'] = 0
            hot_leads.loc[:, 'profit'] = 0
            hot_leads.loc[:, 'message'] = "🔥 Classified as Hot Lead via HLCL.py"

            recovery_df = pd.read_csv(file_path)
            updated = pd.concat([recovery_df, hot_leads], ignore_index=True)
            updated.to_csv("Updated_Recovery_Report.csv", index=False)
            print("[SUCCESS] Hot leads appended → 'Updated_Recovery_Report.csv'")
        else:
            print("[INFO] No Hot Leads found.")
    except:
        print("[ERROR] Failed to append hot leads to recovery report.")

# CLI Entrypoint
if __name__ == "__main__":
    file_path = sys.argv[1] if len(sys.argv) > 1 else 'uploaded_sessions.csv'
    template_key = sys.argv[2] if len(sys.argv) > 2 else input("Enter template (reminder/discount10/free_shipping/loyalty20): ").strip().lower()
    send_emails(file_path, template_key)
