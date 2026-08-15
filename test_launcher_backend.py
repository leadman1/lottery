# -*- coding: utf-8 -*-
"""测试启动器后端启动功能"""
import subprocess
import time
import socket
import os

def check_port(host, port, timeout=1):
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        result = sock.connect_ex((host, port))
        sock.close()
        return result == 0
    except:
        return False

# 测试后端启动
backend_dir = "e:\\AI编程\\彩票系统V1.0（qoder）\\backend"
python_exe = "python"  # 或 sys.executable

print("正在启动后端...")
cmd = ['cmd', '/c', f'chcp 65001 >nul && {python_exe} -m uvicorn app.main:app --host 0.0.0.0 --port 8000']

proc = subprocess.Popen(
    cmd,
    cwd=backend_dir,
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    bufsize=1,
    shell=False
)

print(f"进程PID: {proc.pid}")

# 等待启动
for i in range(30):
    if check_port("127.0.0.1", 8000):
        print(f"后端启动成功! 耗时: {i*0.5}秒")
        break
    time.sleep(0.5)
else:
    print("后端启动超时!")
    # 读取输出
    proc.terminate()
    output = proc.stdout.read().decode('utf-8', errors='replace')
    print("输出:", output[:500])

print("测试完成")
