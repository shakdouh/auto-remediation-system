from flask import Flask, request, jsonify
import subprocess
import joblib
import numpy as np
from datetime import datetime
import os

app = Flask(__name__)

# تحميل النموذج والمحولات عند بدء التشغيل
MODEL_PATH = 'remediation_model.pkl'

if os.path.exists(MODEL_PATH):
    model = joblib.load(MODEL_PATH)
    encoders = joblib.load('encoders.joblib')
    action_le = joblib.load('action_le.joblib')
else:
    print("Warning: Model file not found. Please run train_model.py first.")

def run_ansible(playbook):
    try:
        subprocess.run(["ansible-playbook", "-i", "ansible/hosts", playbook], check=True)
        print(f"Successfully finished {playbook}")
    except Exception as e:
        print(f"Ansible Error: {e}")

@app.route('/webhook', methods=['POST'])
def webhook():
    data = request.json
    now = datetime.now()
    # تحديد وقت الدوام: الاثنين-الجمعة ومن 9-17
    is_work_hour = 1 if (now.weekday() < 5 and 9 <= now.hour < 17) else 0

    for alert in data.get('alerts', []):
        try:
            # استخراج القيم من التنبيه
            a_name = alert['labels'].get('alertname')
            env = alert['labels'].get('environment')
            sev = alert['labels'].get('severity')

            # تحويل القيم باستخدام المحولات التي تدرب عليها المودل
            a_idx = encoders['alert_name'].transform([a_name])[0]
            env_idx = encoders['environment'].transform([env])[0]
            sev_idx = encoders['severity'].transform([sev])[0]

            # التنبؤ بالأكشن
            features = [[a_idx, env_idx, sev_idx, is_work_hour]]
            prediction = model.predict(features)
            action_playbook = action_le.inverse_transform(prediction)[0]

            print(f"AI Decision: {action_playbook} (Context: WorkHour={is_work_hour})")
            run_ansible(action_playbook)

        except Exception as e:
            print(f"Error processing alert: {e}")

    return jsonify({"status": "success"}), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
