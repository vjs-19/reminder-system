FROM python:3.11-slim

WORKDIR /app

ENV TZ=Asia/Kolkata

RUN apt-get update && \
    apt-get install -y cron tzdata && \
    rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Run daily at 9 AM
RUN echo "0 9 * * * root python /app/reminder.py >> /var/log/cron.log 2>&1" >> /etc/crontab

RUN touch /var/log/cron.log

CMD ["cron", "-f"]