from flask import Flask, request, jsonify
import subprocess
import joblib
import numpy as np
import pandas as pd
from datetime import datetime
import os
import time

app = Flask(__name__)

# تحميل النموذج والمحولات عند بدء التشغيل
MODEL_PATH = 'remediation_model.pkl'

if os.path.exists(MODEL_PATH):
    model = joblib.load(MODEL_PATH)
    encoders = joblib.load('encoders.joblib')
    action_le = joblib.load('action_le.joblib')
    print("Model and Encoders loaded successfully.")
else:
    print("Warning: Model file not found. Please run train_model.py first.")

def run_ansible(playbook):
    try:
        # تشغيل Ansible باستخدام ملف الـ hosts
        subprocess.run(["ansible-playbook", "-i", "ansible/hosts", playbook], check=True)
        print(f"Successfully finished {playbook}")
    except Exception as e:
        print(f"Ansible Error: {e}")

@app.route('/webhook', methods=['POST'])
def webhook():
    # 1. تسجيل وقت بداية العملية لقياس زمن الاستجابة
    start_time = time.time()
    
    data = request.json
    now = datetime.now()
    
    # 2. تحديد السياق الزمني (Context): وقت الدوام (الاثنين-الجمعة، 9-17)
    is_work_hour = 1 if (now.weekday() < 5 and 9 <= now.hour < 17) else 0

    results = []
    for alert in data.get('alerts', []):
        try:
            # استخراج القيم من التنبيه
            a_name = alert['labels'].get('alertname')
            env = alert['labels'].get('environment')
            sev = alert['labels'].get('severity')

            # تحويل القيم النصية إلى أرقام باستخدام المحولات
            a_idx = encoders['alert_name'].transform([a_name])[0]
            env_idx = encoders['environment'].transform([env])[0]
            sev_idx = encoders['severity'].transform([sev])[0]

            # 3. تحويل المدخلات إلى DataFrame بأسماء الأعمدة الصحيحة لإزالة التحذيرات
            features = pd.DataFrame(
                [[a_idx, env_idx, sev_idx, is_work_hour]], 
                columns=['alert_name', 'environment', 'severity', 'is_work_hour']
            )

            # 4. التنبؤ بالأكشن باستخدام المودل
            prediction = model.predict(features)
            action_playbook = action_le.inverse_transform(prediction)[0]

            print(f"--- AI Decision: {action_playbook} ---")
            print(f"Context: Time={now.strftime('%H:%M')}, WorkHour={is_work_hour}")
            
            # تنفيذ الحل
            run_ansible(action_playbook)
            results.append({"alert": a_name, "action": action_playbook})

        except Exception as e:
            print(f"Error processing alert: {e}")
            results.append({"alert": "unknown", "error": str(e)})

    # 5. حساب زمن الاستجابة الكلي (Decision Latency)
    duration = time.time() - start_time
    print(f"Total Decision Latency: {duration:.4f} seconds")

    return jsonify({
        "status": "success", 
        "latency": f"{duration:.4f}s",
        "processed_alerts": results
    }), 200

if __name__ == '__main__':
    # تشغيل السيرفر على جميع العناوين داخل الحاوية على المنفذ 5000
    app.run(host='0.0.0.0', port=5000)
