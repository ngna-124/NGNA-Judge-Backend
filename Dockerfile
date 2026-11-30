FROM python:3.12-slim

# C++ компилятор (g++) суулгах
RUN apt-get update && apt-get install -y build-essential && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Python сангуудыг суулгах
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Бусад файлуудыг хуулах
COPY . .

# Сервер асахаас өмнө датабааз болон тестүүдийг автоматаар үүсгэж суулгах, дараа нь gunicorn-оор асаах
CMD python -c "from database.db import init_db; init_db()" && python seed_testcases.py && gunicorn app:app --bind 0.0.0.0:10000
