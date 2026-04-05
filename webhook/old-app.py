from flask import Flask, request, jsonify
import subprocess
from datetime import datetime

app = Flask(__name__)

def is_business_hours():
    # ساعات الدوام: من الاثنين للجمعة، من 9 صباحاً حتى 5 مساءً
    now = datetime.now()
    is_weekday = now.weekday() < 5
    is_hours = 9 <= now.hour < 17
    return is_weekday and is_hours

@app.route('/webhook', methods=['POST'])
def webhook():
    data = request.json
    business_hours = is_business_hours()
    
    for alert in data.get('alerts', []):
        labels = alert['labels']
        name = labels.get('alertname')
        env = labels.get('environment')
        severity = labels.get('severity')
        
        print(f"--- New Alert: {name} | Env: {env} | Severity: {severity} | Business Hours: {business_hours} ---")

        # منطق اتخاذ القرار الشامل (Decision Matrix)
        action_playbook = None

        if name == "HighCpuUsage":
            if env == "production":
                action_playbook = "ansible/scale_up.yml" if business_hours else "ansible/restart_service.yml"
            else:
                action_playbook = "ansible/clear_cache.yml"

        elif name == "ServiceDown":
            if severity == "critical":
                action_playbook = "ansible/restart_service.yml"
            
        elif name == "DiskSpaceLow":
            if env == "production":
                action_playbook = "ansible/cleanup_logs.yml"
            else:
                # في staging قد نكتفي بالتنبيه فقط
                action_playbook = "ansible/notify_admin.yml"

        # تنفيذ الإجراء إذا وجد
        if action_playbook:
            print(f"Executing: {action_playbook}")
            run_ansible(action_playbook)
        else:
            print("Action: Manual intervention required (No auto-remediation defined).")

    return jsonify({"status": "processed"}), 200

def run_ansible(playbook):
    try:
        subprocess.run(["ansible-playbook","-i", "ansible/hosts", playbook], check=True)
        print(f"Successfully finished {playbook}")
    except Exception as e:
        print(f"Ansible Error: {e}")

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
