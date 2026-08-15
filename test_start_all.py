# -*- coding: utf-8 -*-
"""测试一键启动全部功能"""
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

base_dir = "e:\\AI编程\\彩票系统V1.0（qoder）"
backend_dir = os.path.join(base_dir, "backend")
frontend_dir = os.path.join(base_dir, "frontend")
python_exe = "python"

print("=" * 50)
print("一键启动全部测试")
print("=" * 50)

# 启动后端
print("\n[1] 启动后端服务...")
if check_port("127.0.0.1", 8000):
    print("    后端已在运行")
else:
    cmd = ['cmd', '/c', f'chcp 65001 >nul && {python_exe} -m uvicorn app.main:app --host 0.0.0.0 --port 8000']
    proc = subprocess.Popen(cmd, cwd=backend_dir, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, shell=False)
    print(f"    进程PID: {proc.pid}")
    
    for i in range(30):
        if check_port("127.0.0.1", 8000):
            print(f"    后端启动成功! 耗时: {i*0.5}秒")
            break
        time.sleep(0.5)
    else:
        print("    后端启动超时!")

time.sleep(2)

# 启动前端
print("\n[2] 启动前端服务...")
found_port = None
for port in [5173, 5174, 5175, 3000]:
    if check_port("127.0.0.1", port):
        found_port = port
        print(f"    前端已在运行 (端口{port})")
        break

if not found_port:
    cmd = ['cmd', '/c', f'chcp 65001 >nul && cd /d {frontend_dir} && npm run dev']
    proc = subprocess.Popen(cmd, cwd=frontend_dir, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, shell=False)
    print(f"    进程PID: {proc.pid}")
    
    for i in range(60):
        for p in [5173, 5174, 5175, 3000]:
            if check_port("127.0.0.1", p):
                found_port = p
                print(f"    前端启动成功! 端口: {p}, 耗时: {i*0.5}秒")
                break
        if found_port:
            break
        time.sleep(0.5)
    else:
        print("    前端启动超时!")

# 验证
print("\n" + "=" * 50)
print("启动结果:")
print(f"  后端: {'运行中' if check_port('127.0.0.1', 8000) else '未运行'}")
if found_port:
    print(f"  前端: 运行中 (端口{found_port})")
else:
    print(f"  前端: 未运行")
print("=" * 50)
