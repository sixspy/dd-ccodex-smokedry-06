FROM python:3.12-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV SMOKE_DB=/data/smokehouse.sqlite

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend ./backend
COPY frontend ./frontend
COPY fixtures ./fixtures

EXPOSE 14111
CMD ["uvicorn", "backend.smokehouse.app:app", "--host", "0.0.0.0", "--port", "14111"]
