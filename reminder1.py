import pandas as pd
import smtplib
from email.mime.text import MIMEText
from datetime import datetime, timedelta
import os

# =====================================================
# CONFIGURATION
# =====================================================

EXCEL_FILE = "/app/activity.xlsx"

# SMTP from .env
SMTP_SERVER = os.getenv("SMTP_SERVER")
SMTP_PORT = int(os.getenv("SMTP_PORT", 587))
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASS = os.getenv("SMTP_PASS")
FROM_EMAIL = os.getenv("FROM_EMAIL")


# =====================================================
# DATE PARSER
# Supports:
# DD-MM-YYYY
# YYYY-MM-DD
# Excel serial number
# Excel datetime
# =====================================================

def parse_date(value):
    try:
        if pd.isna(value):
            return None

        # Pandas timestamp
        if isinstance(value, (pd.Timestamp, datetime)):
            return value.date()

        # Excel serial number
        if isinstance(value, (int, float)):
            return pd.to_datetime(
                value,
                origin='1899-12-30',
                unit='D'
            ).date()

        value = str(value).strip()

        # DD-MM-YYYY
        try:
            return datetime.strptime(value, "%d-%m-%Y").date()
        except:
            pass

        # YYYY-MM-DD
        try:
            return datetime.strptime(value, "%Y-%m-%d").date()
        except:
            pass

        # Auto parser
        return pd.to_datetime(value).date()

    except Exception:
        print(f"⚠ Date parse error: {value}")
        return None


# =====================================================
# SEND EMAIL
# =====================================================

def send_email(subject, body, recipients):
    try:
        msg = MIMEText(body)

        msg["Subject"] = subject
        msg["From"] = FROM_EMAIL
        msg["To"] = ", ".join(recipients)

        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:

            # STARTTLS
            if SMTP_PORT == 587:
                server.starttls()

            # Login
            if SMTP_USER and SMTP_PASS:
                server.login(SMTP_USER, SMTP_PASS)

            # Send
            server.sendmail(
                FROM_EMAIL,
                recipients,
                msg.as_string()
            )

        print(f"📧 Mail sent: {subject}")

    except Exception as e:
        print(f"❌ Mail failed: {e}")


# =====================================================
# MAIN FUNCTION
# =====================================================

def main():

    today = datetime.today().date()
    tomorrow = today + timedelta(days=1)

    print(f"📅 Today: {today}")
    print(f"📅 Tomorrow: {tomorrow}")

    # =================================================
    # READ EXCEL
    # =================================================

    df = pd.read_excel(EXCEL_FILE)

    # Clean column names
    df.columns = df.columns.str.strip()

    # Convert columns to object
    if "Status" in df.columns:
        df["Status"] = df["Status"].astype("object")

    if "Last Reminder Sent" in df.columns:
        df["Last Reminder Sent"] = df["Last Reminder Sent"].astype("object")

    # =================================================
    # PROCESS ROWS
    # =================================================

    for index, row in df.iterrows():

        try:

            activity = str(row.get("Activity Name", "")).strip()

            raw_date = row.get("Activity Date")

            activity_date = parse_date(raw_date)

            if not activity_date:
                print(f"⚠ Skipping invalid date for {activity}")
                continue

            print(f"🔍 Checking: {activity} | {activity_date}")

            # =========================================
            # LAST SENT DATE
            # =========================================

            last_sent_raw = row.get("Last Reminder Sent")

            last_sent_date = parse_date(last_sent_raw)

            # Prevent duplicate mail
            if last_sent_date == today:
                print("⏭ Already sent today")
                continue

            # =========================================
            # TODAY / TOMORROW CONDITION
            # =========================================

            if activity_date == today:

                subject = f"[Reminder] {activity} is TODAY"

                day_text = "today"

            elif activity_date == tomorrow:

                subject = f"[Reminder] {activity} is TOMORROW"

                day_text = "tomorrow"

            else:
                print("❌ No condition matched")
                continue

            # =========================================
            # RECIPIENTS
            # =========================================

            recipients = []

            if pd.notna(row.get("Primary Email")):
                recipients.append(str(row["Primary Email"]).strip())

            if pd.notna(row.get("Secondary Email")):
                recipients.append(str(row["Secondary Email"]).strip())

            if pd.notna(row.get("Reviewer Email")):
                recipients.append(str(row["Reviewer Email"]).strip())

            if not recipients:
                print("⚠ No recipients found")
                continue

            # =========================================
            # EMAIL BODY
            # =========================================

            formatted_date = activity_date.strftime("%d-%m-%Y")

            body = f"""
Dear Team,

This is to inform you that the following activity is scheduled for {day_text}.

Activity: {activity}
Date: {formatted_date}

Responsible:
{", ".join(recipients)}

Please take necessary action.

Regards,
Automation System
"""

            # =========================================
            # SEND MAIL
            # =========================================

            send_email(subject, body, recipients)

            # =========================================
            # UPDATE STATUS
            # =========================================

            df.at[index, "Status"] = f"Reminder Sent ({day_text.upper()})"

            # =========================================
            # UPDATE LAST REMINDER SENT
            # =========================================

            df.at[index, "Last Reminder Sent"] = today.strftime("%d-%m-%Y")

        except Exception as e:

            print(f"❌ Row error: {e}")

    # =================================================
    # SAVE EXCEL
    # =================================================

    df.to_excel(EXCEL_FILE, index=False)

    print("✅ Reminder check completed.")


# =====================================================
# START
# =====================================================

if __name__ == "__main__":
    main()
