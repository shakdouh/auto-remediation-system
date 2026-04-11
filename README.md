# Context-Aware Auto-Remediation System

An intelligent, open-source framework designed to automate incident response in DevOps and Cloud environments. This system integrates **Prometheus**, **Alertmanager**, and **Ansible** via a custom **Python Webhook Handler** to provide context-aware self-healing capabilities.

##  Overview
Traditional monitoring detects issues but often requires manual intervention. This project closes the loop by:
1. Monitoring system metrics via Prometheus.
2. Routing alerts through Alertmanager.
3. Processing alerts with a context-aware logic to determine the best fix.
4. Executing precise remediation via Ansible Playbooks.

## 🏗️ Architecture
- **Monitoring Layer**: Prometheus & Node Exporters.
- **Alerting Layer**: Alertmanager (Webhook routing).
- **Intelligence Layer**: Python (Flask) Handler that evaluates operational context (time, severity, history).
- **Execution Layer**: Ansible (Idempotent playbooks for service restarts, disk cleanup, etc.).

## 🛠️ Tech Stack
- **Languages**: Python 3.9
- **Automation**: Ansible
- **Monitoring**: Prometheus, Alertmanager, Grafana
- **Infrastructure**: Docker & Docker Compose

## 📁 Project Structure
- `/app`: Python Webhook handler logic.
- `/ansible`: Remediation playbooks (e.g., `fix_cpu.yml`, `clear_disk.yml`).
- `/prometheus`: Alerting rules and configuration.
- `docker-compose.yml`: Full stack orchestration.

## 🔧 Installation & Setup
1. Clone the repository:
   ```bash
   git clone https://github.com/shakdouh/auto-remediation-system.git
