"""启动后端服务"""
import subprocess
import sys
import time
import os

os.chdir(r"e:\AI编程\彩票系统V1.0（qoder）\backend")

# 启动后端
print("Starting backend...")
proc = subprocess.Popen(
    [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"],
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    creationflags=subprocess.CREATE_NEW_CONSOLE if sys.platform == 'win32' else 0
)

# 等待启动
time.sleep(5)

print(f"Backend started with PID: {proc.pid}")
print("Testing API...")

# 测试API
import requests
try:
    response = requests.post('http://localhost:8000/api/predictions/predict-all', timeout=120)
    print(f'Status: {response.status_code}')
    data = response.json()
    predictions = data.get('predictions', [])
    print(f'Predictions count: {len(predictions)}')
    if predictions:
        p = predictions[0]
        print(f'Sample: ev={p.get("ev")}, ev_pass={p.get("ev_pass")}')
except Exception as e:
    print(f'Error: {e}')

input("Press Enter to exit...")
