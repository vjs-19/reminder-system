# 📌 Office Activity Reminder System

A Docker-based automated reminder system that reads activities from a LibreOffice `.ods` spreadsheet and sends email notifications for:

* 📅 Upcoming activities (1 day before)
* 🚨 Same-day activities
* 📌 Ongoing activities

Supports:

* 🧪 Development mode using MailHog (email testing)
* 🚀 Production mode using real SMTP (Outlook, Gmail, or company mail server)

---

# 📁 Project Structure

```
reminder-system/
│
├── reminder.py
├── requirements.txt
├── Dockerfile
├── docker-compose.dev.yml
├── docker-compose.prod.yml
├── .env.dev
├── .env.prod
├── .gitignore
└── activities.ods
```

---

# ⚙️ Prerequisites

Make sure you have installed:

* Docker Desktop
* Docker Compose (included with Docker Desktop)
* LibreOffice (to edit `.ods` file)

---

# 📊 Spreadsheet Format (activities.ods)

Create the following columns EXACTLY:

```
Activity Name
Activity Date
Primary Email
Secondary Email
Start Date
End Date
Reviewer Email
Status
Last Reminder Sent
```

### ⚠️ Important Rules

* Dates must be in **Date format** (not text)
* No extra spaces in column names
* Do not rename columns
* Keep file closed while system is running

---

# 🧪 Development Setup (MailHog)

Used for testing emails locally.

## Step 1: Configure `.env.dev`

```
SMTP_SERVER=mailhog
SMTP_PORT=1025
SMTP_USE_TLS=false
SMTP_USER=
SMTP_PASS=
```

---

## Step 2: Run the system

```
docker compose -f docker-compose.dev.yml up --build -d
```

---

## Step 3: Open Mail Interface

Open in browser:

```
http://localhost:8025
```

You will see all test emails here.

---

## Step 4: Manual Test

```
docker exec -it reminder_system python /app/reminder.py
```

---

# 🚀 Production Setup (Real Email)

Used for sending actual emails to users.

---

## Step 1: Configure `.env.prod`

### Example (Outlook / Office 365)

```
SMTP_SERVER=smtp.office365.com
SMTP_PORT=587
SMTP_USE_TLS=true
SMTP_USER=your_email@company.com
SMTP_PASS=your_password
```

---

### Example (Gmail)

```
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USE_TLS=true
SMTP_USER=your_email@gmail.com
SMTP_PASS=your_app_password
```

⚠️ Gmail requires App Password (not normal password)

---

## Step 2: Run Production

```
docker compose -f docker-compose.prod.yml up --build -d
```

---

## Step 3: Test

```
docker exec -it reminder_system python /app/reminder.py
```

---

# ⏰ Automation

The system runs automatically every day at:

```
09:00 AM
```

Configured via cron inside Docker.

---

# 🔁 Reminder Logic

| Condition           | Email Sent     |
| ------------------- | -------------- |
| 1 day before        | Reminder email |
| Same day            | Alert email    |
| Between start & end | Ongoing email  |

---

# 🚫 Duplicate Prevention

The column **Last Reminder Sent** ensures:

* Only one email per day
* No repeated spam

---

# 🧪 Troubleshooting

## ❌ No emails received

* Check MailHog UI (dev mode)
* Verify SMTP settings (prod)
* Ensure conditions match (today/tomorrow dates)

---

## ❌ Wrong date (1970-01-01)

* Fix date format in LibreOffice
* Re-enter dates manually

---

## ❌ Column error (KeyError)

Run:

```python
print(df.columns.tolist())
```

Fix column names accordingly.

---

## ❌ Docker not running

Start Docker Desktop before running commands.

---

## ❌ File not updating

* Close `.ods` file before running script

---

# 🔐 Security Notes

* Do NOT commit `.env.prod`
* Use `.gitignore` to protect credentials

---

# 📤 Git Setup

```
git init
git add .
git commit -m "Initial reminder system"
git remote add origin <your-repo-url>
git push -u origin main
```

---

# ✅ Features

* Fully automated reminders
* Docker-based deployment
* Spreadsheet-driven workflow
* Works without manual intervention
* Easy switch between test and production

---

# 🚀 Future Enhancements

* Web dashboard (no Excel needed)
* User login system
* Activity approval workflow
* Email failure alerts

---

# 👨‍💻 Author

Internal Office Automation System

---

# 🎯 Summary

This system ensures:

* No missed activities
* No manual follow-ups
* No duplicate emails
* Clean and reliable automation

---

👉 Ready for deployment in office environment
<<<<<<< HEAD
=======

>>>>>>> ed02f5b (Updated reminder system - fixed date handling and email logic)
