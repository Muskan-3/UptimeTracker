FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt

COPY checker.py db.py monitor.py report.py dashboard_data.py demo_failure.py ./
COPY server.py site_list.py url_safety.py schema.sql sites.txt ./
COPY web ./web
RUN mkdir /data
ENV UPTIME_DB_PATH=/data/uptime.db
VOLUME ["/data"]
EXPOSE 8000

ENTRYPOINT ["python", "-u", "-m", "uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8000"]
CMD []
