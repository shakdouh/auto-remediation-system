FROM python:3.9-slim

# تثبيت Ansible ومتطلبات النظام
RUN apt-get update && apt-get install -y \
    docker.io \
    ansible \
    sshpass \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# تثبيت مكتبات Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# نسخ الكود والملفات
COPY . .

# فتح المنفذ
EXPOSE 5000

CMD ["python", "app.py"]
