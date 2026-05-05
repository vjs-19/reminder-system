import pandas as pd
import smtplib
import os
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# ==============================
# CONFIG
# ==============================

FILE_PATH = "/app/activities.ods"

SMTP_SERVER = os.getenv("SMTP_SERVER", "mailhog")
SMTP_PORT = int(os.getenv("SMTP_PORT", 1025))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASS = os.getenv("SMTP_PASS", "")
FROM_EMAIL = os.getenv("FROM_EMAIL", "noreply@test.com")

# ==============================
# DATE PARSER (handles Excel + text)
# ==============================

def parse_excel_date(value):
    if pd.isna(value):
        return None

    # If already datetime
    if isinstance(value, (datetime, pd.Timestamp)):
        return value.date()

    try:
        # If string like 2026-05-01
        return pd.to_datetime(value).date()
    except:
        try:
            # If Excel number like 46143
            return pd.to_datetime(float(value), unit='D', origin='1899-12-30').date()
        except:
            return None

# ==============================
# EMAIL FUNCTION
# ==============================

def send_email(to_list, cc, subject, body):
    try:
        msg = MIMEMultipart()
        msg["From"] = FROM_EMAIL
        msg["To"] = ", ".join(to_list)
        msg["Cc"] = cc if cc else ""
        msg["Subject"] = subject

        msg.attach(MIMEText(body, "plain"))

        recipients = to_list + ([cc] if cc else [])

        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)

        if SMTP_USER:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASS)

        server.sendmail(FROM_EMAIL, recipients, msg.as_string())
        server.quit()

        print(f"📧 Mail sent: {subject}")
        return True

    except Exception as e:
        print(f"❌ Mail failed: {e}")
        return False

# ==============================
# MAIN
# ==============================

def main():
    today = datetime.today().date()
    tomorrow = today + timedelta(days=1)

    print(f"📅 Today: {today}")

    df = pd.read_excel(FILE_PATH, engine="odf")
    df.columns = df.columns.str.strip()

    # Ensure columns exist
    if "Status" not in df.columns:
        df["Status"] = ""

    if "Last Reminder Sent" not in df.columns:
        df["Last Reminder Sent"] = ""

    # Convert tracking column safely
    df["Last Reminder Sent"] = df["Last Reminder Sent"].astype(str)

    for i, row in df.iterrows():
        try:
            activity = str(row["Activity Name"]).strip()

            activity_date = parse_excel_date(row["Activity Date"])
            start_date = parse_excel_date(row["Start Date"])
            end_date = parse_excel_date(row["End Date"])

            primary = str(row["Primary Email"]).strip()
            secondary = str(row["Secondary Email"]).strip()
            reviewer = str(row["Reviewer Email"]).strip()

            last_sent = str(row["Last Reminder Sent"]).strip()

            recipients = [primary, secondary]

            print(f"🔍 Checking: {activity} | {activity_date}")

            # جلوگیری duplicate mail
            if last_sent == today.strftime("%Y-%m-%d"):
                print("⏭ Already sent today")
                continue

            email_sent = False

            # =========================
            # TOMORROW
            # =========================
            if activity_date == tomorrow:
                subject = f"[Reminder] {activity} is tomorrow"
                body = f"""Dear Team,

This is a reminder that the following activity is scheduled for tomorrow.

Activity: {activity}
Date: {activity_date}
Responsible: {primary}, {secondary}

Please ensure necessary preparations are completed.

Regards,
Automation System
"""
                email_sent = send_email(recipients, reviewer, subject, body)

            # =========================
            # TODAY
            # =========================
            elif activity_date == today:
                subject = f"[Reminder] {activity} is today"
                body = f"""Dear Team,

This is to inform you that the following activity is scheduled for today.

Activity: {activity}
Date: {activity_date}
Responsible: {primary}, {secondary}

Please take necessary action.

Regards,
Automation System
"""
                email_sent = send_email(recipients, reviewer, subject, body)

            # =========================
            # ONGOING
            # =========================
            elif start_date and end_date and start_date <= today <= end_date:
                subject = f"[Ongoing] {activity}"
                body = f"""Dear Team,

The following activity is currently in progress.

Activity: {activity}
Start Date: {start_date}
End Date: {end_date}
Responsible: {primary}, {secondary}

Kindly ensure timely completion.

Regards,
Automation System
"""
                email_sent = send_email(recipients, reviewer, subject, body)

            else:
                print("❌ No condition matched")

            # =========================
            # UPDATE STATUS
            # =========================
            if email_sent:
                df.at[i, "Last Reminder Sent"] = today.strftime("%Y-%m-%d")
                df.at[i, "Status"] = "Sent"

        except Exception as e:
            print(f"❌ Row error: {e}")

    # ==============================
    # SAFE SAVE (NO CORRUPTION)
    # ==============================

    # Convert dates to string (prevents Excel breaking)
    for col in ["Activity Date", "Start Date", "End Date"]:
        df[col] = df[col].apply(lambda x: x.strftime("%Y-%m-%d") if pd.notna(x) else "")

    df["Last Reminder Sent"] = df["Last Reminder Sent"].astype(str)

    df.to_excel(FILE_PATH, engine="odf", index=False)

    print("✅ Reminder check completed.")


# ==============================
# RUN
# ==============================

if __name__ == "__main__":
    main()