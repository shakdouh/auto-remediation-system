import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
import joblib

# 1. تحميل البيانات
df = pd.read_csv('dataset.csv')

# 2. تحويل النصوص إلى أرقام
encoders = {}
for col in ['alert_name', 'environment', 'severity']:
    le = LabelEncoder()
    df[col] = le.fit_transform(df[col])
    encoders[col] = le

action_le = LabelEncoder()
df['action'] = action_le.fit_transform(df['action'])

# 3. تدريب النموذج
X = df[['alert_name', 'environment', 'severity', 'is_work_hour']]
y = df['action']

model = RandomForestClassifier(n_estimators=10, random_state=42)
model.fit(X, y)

# 4. حفظ النموذج والمحولات
joblib.dump(model, 'remediation_model.pkl')
joblib.dump(encoders, 'encoders.joblib')
joblib.dump(action_le, 'action_le.joblib')

print("Model trained successfully!")
