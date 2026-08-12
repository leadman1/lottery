"""
彩票预测系统一键启动器
修复版 - 支持检测已运行服务、修复编码问题、防重复启动
"""
import tkinter as tk
from tkinter import ttk, scrolledtext
import subprocess
import threading
import os
import sys
import time
import socket

# 设置环境变量解决编码问题
os.environ['PYTHONIOENCODING'] = 'utf-8'
os.environ['NODE_ENV'] = 'development'


class ServerLauncher:
    def __init__(self):
        self.backend_process = None
        self.frontend_process = None
        self.backend_running = False  # 标记外部已启动的服务
        self.frontend_running = False
        self._launcher_processes = set()  # 记录启动器自己启动的进程PID
        
        # 获取脚本所在目录
        self.base_dir = os.path.dirname(os.path.abspath(sys.argv[0]))
        
        # 创建主窗口
        self.root = tk.Tk()
        self.root.title("彩票预测系统 - 一键启动")
        self.root.geometry("620x500")
        self.root.resizable(False, False)
        
        # 设置样式
        self.style = ttk.Style()
        self.style.configure("Title.TLabel", font=("微软雅黑", 16, "bold"))
        self.style.configure("Status.TLabel", font=("微软雅黑", 10))
        self.style.configure("Success.TLabel", foreground="#52c41a", font=("微软雅黑", 10))
        self.style.configure("Warning.TLabel", foreground="#faad14", font=("微软雅黑", 10))
        self.style.configure("Error.TLabel", foreground="#ff4d4f", font=("微软雅黑", 10))
        
        self._create_widgets()
        
        # 初始化时检测已有服务
        self.root.after(500, self._check_existing_services)
        
        # 注册关闭回调
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
    def _create_widgets(self):
        # 标题
        title_frame = ttk.Frame(self.root)
        title_frame.pack(pady=15)
        ttk.Label(title_frame, text="彩票预测系统", style="Title.TLabel").pack()
        
        # 后端服务
        backend_frame = ttk.LabelFrame(self.root, text="后端服务 (FastAPI)", padding=10)
        backend_frame.pack(fill="x", padx=20, pady=5)
        
        self.backend_status = ttk.Label(backend_frame, text="● 检测中...", style="Status.TLabel")
        self.backend_status.pack(side="left")
        
        self.backend_btn = ttk.Button(backend_frame, text="启动后端", command=self.toggle_backend, state="disabled")
        self.backend_btn.pack(side="right")
        
        # 前端服务
        frontend_frame = ttk.LabelFrame(self.root, text="前端服务 (Vite)", padding=10)
        frontend_frame.pack(fill="x", padx=20, pady=5)
        
        self.frontend_status = ttk.Label(frontend_frame, text="● 检测中...", style="Status.TLabel")
        self.frontend_status.pack(side="left")
        
        self.frontend_btn = ttk.Button(frontend_frame, text="启动前端", command=self.toggle_frontend, state="disabled")
        self.frontend_btn.pack(side="right")
        
        # 端口信息
        info_frame = ttk.Frame(self.root)
        info_frame.pack(fill="x", padx=20, pady=5)
        ttk.Label(info_frame, text="后端: 8000  |  前端: 5173", foreground="#888").pack(side="left")
        ttk.Button(info_frame, text="刷新检测", command=self._check_existing_services).pack(side="right")
        
        # 一键启动按钮
        btn_frame = ttk.Frame(self.root)
        btn_frame.pack(pady=15)
        
        self.start_all_btn = ttk.Button(btn_frame, text="一键启动全部", 
                                        command=self.start_all, width=18)
        self.start_all_btn.pack(side="left", padx=5)
        
        self.stop_all_btn = ttk.Button(btn_frame, text="全部停止", 
                                       command=self.stop_all, width=18, state="disabled")
        self.stop_all_btn.pack(side="left", padx=5)
        
        # 日志输出
        log_frame = ttk.LabelFrame(self.root, text="运行日志", padding=10)
        log_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=14, font=("Consolas", 9))
        self.log_text.pack(fill="both", expand=True)
        
        # 访问链接
        link_frame = ttk.Frame(self.root)
        link_frame.pack(pady=10)
        
        self.link_label = ttk.Label(link_frame, text="", foreground="#1890ff", font=("微软雅黑", 10))
        self.link_label.pack()
        
    def log(self, msg):
        """添加日志"""
        def _add():
            self.log_text.insert(tk.END, f"[{time.strftime('%H:%M:%S')}] {msg}\n")
            self.log_text.see(tk.END)
        self.root.after(0, _add)
        
    def _check_port(self, host, port, timeout=1):
        """检测端口是否被占用"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            result = sock.connect_ex((host, port))
            sock.close()
            return result == 0
        except:
            return False
            
    def _check_existing_services(self):
        """检测已有的服务"""
        # 检测后端
        backend_already_running = self._check_port("127.0.0.1", 8000)
        if backend_already_running:
            self.backend_running = True
            self.backend_status.config(text="● 已运行 (8000)", style="Success.TLabel")
            self.backend_btn.config(text="使用中", state="disabled")
            self.log("[检测] 后端服务已在运行 (端口8000)")
        else:
            self.backend_running = False
            self.backend_status.config(text="● 停止", style="Error.TLabel")
            self.backend_btn.config(text="启动后端", state="normal")
            
        # 检测前端
        found_port = None
        for port in [5173, 5174, 5175, 3000]:
            if self._check_port("127.0.0.1", port):
                found_port = port
                break
                
        if found_port:
            self.frontend_running = True
            self.frontend_status.config(text=f"● 已运行 ({found_port})", style="Success.TLabel")
            self.frontend_btn.config(text="使用中", state="disabled")
            self.log(f"[检测] 前端服务已在运行 (端口{found_port})")
            self._update_link(port=found_port)
        else:
            self.frontend_running = False
            self.frontend_status.config(text="● 停止", style="Error.TLabel")
            self.frontend_btn.config(text="启动前端", state="normal")
            self._update_link()
            
        # 更新按钮状态
        self._update_btn_state()
        
    def toggle_backend(self):
        if self.backend_process:
            self.stop_backend()
        elif self.backend_running:
            # 外部启动的服务，不能通过启动器停止
            self.log("[提示] 后端由外部启动，请手动停止")
        else:
            self.start_backend()
            
    def toggle_frontend(self):
        if self.frontend_process:
            self.stop_frontend()
        elif self.frontend_running:
            # 外部启动的服务，不能通过启动器停止
            self.log("[提示] 前端由外部启动，请手动停止")
        else:
            self.start_frontend()
            
    def get_python_exe(self):
        """获取Python解释器路径"""
        return sys.executable
        
    def read_logs(self, process, prefix):
        """读取进程日志（后台运行，不影响主流程）"""
        try:
            for line in iter(process.stdout.readline, ''):
                if not line:
                    break
                try:
                    # 使用errors='replace'处理编码问题
                    line_str = line.decode('utf-8', errors='replace').strip()
                    if line_str:
                        self.root.after(0, lambda l=line_str: self.log_text.insert(tk.END, f"[{prefix}] {l}\n"))
                        self.root.after(0, lambda: self.log_text.see(tk.END))
                except Exception:
                    pass
        except Exception:
            pass
            
    def start_backend(self):
        """启动后端服务"""
        backend_dir = os.path.join(self.base_dir, "backend")
        
        if not os.path.exists(backend_dir):
            self.log(f"错误: 后端目录不存在")
            return
            
        # 检查端口
        if self._check_port("127.0.0.1", 8000):
            self.log("后端服务已在运行，跳过启动")
            self.backend_running = True
            self._backend_started()
            return
            
        python_exe = self.get_python_exe()
        
        def run():
            try:
                self.log("正在启动后端服务...")
                
                # 使用 shell=True 让进程独立运行
                cmd = [python_exe, "-m", "uvicorn", "app.main:app", "--reload", "--port", "8000"]
                cmd_str = subprocess.list2cmdline(cmd)
                
                self.backend_process = subprocess.Popen(
                    cmd_str,
                    cwd=backend_dir,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    bufsize=0,
                    shell=True,
                    creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == 'win32' else 0,
                    env={**os.environ, "PYTHONIOENCODING": "utf-8"}
                )
                self._launcher_processes.add(self.backend_process.pid)
                
                # 等待服务启动
                for _ in range(60):
                    if self._check_port("127.0.0.1", 8000):
                        self.root.after(0, self._backend_started)
                        # 在后台线程中读取日志
                        threading.Thread(target=self.read_logs, args=(self.backend_process, "后端"), daemon=True).start()
                        return
                    time.sleep(0.5)
                    
                self.root.after(0, lambda: self.log("后端启动超时"))
                self.root.after(0, self._backend_stopped)
                
            except Exception as e:
                self.root.after(0, lambda: self.log(f"后端启动失败: {e}"))
                self.root.after(0, self._backend_stopped)
                
        threading.Thread(target=run, daemon=True).start()
        
    def _backend_started(self):
        self.backend_status.config(text="● 运行中", style="Success.TLabel")
        self.backend_btn.config(text="停止后端")
        self.log("后端服务已启动 (http://localhost:8000)")
        self._update_link()
        self._update_btn_state()
        
    def stop_backend(self):
        if self.backend_process:
            try:
                self.backend_process.terminate()
                self.backend_process.wait(timeout=3)
            except:
                self.backend_process.kill()
            self._launcher_processes.discard(self.backend_process.pid)
            self.backend_process = None
        self.backend_running = False
        self._backend_stopped()
        self.log("后端服务已停止")
        
    def _backend_stopped(self):
        self.backend_status.config(text="● 停止", style="Error.TLabel")
        self.backend_btn.config(text="启动后端")
        self._update_link()
        self._update_btn_state()
        
    def start_frontend(self):
        """启动前端服务"""
        frontend_dir = os.path.join(self.base_dir, "frontend")
        
        if not os.path.exists(frontend_dir):
            self.log(f"错误: 前端目录不存在")
            return
            
        # 检查端口
        for port in [5173, 5174, 5175, 3000]:
            if self._check_port("127.0.0.1", port):
                self.log(f"前端服务已在运行，跳过启动 (端口{port})")
                self.frontend_running = True
                self._frontend_started(port)
                return
            
        def run():
            try:
                self.log("正在启动前端服务...")
                
                # 使用cmd执行npm命令，设置编码
                cmd = f'cmd /c "chcp 65001 >nul && cd /d {frontend_dir} && npm run dev"'
                
                self.frontend_process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    bufsize=0,
                    shell=True,
                    creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == 'win32' else 0,
                    env={**os.environ, "NODE_ENV": "development"}
                )
                self._launcher_processes.add(self.frontend_process.pid)
                
                # 等待服务启动（尝试多个端口）
                found_port = None
                for _ in range(120):
                    for p in [5173, 5174, 5175, 3000]:
                        if self._check_port("127.0.0.1", p):
                            found_port = p
                            break
                    if found_port:
                        break
                    time.sleep(0.5)
                    
                if found_port:
                    self.root.after(0, lambda: self._frontend_started(found_port))
                    threading.Thread(target=self.read_logs, args=(self.frontend_process, "前端"), daemon=True).start()
                else:
                    self.root.after(0, lambda: self.log("前端启动超时"))
                    self.root.after(0, self._frontend_stopped)
                    
            except Exception as e:
                self.root.after(0, lambda: self.log(f"前端启动失败: {e}"))
                self.root.after(0, self._frontend_stopped)
                
        threading.Thread(target=run, daemon=True).start()
        
    def _frontend_started(self, port=5173):
        self.frontend_status.config(text=f"● 运行中 ({port})", style="Success.TLabel")
        self.frontend_btn.config(text="停止前端")
        self.log(f"前端服务已启动 (http://localhost:{port})")
        self._update_link(port)
        self._update_btn_state()
        
    def stop_frontend(self):
        if self.frontend_process:
            try:
                self.frontend_process.terminate()
                self.frontend_process.wait(timeout=3)
            except:
                self.frontend_process.kill()
            self._launcher_processes.discard(self.frontend_process.pid)
            self.frontend_process = None
        self.frontend_running = False
        self._frontend_stopped()
        self.log("前端服务已停止")
        
    def _frontend_stopped(self):
        self.frontend_status.config(text="● 停止", style="Error.TLabel")
        self.frontend_btn.config(text="启动前端")
        self._update_link()
        self._update_btn_state()
        
    def start_all(self):
        """一键启动全部"""
        # 先检查是否有服务在运行
        if self._check_port("127.0.0.1", 8000):
            self.log("后端已在运行")
            self.backend_running = True
            self._backend_started()
        else:
            self.start_backend()
            
        time.sleep(2)
        
        if self._check_port("127.0.0.1", 5173):
            self.log("前端已在运行")
            self.frontend_running = True
            self._frontend_started(5173)
        else:
            self.start_frontend()
        
    def stop_all(self):
        """全部停止 - 只停止启动器启动的进程"""
        self.stop_backend()
        time.sleep(1)
        self.stop_frontend()
        
    def _update_link(self, port=None):
        """更新访问链接"""
        backend_ok = self.backend_process or self.backend_running
        frontend_ok = self.frontend_process or self.frontend_running
        
        if frontend_ok:
            actual_port = port or 5173
            self.link_label.config(text=f"访问地址: http://localhost:{actual_port}")
        elif backend_ok:
            self.link_label.config(text="后端API: http://localhost:8000/docs")
        else:
            self.link_label.config(text="")
            
    def _update_btn_state(self):
        """更新按钮状态"""
        any_running = (self.backend_process or self.backend_running or 
                       self.frontend_process or self.frontend_running)
        
        self.stop_all_btn.config(state="normal" if any_running else "disabled")
        self.start_all_btn.config(state="disabled" if any_running else "normal")
        self.backend_btn.config(state="normal")
        self.frontend_btn.config(state="normal")
        
    def run(self):
        """运行程序"""
        self.log("=" * 50)
        self.log("彩票预测系统启动器 v2.2")
        self.log(f"工作目录: {self.base_dir}")
        self.log("=" * 50)
        self.log("正在检测已有服务...")
        self.root.after(1000, lambda: self.log("点击「一键启动全部」开始服务"))
        self.root.mainloop()
        
    def on_closing(self):
        """关闭时清理进程"""
        self.stop_all()
        self.root.destroy()


if __name__ == "__main__":
    app = ServerLauncher()
    app.run()
