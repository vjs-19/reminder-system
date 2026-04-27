import pandas as pd
from datetime import datetime, timedelta
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import os

# File path (inside Docker)
FILE_PATH = "/app/activities.ods"

# SMTP config (from environment)
SMTP_SERVER = os.getenv("SMTP_SERVER")
SMTP_PORT = int(os.getenv("SMTP_PORT", 587))
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASS = os.getenv("SMTP_PASS")
SMTP_USE_TLS = os.getenv("SMTP_USE_TLS", "true").lower() == "true"


def send_email(to_list, cc_email, subject, body):
    msg = MIMEMultipart()
    msg["From"] = SMTP_USER if SMTP_USER else "noreply@local"
    msg["To"] = ", ".join(to_list)
    msg["Cc"] = cc_email
    msg["Subject"] = subject

    msg.attach(MIMEText(body, "plain"))

    recipients = to_list + [cc_email]

    try:
        # Handle SSL vs TLS
        if SMTP_PORT == 465:
            server = smtplib.SMTP_SSL(SMTP_SERVER, SMTP_PORT)
        else:
            server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
            if SMTP_USE_TLS:
                server.starttls()

        # Login (if required)
        if SMTP_USER and SMTP_PASS:
            server.login(SMTP_USER, SMTP_PASS)

        server.sendmail(msg["From"], recipients, msg.as_string())
        server.quit()

        print(f"✅ Mail sent: {subject}")

    except Exception as e:
        print(f"❌ Mail failed: {e}")


# Load Excel
df = pd.read_excel(FILE_PATH, engine="odf")
df.columns = df.columns.str.strip()

today = datetime.today().date()
tomorrow = today + timedelta(days=1)

for index, row in df.iterrows():
    try:
        activity = str(row["Activity Name"]).strip()

        activity_date = pd.to_datetime(row["Activity Date"], errors="coerce")
        start_date = pd.to_datetime(row["Start Date"], errors="coerce")
        end_date = pd.to_datetime(row["End Date"], errors="coerce")

        # Skip invalid rows
        if pd.isna(activity_date) or pd.isna(start_date) or pd.isna(end_date):
            print(f"⚠ Skipping invalid row: {activity}")
            continue

        activity_date = activity_date.date()
        start_date = start_date.date()
        end_date = end_date.date()

        primary = str(row["Primary Email"]).strip()
        secondary = str(row["Secondary Email"]).strip()
        reviewer = str(row["Reviewer Email"]).strip()

        recipients = [primary, secondary]

        last_sent = str(row.get("Last Reminder Sent", "")).strip()

        # Prevent duplicate mail
        if last_sent == str(today):
            continue

        # 1️⃣ Tomorrow Reminder
        if activity_date == tomorrow:
            subject = f"🔔 Reminder: {activity} tomorrow"
            body = f"""Dear Team,

This is a reminder that the following activity is scheduled for tomorrow.

Activity: {activity}
Date: {activity_date}
Responsible: {primary}, {secondary}

Please be prepared.

Regards,
Automation System
"""
            send_email(recipients, reviewer, subject, body)
            df.at[index, "Last Reminder Sent"] = str(today)

        # 2️⃣ Today Reminder
        elif activity_date == today:
            subject = f"🚨 {activity} is today"
            body = f"""Dear Team,

This is to inform you that the following activity is scheduled for today.

Activity: {activity}
Date: {activity_date}
Responsible: {primary}, {secondary}

Please take necessary action.

Regards,
Automation System
"""
            send_email(recipients, reviewer, subject, body)
            df.at[index, "Last Reminder Sent"] = str(today)

        # 3️⃣ Ongoing Reminder
        elif start_date <= today <= end_date:
            subject = f"📌 Ongoing: {activity}"
            body = f"""Dear Team,

The following activity is currently ongoing.

Activity: {activity}
Start Date: {start_date}
End Date: {end_date}

Please ensure progress is on track.

Regards,
Automation System
"""
            send_email(recipients, reviewer, subject, body)
            df.at[index, "Last Reminder Sent"] = str(today)

    except Exception as row_error:
        print(f"❌ Row error: {row_error}")

# Save updates
df.to_excel(FILE_PATH, engine="odf", index=False)

print("✅ Reminder check completed.")