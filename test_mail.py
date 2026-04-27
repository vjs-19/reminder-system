import smtplib
from email.mime.text import MIMEText

SMTP_SERVER = "localhost"
SMTP_PORT = 1025

FROM_EMAIL = "test@company.com"
TO_EMAIL = ["employee@company.com"]

msg = MIMEText("This is a test email from your reminder system.")
msg['Subject'] = "Test Email"
msg['From'] = FROM_EMAIL
msg['To'] = ", ".join(TO_EMAIL)

with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
    server.sendmail(FROM_EMAIL, TO_EMAIL, msg.as_string())

print("Email sent successfully!")