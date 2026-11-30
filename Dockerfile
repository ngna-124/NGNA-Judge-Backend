FROM python:3.12-slim

# C++ компилятор (g++) болон шаардлагатай хэрэгслүүдийг суулгах
RUN apt-get update && apt-get install -y build-essential && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Python сангуудыг суулгах
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Бусад файлуудыг хуулах
COPY . .

# Серверийг арлуулах (Flask / Gunicorn)
CMD gunicorn app:app --bind 0.0.0.0:10000
