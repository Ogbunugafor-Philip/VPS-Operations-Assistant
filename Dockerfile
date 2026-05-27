FROM python:3.11-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1
ENV AGENTIC_VPS_DOCKER=1

# iproute2 → ss (port scanner), procps → basic /proc utilities
RUN apt-get update && apt-get install -y --no-install-recommends \
        iproute2 \
        procps \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY health_check.py ai_summary.py scheduler.py dashboard.py dashboard.html ./

RUN mkdir -p /app/logs

EXPOSE 8000

CMD ["uvicorn", "dashboard:app", "--host", "0.0.0.0", "--port", "8000"]
