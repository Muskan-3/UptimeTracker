FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt

COPY checker.py db.py monitor.py schema.sql sites.txt ./
RUN mkdir /data
ENV UPTIME_DB_PATH=/data/uptime.db
VOLUME ["/data"]

ENTRYPOINT ["python", "-u", "monitor.py"]
CMD ["--interval", "300"]
