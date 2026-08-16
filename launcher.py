"""
彩票预测系统一键启动器
修复版 - 支持检测已运行服务、修复编码问题、防重复启动
增强版 - 添加详细日志记录和错误诊断
"""
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import subprocess
import threading
import os
import sys
import time
import socket
import traceback
import datetime
import shutil

# 设置环境变量解决编码问题
os.environ['PYTHONIOENCODING'] = 'utf-8'
os.environ['NODE_ENV'] = 'development'

# 前端开发服务器候选端口（必须与 frontend/vite.config.ts 的 port 保持一致，默认 5177）
FRONTEND_PORTS = [5177, 5173, 5174, 5175, 3000]


class ServerLauncher:
    def __init__(self):
        self.backend_process = None
        self.frontend_process = None
        self.backend_running = False  # 标记外部已启动的服务
        self.frontend_running = False
        self._launcher_processes = set()  # 记录启动器自己启动的进程PID
        
        # 获取脚本所在目录
        self.base_dir = os.path.dirname(os.path.abspath(sys.argv[0]))
        
        # 设置日志文件路径
        self.log_file = os.path.join(self.base_dir, "launcher.log")
        self.error_log_file = os.path.join(self.base_dir, "launcher_error.log")
        
        # 初始化日志
        self._init_logging()
        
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
        
    def _init_logging(self):
        """初始化日志记录"""
        # 写入启动日志
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"\n{'='*60}\n启动器启动: {timestamp}\nPython: {sys.version}\n工作目录: {self.base_dir}\n{'='*60}\n"
        self._write_log(log_entry)
        
    def _write_log(self, msg):
        """写入日志文件"""
        try:
            with open(self.log_file, 'a', encoding='utf-8') as f:
                f.write(msg)
        except Exception as e:
            print(f"写入日志失败: {e}")
            
    def _write_error_log(self, msg, exc_info=None):
        """写入错误日志"""
        try:
            timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            with open(self.error_log_file, 'a', encoding='utf-8') as f:
                f.write(f"\n{'='*60}\n错误时间: {timestamp}\n")
                f.write(f"错误信息: {msg}\n")
                if exc_info:
                    f.write(f"详细堆栈:\n{traceback.format_exc()}\n")
                f.write(f"{'='*60}\n")
        except Exception as e:
            print(f"写入错误日志失败: {e}")
    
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
        ttk.Label(info_frame, text="后端: 8000  |  前端: 5177", foreground="#888").pack(side="left")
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
        
        # 日志操作按钮
        log_btn_frame = ttk.Frame(log_frame)
        log_btn_frame.pack(fill="x", pady=(0, 5))
        ttk.Button(log_btn_frame, text="查看完整日志", command=self._view_full_log).pack(side="left")
        ttk.Button(log_btn_frame, text="清除日志", command=self._clear_log).pack(side="right")
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=12, font=("Consolas", 9))
        self.log_text.pack(fill="both", expand=True)
        
        # 访问链接
        link_frame = ttk.Frame(self.root)
        link_frame.pack(pady=10)
        
        self.link_label = ttk.Label(link_frame, text="", foreground="#1890ff", font=("微软雅黑", 10))
        self.link_label.pack()
        
    def _view_full_log(self):
        """查看完整日志文件"""
        try:
            # 打开日志文件
            os.startfile(self.log_file)
        except Exception as e:
            self.log(f"无法打开日志文件: {e}")
            
    def _clear_log(self):
        """清除日志显示"""
        self.log_text.delete(1.0, tk.END)
        self.log("日志已清除（文件未删除）")
        
    def log(self, msg):
        """添加日志"""
        log_entry = f"[{time.strftime('%H:%M:%S')}] {msg}"
        self._write_log(log_entry + "\n")
        
        def _add():
            self.log_text.insert(tk.END, log_entry + "\n")
            self.log_text.see(tk.END)
        self.root.after(0, _add)
        
    def log_error(self, msg, exc_info=True):
        """添加错误日志"""
        self._write_error_log(msg, exc_info if exc_info else None)
        self.log(f"[错误] {msg}")
        
        # 弹出错误提示
        error_detail = f"{msg}\n\n详细错误已保存到:\n{self.error_log_file}"
        self.root.after(100, lambda: messagebox.showerror("启动失败", error_detail))
        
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
        for port in FRONTEND_PORTS:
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
        """获取Python解释器路径。

        打包成 .exe 后 sys.executable 指向启动器自身，无法用于 `-m uvicorn`，
        必须在系统里另行查找真正的 Python 解释器。
        """
        if getattr(sys, 'frozen', False):
            # 1) 优先读取用户自定义路径（项目根目录下的 python_path.txt，单行绝对路径）
            cfg = os.path.join(self.base_dir, "python_path.txt")
            if os.path.exists(cfg):
                try:
                    with open(cfg, 'r', encoding='utf-8') as f:
                        p = f.read().strip()
                        if p and os.path.exists(p):
                            self.log(f"使用配置指定的Python: {p}")
                            return p
                except Exception:
                    pass
            # 2) 在 PATH 中查找 python / python3 / py
            for name in ('python', 'python3', 'py'):
                p = shutil.which(name)
                if p:
                    self.log(f"使用 PATH 中的Python: {p}")
                    return p
            # 3) 常见安装位置兜底
            candidates = [
                r"C:\Users\Administrator\AppData\Local\Programs\Python\Python311\python.exe",
                r"C:\Users\Administrator\AppData\Local\Programs\Python\Python310\python.exe",
                r"C:\Python311\python.exe",
                r"C:\Python310\python.exe",
                r"C:\Python39\python.exe",
            ]
            for p in candidates:
                if os.path.exists(p):
                    self.log(f"使用兜底路径Python: {p}")
                    return p
            self.log_error("未找到可用的 Python 解释器，请在项目根目录创建 python_path.txt 写入 python.exe 的完整路径")
            return sys.executable
        return sys.executable
        
    def read_logs(self, process, prefix):
        """读取进程日志（后台运行，不影响主流程）

        子进程以 text 模式打开，stdout 为文本流，readline 返回 str，
        配合 '' 哨兵可正确结束迭代（原代码用二进制流 + str 哨兵，哨兵失效）。
        """
        try:
            for line in iter(process.stdout.readline, ''):
                if not line:
                    break
                line_str = line.strip()
                if line_str:
                    self.root.after(0, lambda l=line_str: self.log_text.insert(tk.END, f"[{prefix}] {l}\n"))
                    self.root.after(0, lambda: self.log_text.see(tk.END))
        except Exception:
            pass
            
    def start_backend(self):
        """启动后端服务"""
        backend_dir = os.path.join(self.base_dir, "backend")
        
        if not os.path.exists(backend_dir):
            self.log_error(f"后端目录不存在: {backend_dir}")
            return
            
        # 检查端口
        if self._check_port("127.0.0.1", 8000):
            self.log("后端服务已在运行，跳过启动")
            self.backend_running = True
            self._backend_started()
            return
            
        python_exe = self.get_python_exe()
        self.log(f"使用Python: {python_exe}")
        
        def run():
            try:
                self.log("正在启动后端服务...")
                self._write_log(f"启动命令: {python_exe} -m uvicorn app.main:app --host 0.0.0.0 --port 8000\n")
                
                # 使用 cmd /c 包装命令，更可靠
                cmd = ['cmd', '/c', f'chcp 65001 >nul && {python_exe} -m uvicorn app.main:app --host 0.0.0.0 --port 8000']
                
                self.backend_process = subprocess.Popen(
                    cmd,
                    cwd=backend_dir,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    bufsize=1,
                    encoding='utf-8',
                    errors='replace',
                    creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
                    shell=False  # 使用 shell=False 更可靠
                )
                self._launcher_processes.add(self.backend_process.pid)
                self._write_log(f"后端进程PID: {self.backend_process.pid}\n")
                
                # 在后台线程中读取日志
                threading.Thread(target=self.read_logs, args=(self.backend_process, "后端"), daemon=True).start()
                
                # 等待服务启动
                for i in range(60):
                    if self._check_port("127.0.0.1", 8000):
                        self.root.after(0, self._backend_started)
                        return
                    time.sleep(0.5)
                    if i % 10 == 9:  # 每5秒报告一次
                        self.root.after(0, lambda i=i: self.log(f"等待后端启动... ({i+1}/60)"))
                    
                self.root.after(0, lambda: self.log_error("后端启动超时（30秒内未响应）"))
                self.root.after(0, self._backend_stopped)
                
            except FileNotFoundError as e:
                self.root.after(0, lambda: self.log_error(f"Python解释器未找到: {python_exe}"))
                self.root.after(0, self._backend_stopped)
            except PermissionError as e:
                self.root.after(0, lambda: self.log_error(f"权限不足，无法启动后端: {e}"))
                self.root.after(0, self._backend_stopped)
            except Exception as e:
                self.root.after(0, lambda: self.log_error(f"后端启动失败: {str(e)}"))
                self.root.after(0, self._backend_stopped)
                
        threading.Thread(target=run, daemon=True).start()
        
    def _backend_started(self):
        self.backend_status.config(text="● 运行中", style="Success.TLabel")
        self.backend_btn.config(text="停止后端")
        self.log("后端服务已启动 (http://localhost:8000)")
        self._update_link()
        self._update_btn_state()
        
    def _kill_tree(self, proc):
        """杀掉进程及其子进程（uvicorn / node 等），确保端口真正释放。

        服务经 `cmd /c ...` 启动，terminate 只杀掉外层 cmd 壳，
        真正的 uvicorn / node 子进程会遗留并继续占用端口，故用 taskkill /T 杀整棵进程树。
        """
        if not proc:
            return
        pid = proc.pid
        try:
            subprocess.call(
                ['taskkill', '/PID', str(pid), '/T', '/F'],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
        try:
            proc.wait(timeout=3)
        except Exception:
            pass

    def stop_backend(self):
        if self.backend_process:
            self._kill_tree(self.backend_process)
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
            self.log_error(f"前端目录不存在: {frontend_dir}")
            return
            
        # 检查npm是否可用
        try:
            result = subprocess.run(['npm', '--version'], capture_output=True, text=True, shell=True)
            npm_version = result.stdout.strip()
            self.log(f"npm版本: {npm_version}")
        except FileNotFoundError:
            self.log_error("npm未找到，请确保Node.js已安装并添加到PATH")
            return
        except Exception as e:
            self.log(f"检查npm版本失败: {e}")
            
        # 检查端口
        for port in FRONTEND_PORTS:
            if self._check_port("127.0.0.1", port):
                self.log(f"前端服务已在运行，跳过启动 (端口{port})")
                self.frontend_running = True
                self._frontend_started(port)
                return
            
        def run():
            try:
                self.log("正在启动前端服务...")
                self._write_log(f"启动命令: cd {frontend_dir} && npm run dev\n")
                
                # 使用 cmd /c 包装命令
                cmd = ['cmd', '/c', f'chcp 65001 >nul && cd /d {frontend_dir} && npm run dev']
                
                self.frontend_process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    bufsize=1,
                    encoding='utf-8',
                    errors='replace',
                    creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
                    shell=False
                )
                self._launcher_processes.add(self.frontend_process.pid)
                self._write_log(f"前端进程PID: {self.frontend_process.pid}\n")
                
                # 在后台线程中读取日志
                threading.Thread(target=self.read_logs, args=(self.frontend_process, "前端"), daemon=True).start()
                
                # 等待服务启动（尝试多个端口）
                found_port = None
                for i in range(120):
                    for p in FRONTEND_PORTS:
                        if self._check_port("127.0.0.1", p):
                            found_port = p
                            break
                    if found_port:
                        break
                    time.sleep(0.5)
                    if i % 20 == 19:  # 每10秒报告一次
                        self.root.after(0, lambda i=i: self.log(f"等待前端启动... ({i+1}/120)"))
                    
                if found_port:
                    self.root.after(0, lambda: self._frontend_started(found_port))
                else:
                    self.root.after(0, lambda: self.log_error(f"前端启动超时（60秒内未响应）"))
                    self.root.after(0, self._frontend_stopped)
                    
            except FileNotFoundError as e:
                self.root.after(0, lambda: self.log_error(f"npm/node未找到: {str(e)}"))
                self.root.after(0, self._frontend_stopped)
            except PermissionError as e:
                self.root.after(0, lambda: self.log_error(f"权限不足，无法启动前端: {e}"))
                self.root.after(0, self._frontend_stopped)
            except Exception as e:
                self.root.after(0, lambda: self.log_error(f"前端启动失败: {str(e)}"))
                self.root.after(0, self._frontend_stopped)
                
        threading.Thread(target=run, daemon=True).start()
        
    def _frontend_started(self, port=5177):
        self.frontend_status.config(text=f"● 运行中 ({port})", style="Success.TLabel")
        self.frontend_btn.config(text="停止前端")
        self.log(f"前端服务已启动 (http://localhost:{port})")
        self._update_link(port)
        self._update_btn_state()
        
    def stop_frontend(self):
        if self.frontend_process:
            self._kill_tree(self.frontend_process)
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
        """一键启动全部（非阻塞，不在主线程 sleep）"""
        # 后端
        if self._check_port("127.0.0.1", 8000):
            self.log("后端已在运行")
            self.backend_running = True
            self._backend_started()
        else:
            self.start_backend()

        # 前端：立即启动/检测，不再阻塞主线程等待后端
        found = None
        for port in FRONTEND_PORTS:
            if self._check_port("127.0.0.1", port):
                found = port
                break
        if found:
            self.log(f"前端已在运行 (端口{found})")
            self.frontend_running = True
            self._frontend_started(found)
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
            actual_port = port or 5177
            self.link_label.config(text=f"访问地址: http://localhost:{actual_port}")
        elif backend_ok:
            self.link_label.config(text="后端API: http://localhost:8000/docs")
        else:
            self.link_label.config(text="")
            
    def _update_btn_state(self):
        """更新按钮状态
        
        注意：外部已启动的服务（backend_running/frontend_running 为真，但 *_process 为 None）
        由本启动器无法管理，必须保持禁用（"使用中"），不能被这里无条件重新启用。
        """
        any_running = (self.backend_process or self.backend_running or 
                       self.frontend_process or self.frontend_running)
        
        self.stop_all_btn.config(state="normal" if any_running else "disabled")
        self.start_all_btn.config(state="disabled" if any_running else "normal")
        # 仅当本启动器自己管理（*_process 非空）或外部未运行时才允许点击"启动"
        self.backend_btn.config(
            state="disabled" if (self.backend_running and not self.backend_process) else "normal"
        )
        self.frontend_btn.config(
            state="disabled" if (self.frontend_running and not self.frontend_process) else "normal"
        )
        
    def run(self):
        """运行程序"""
        self.log("=" * 50)
        self.log("彩票预测系统启动器 v2.3")
        self.log(f"工作目录: {self.base_dir}")
        self.log(f"日志文件: {self.log_file}")
        self.log("=" * 50)
        self.log("正在检测已有服务...")
        self.root.after(1000, lambda: self.log("点击「一键启动全部」开始服务"))
        self.root.after(100, lambda: self.log(f"提示: 启动失败时点击「查看完整日志」查看详情"))
        self.root.mainloop()
        
    def on_closing(self):
        """关闭时清理进程"""
        self.stop_all()
        self.root.destroy()


if __name__ == "__main__":
    app = ServerLauncher()
    app.run()
