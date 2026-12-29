FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN pip install --no-cache-dir .

EXPOSE 8000
ENV SIGNALDESK_DB_PATH=/data/signaldesk.db
VOLUME ["/data"]
CMD ["uvicorn", "signaldesk.api:app", "--host", "0.0.0.0", "--port", "8000"]
