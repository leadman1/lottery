# -*- coding: utf-8 -*-
import subprocess, time, os, sys

# 杀死端口 8000 上的所有进程
print("查找占用端口 8000 的进程...")
out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True, timeout=15).stdout

pids = []
for line in out.splitlines():
    if ":8000" in line and "LISTENING" in line:
        pid = line.split()[-1]
        if pid.isdigit() and pid not in pids:
            pids.append(pid)

print(f"找到 {len(pids)} 个进程: {pids}")

for pid in pids:
    try:
        result = subprocess.run(["taskkill", "/PID", pid, "/F"], capture_output=True, timeout=10)
        if result.returncode == 0:
            print(f"已杀死 PID {pid}")
        else:
            print(f"杀死 PID {pid} 失败: {result.stderr.decode('utf-8', errors='replace')[:100]}")
    except Exception as e:
        print(f"杀死 PID {pid} 出错: {e}")

print("等待 3 秒...")
time.sleep(3)

# 启动新的后端
print("启动后端服务...")
backend_dir = r"e:\AI编程\彩票系统V1.0（qoder）\backend"
log_file = os.path.join(backend_dir, "backend_restart.log")

env = os.environ.copy()
env["PYTHONUTF8"] = "1"

proc = subprocess.Popen(
    [sys.executable, "-m", "uvicorn", "app.main:app", "--reload", "--port", "8000"],
    cwd=backend_dir,
    env=env,
    stdout=open(log_file, "w", encoding="utf-8", buffering=1),
    stderr=subprocess.STDOUT,
    creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
)

print(f"后端已启动 PID={proc.pid}")
print("等待 10 秒让服务完全启动...")
time.sleep(10)

# 验证
import urllib.request
try:
    with urllib.request.urlopen("http://localhost:8000/api/teams", timeout=5) as r:
        print(f"后端验证成功: HTTP {r.status}")
except Exception as e:
    print(f"后端验证失败: {e}")

print("完成!")
