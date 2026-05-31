FROM python:3.9-slim

# Install Ansible, Docker CLI, and system dependencies
RUN apt-get update && apt-get install -y \
    docker.io \
    ansible \
    sshpass \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 5000

CMD ["python", "app.py"]