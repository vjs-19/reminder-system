import smtplib
from email.mime.text import MIMEText

from reminder import FROM_EMAIL, SMTP_PASS, SMTP_PORT, SMTP_SERVER, SMTP_TIMEOUT, SMTP_USE_SSL, SMTP_USE_TLS, SMTP_USER

TO_EMAIL = ["employee@company.com"]

msg = MIMEText("This is a test email from your reminder system.")
msg['Subject'] = "Test Email"
msg['From'] = FROM_EMAIL
msg['To'] = ", ".join(TO_EMAIL)

smtp_class = smtplib.SMTP_SSL if SMTP_USE_SSL else smtplib.SMTP
with smtp_class(SMTP_SERVER, SMTP_PORT, timeout=SMTP_TIMEOUT) as server:
    server.ehlo()
    if SMTP_USE_TLS and not SMTP_USE_SSL:
        server.starttls()
        server.ehlo()
    if SMTP_USER and SMTP_PASS:
        server.login(SMTP_USER, SMTP_PASS)
    server.sendmail(FROM_EMAIL, TO_EMAIL, msg.as_string())

print("Email sent successfully!")
