from flask import Flask, request, jsonify, render_template_string
import subprocess
import joblib
import pandas as pd
from datetime import datetime
import os
import time

app = Flask(__name__)

# قائمة لحفظ سجل العمليات وعرضها في الواجهة
remediation_history = []

# تحميل النموذج والمحولات
MODEL_PATH = 'remediation_model.pkl'
if os.path.exists(MODEL_PATH):
    model = joblib.load(MODEL_PATH)
    encoders = joblib.load('encoders.joblib')
    action_le = joblib.load('action_le.joblib')
else:
    print("Warning: Model file not found.")

def run_ansible(playbook):
    try:
        subprocess.run(["ansible-playbook", "-i", "ansible/hosts", playbook], check=True)
        return "Success"
    except Exception as e:
        return f"Failed: {str(e)}"

# صفحة الواجهة البسيطة (HTML Template)
HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Auto-Remediation Dashboard</title>
    <style>
        body { font-family: Arial; margin: 40px; background-color: #f4f4f9; }
        table { width: 100%; border-collapse: collapse; background: white; }
        th, td { padding: 12px; border: 1px solid #ddd; text-align: left; }
        th { background-color: #007bff; color: white; }
        tr:nth-child(even) { background-color: #f2f2f2; }
        .success { color: green; font-weight: bold; }
        .failed { color: red; font-weight: bold; }
        <meta http-equiv="refresh" content="5">
    </style>
</head>
<body>
    <h2>DevOps Auto-Remediation System - Recent Actions</h2>
    <table>
        <tr>
            <th>Timestamp</th>
            <th>Alert Name</th>
            <th>Context (Env/WorkHour)</th>
            <th>Action Taken (AI Decision)</th>
            <th>Ansible Status</th>
        </tr>
        {% for item in history %}
        <tr>
            <td>{{ item.time }}</td>
            <td>{{ item.alert }}</td>
            <td>{{ item.env }} / {{ 'Yes' if item.work_hour == 1 else 'No' }}</td>
            <td>{{ item.action }}</td>
            <td class="{{ 'success' if 'Success' in item.status else 'failed' }}">{{ item.status }}</td>
        </tr>
        {% endfor %}
    </table>
</body>
</html>
"""

@app.route('/')
def index():
    # عرض الواجهة عند الدخول للموقع
    return render_template_string(HTML_TEMPLATE, history=reversed(remediation_history))

@app.route('/webhook', methods=['POST'])
def webhook():
    data = request.json
    now = datetime.now()
    is_work_hour = 1 if (now.weekday() < 5 and 9 <= now.hour < 17) else 0

    for alert in data.get('alerts', []):
        try:
            a_name = alert['labels'].get('alertname')
            env = alert['labels'].get('environment', 'N/A')
            sev = alert['labels'].get('severity', 'N/A')

            # التنبؤ
            a_idx = encoders['alert_name'].transform([a_name])[0]
            env_idx = encoders['environment'].transform([env])[0]
            sev_idx = encoders['severity'].transform([sev])[0]
            
            features = pd.DataFrame([[a_idx, env_idx, sev_idx, is_work_hour]], 
                                    columns=['alert_name', 'environment', 'severity', 'is_work_hour'])
            
            prediction = model.predict(features)
            action_playbook = action_le.inverse_transform(prediction)[0]

            # تنفيذ الأكشن وحفظ النتيجة
            status = run_ansible(action_playbook)
            
            # إضافة السجل للقائمة
            remediation_history.append({
                "time": now.strftime("%Y-%m-%d %H:%M:%S"),
                "alert": a_name,
                "env": env,
                "work_hour": is_work_hour,
                "action": action_playbook,
                "status": status
            })
            if len(remediation_history) > 10: remediation_history.pop(0)

        except Exception as e:
            print(f"Error: {e}")

    return jsonify({"status": "success"}), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
