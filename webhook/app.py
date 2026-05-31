from flask import Flask, request, jsonify, render_template_string
import subprocess
from datetime import datetime
import os
import time
import logging

# Disable Flask (Werkzeug) logs to keep the terminal clean
log = logging.getLogger('werkzeug')
log.setLevel(logging.ERROR)

app = Flask(__name__)

# List to store and display remediation operation history in the UI
remediation_history = []

def run_ansible(playbook):
    try:
        playbook_path = f"ansible/{playbook}"
        # Optional: Add '-q' flag to run Ansible in quiet mode if you want to reduce logging further
        subprocess.run(["ansible-playbook", "-i", "ansible/hosts", playbook_path], check=True)
        return "Success"
    except Exception as e:
        return f"Failed: {str(e)}"

def decide_action(alert_name, environment, severity, is_work_hour):
    if alert_name == "HighCpuUsage":
        if environment == "production":
            return "scale_up.yml" if is_work_hour else "restart_service.yml"
        else:
            return "clear_cache.yml"
    elif alert_name == "ServiceDown":
        return "restart_service.yml"
    elif alert_name == "DiskSpaceLow":
        if severity == "critical":
            return "cleanup_logs.yml"
        else:
            return "notify_admin.yml"
    return "notify_admin.yml"

# Web Interface UI Template
HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Auto-Remediation Dashboard</title>
    <meta http-equiv="refresh" content="5">
    <style>
        body { font-family: 'Segoe UI', Arial; margin: 40px; background-color: #f4f4f9; }
        .container { background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        table { width: 100%; border-collapse: collapse; margin-top: 20px; }
        th, td { padding: 12px; border: 1px solid #ddd; text-align: left; }
        th { background-color: #2c3e50; color: white; }
        tr:nth-child(even) { background-color: #f9f9f9; }
        .status-success { color: #27ae60; font-weight: bold; }
        .status-failed { color: #c0392b; font-weight: bold; }
        .latency-badge { background: #eee; padding: 2px 5px; border-radius: 3px; font-family: monospace; }
    </style>
</head>
<body>
    <div class="container">
        <h2>Context-Aware Remediation History</h2>
        <table>
            <tr>
                <th>Time</th>
                <th>Alert</th>
                <th>Context</th>
                <th>Decision</th>
                <th>Latency (Response Time)</th>
                <th>Ansible Status</th>
            </tr>
            {% for item in history %}
            <tr>
                <td>{{ item.time }}</td>
                <td><strong>{{ item.alert }}</strong></td>
                <td>{{ item.env }} / {{ 'WorkDay' if item.work_hour == 1 else 'Night/Weekend' }}</td>
                <td><code>{{ item.action }}</code></td>
                <td><span class="latency-badge">{{ item.latency }}s</span></td>
                <td class="{{ 'status-success' if 'Success' in item.status else 'status-failed' }}">{{ item.status }}</td>
            </tr>
            {% endfor %}
        </table>
    </div>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE, history=reversed(remediation_history))

@app.route('/webhook', methods=['POST'])
def webhook():
    start_time = time.time()
    data = request.json
    now = datetime.now()
    is_work_hour = 1 if (now.weekday() < 5 and 9 <= now.hour < 17) else 0

    for alert in data.get('alerts', []):
        try:
            a_name = alert['labels'].get('alertname')
            env = alert['labels'].get('environment', 'production')
            sev = alert['labels'].get('severity', 'critical')

            action_playbook = decide_action(a_name, env, sev, is_work_hour)
            
            # Print decision metrics directly to stdout logs
            print(f"[{now.strftime('%H:%M:%S')}] Received: {a_name} | Action: {action_playbook}")
            
            status = run_ansible(action_playbook)
            latency = round(time.time() - start_time, 4)
            
            remediation_history.append({
                "time": now.strftime("%H:%M:%S"),
                "alert": a_name,
                "env": env,
                "work_hour": is_work_hour,
                "action": action_playbook,
                "latency": latency,
                "status": status
            })
            if len(remediation_history) > 15: remediation_history.pop(0)

        except Exception as e:
            print(f"Error: {e}")

    return jsonify({"status": "processed"}), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)