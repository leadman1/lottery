# -*- coding: utf-8 -*-
"""重启后端服务"""
import subprocess
import time
import os

# 关闭现有进程
os.system('taskkill /F /IM python.exe 2>nul')

time.sleep(2)

# 启动新进程
subprocess.Popen(
    ['python', '-m', 'uvicorn', 'app.main:app', '--host', '0.0.0.0', '--port', '8000'],
    cwd=r'e:\AI编程\彩票系统V1.0（qoder）\backend',
    creationflags=subprocess.CREATE_NO_WINDOW
)
print("后端已重启")
