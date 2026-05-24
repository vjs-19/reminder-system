import os
import smtplib
from datetime import date, datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

import pandas as pd


# ==============================
# CONFIGURATION
# ==============================

APP_DIR = Path(__file__).resolve().parent
DEFAULT_EXCEL_FILE = next(
    (
        path
        for path in [
            Path("/app/activities.xlsx"),
            Path("/app/activities.ods"),
            APP_DIR / "activities.xlsx",
            APP_DIR / "activities.ods",
        ]
        if path.exists()
    ),
    APP_DIR / "activities.xlsx",
)


def load_env_file(env_file):
    """Load KEY=VALUE pairs without requiring python-dotenv."""
    path = Path(env_file)
    if not path.exists():
        return

    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")

        if key and key not in os.environ:
            os.environ[key] = value


def env_bool(name, default=False):
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


load_env_file(APP_DIR / ".env.prod")

EXCEL_FILE = Path(os.getenv("EXCEL_FILE", str(DEFAULT_EXCEL_FILE)))

SMTP_SERVER = os.getenv("SMTP_SERVER", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USE_TLS = env_bool("SMTP_USE_TLS", False)
SMTP_USE_SSL = env_bool("SMTP_USE_SSL", SMTP_PORT == 465)
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASS = os.getenv("SMTP_PASS", "")
FROM_EMAIL = os.getenv("FROM_EMAIL", SMTP_USER or "noreply@test.com")
SMTP_TIMEOUT = int(os.getenv("SMTP_TIMEOUT", "30"))


# ==============================
# EMAIL FUNCTION
# ==============================

def clean_email(value):
    if pd.isna(value):
        return ""
    email = str(value).strip()
    if not email or email.lower() == "nan":
        return ""
    return email


def send_email(subject, body, to_emails, cc_emails=None):
    to_recipients = [email for email in (clean_email(value) for value in to_emails) if email]
    cc_recipients = [email for email in (clean_email(value) for value in (cc_emails or [])) if email]
    recipients = to_recipients + cc_recipients

    if not to_recipients:
        print(f"Skipping email with no recipients: {subject}")
        return False

    try:
        msg = MIMEMultipart()
        msg["Subject"] = subject
        msg["From"] = FROM_EMAIL
        msg["To"] = ", ".join(to_recipients)
        if cc_recipients:
            msg["Cc"] = ", ".join(cc_recipients)

        msg.attach(MIMEText(body, "plain", "utf-8"))

        smtp_class = smtplib.SMTP_SSL if SMTP_USE_SSL else smtplib.SMTP
        with smtp_class(SMTP_SERVER, SMTP_PORT, timeout=SMTP_TIMEOUT) as server:
            server.ehlo()

            if SMTP_USE_TLS and not SMTP_USE_SSL:
                server.starttls()
                server.ehlo()

            if SMTP_USER and SMTP_PASS:
                server.login(SMTP_USER, SMTP_PASS)

            server.sendmail(FROM_EMAIL, recipients, msg.as_string())

        print(f"Mail sent: {subject} -> {', '.join(recipients)}")
        return True

    except Exception as exc:
        print(f"Mail failed for '{subject}': {exc}")
        return False


# ==============================
# DATE PARSER
# ==============================

def parse_excel_date(value):
    """
    Handles:
    - DD-MM-YYYY strings
    - Excel serial numbers
    - datetime/date objects
    """
    try:
        if pd.isna(value):
            return None

        if isinstance(value, datetime):
            return value

        if isinstance(value, date):
            return datetime.combine(value, datetime.min.time())

        if isinstance(value, (int, float)):
            return pd.to_datetime("1899-12-30") + pd.to_timedelta(int(value), unit="D")

        parsed = pd.to_datetime(value, dayfirst=True, errors="coerce")
        if pd.isna(parsed):
            return None

        return parsed

    except Exception:
        return None


def format_excel_date(value):
    parsed = parse_excel_date(value)
    if parsed is None:
        return value
    return parsed.strftime("%d-%m-%Y")


def read_activity_file(path):
    if path.suffix.lower() == ".ods":
        return pd.read_excel(path, engine="odf")
    return pd.read_excel(path)


def save_activity_file(df, path):
    if path.suffix.lower() == ".ods":
        df.to_excel(path, engine="odf", index=False)
    else:
        df.to_excel(path, index=False)


def reminder_already_sent(last_sent_date, today):
    return last_sent_date == today


# ==============================
# MAIN LOGIC
# ==============================

def main():
    today = date.today()
    tomorrow = today + timedelta(days=1)

    print(f"Today: {today.strftime('%d-%m-%Y')}")
    print(f"Excel file: {EXCEL_FILE}")
    print(f"SMTP server: {SMTP_SERVER}:{SMTP_PORT}")

    if not SMTP_SERVER:
        print("SMTP_SERVER is not configured.")
        return

    if not EXCEL_FILE.exists():
        print(f"Excel file not found: {EXCEL_FILE}")
        return

    try:
        df = read_activity_file(EXCEL_FILE)
    except Exception as exc:
        print(f"Excel read error: {exc}")
        return

    df.columns = df.columns.str.strip()

    required_columns = [
        "Activity Name",
        "Activity Date",
        "Primary Email",
        "Secondary Email",
    ]

    missing_columns = [column for column in required_columns if column not in df.columns]
    if missing_columns:
        print(f"Missing column(s): {', '.join(missing_columns)}")
        return

    for optional_column in ["Start Date", "End Date", "Reviewer Email", "Status", "Last Reminder Sent"]:
        if optional_column not in df.columns:
            df[optional_column] = ""

    updated = False

    for index, row in df.iterrows():
        try:
            activity_name = str(row["Activity Name"]).strip()
            if not activity_name or activity_name.lower() == "nan":
                print(f"Skipping row {index + 2}: missing activity name")
                continue

            activity_date_value = parse_excel_date(row["Activity Date"])
            start_date_value = parse_excel_date(row.get("Start Date"))
            end_date_value = parse_excel_date(row.get("End Date"))

            activity_date = activity_date_value.date() if activity_date_value is not None else None
            start_date = start_date_value.date() if start_date_value is not None else None
            end_date = end_date_value.date() if end_date_value is not None else None

            print(f"Checking: {activity_name} | {activity_date.strftime('%d-%m-%Y') if activity_date else 'No activity date'}")

            last_sent_date = parse_excel_date(row.get("Last Reminder Sent"))
            if last_sent_date is not None:
                last_sent_date = last_sent_date.date()

            if reminder_already_sent(last_sent_date, today):
                print("Already sent today")
                continue

            recipients = [row["Primary Email"], row["Secondary Email"]]
            reviewer = clean_email(row.get("Reviewer Email"))
            cc_recipients = [reviewer] if reviewer else []
            subject = ""
            body = ""

            if activity_date == tomorrow:
                subject = f"[Reminder] {activity_name} is tomorrow"
                body = f"""Dear Team,

This is a reminder that the following activity is scheduled for tomorrow.

Activity: {activity_name}
Date: {activity_date.strftime('%d-%m-%Y')}

Please ensure necessary preparations are completed.

Regards,
Automation System
"""

            elif activity_date == today:
                subject = f"[Reminder] {activity_name} is today"
                body = f"""Dear Team,

This is to inform you that the following activity is scheduled for today.

Activity: {activity_name}
Date: {activity_date.strftime('%d-%m-%Y')}

Please take necessary action.

Regards,
Automation System
"""

            elif start_date and end_date and start_date <= today <= end_date:
                subject = f"[Ongoing] {activity_name}"
                body = f"""Dear Team,

The following activity is currently in progress.

Activity: {activity_name}
Start Date: {start_date.strftime('%d-%m-%Y')}
End Date: {end_date.strftime('%d-%m-%Y')}

Kindly ensure timely completion.

Regards,
Automation System
"""

            if not subject:
                print("No reminder needed today")
                continue

            if send_email(subject, body, recipients, cc_recipients):
                df.at[index, "Last Reminder Sent"] = today
                df.at[index, "Status"] = "Sent"
                updated = True

        except Exception as exc:
            print(f"Row {index + 2} error: {exc}")

    if updated:
        try:
            for column in ["Activity Date", "Start Date", "End Date", "Last Reminder Sent"]:
                df[column] = df[column].apply(format_excel_date)

            save_activity_file(df, EXCEL_FILE)
            print("Excel updated")

        except Exception as exc:
            print(f"Excel save error: {exc}")

    print("Reminder check completed.")


if __name__ == "__main__":
    main()
