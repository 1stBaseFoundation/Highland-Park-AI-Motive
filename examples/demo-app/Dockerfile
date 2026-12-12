FROM python:3.12-alpine

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    DEMO_DB_PATH=/data/tasks.db

COPY examples/__init__.py ./examples/__init__.py
COPY examples/demo_app ./examples/demo_app

EXPOSE 8080

CMD ["python", "-m", "examples.demo_app.service", "--host", "0.0.0.0", "--port", "8080"]
