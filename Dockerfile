FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY data ./data

ENV BROKER_BRAIN_HOST=0.0.0.0
ENV BROKER_BRAIN_PORT=8788

# Persist expert stories (mount volume at /app/data on Render)
VOLUME ["/app/data"]

EXPOSE 8788

CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8788"]
