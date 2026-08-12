"""
Git备份记录API
"""
import subprocess
import re
from datetime import datetime
from fastapi import APIRouter

router = APIRouter(prefix="/git", tags=["git"])

# Git路径（Better Harness环境）
GIT_PATH = r"C:\Users\Administrator\.workbuddy\vendor\PortableGit\cmd\git.exe"
PROJECT_PATH = r"e:\AI编程\彩票系统V1.0（qoder）"

def get_git_log(limit=20):
    """获取Git提交历史"""
    try:
        result = subprocess.run(
            [GIT_PATH, "log", f"--max-count={limit}", "--format=%H|%ad|%s", "--date=format:%Y-%m-%d %H:%M"],
            capture_output=True,
            text=True,
            encoding='utf-8',
            cwd=PROJECT_PATH
        )
        if result.returncode != 0:
            return []
        
        logs = []
        for line in result.stdout.strip().split('\n'):
            if line and '|' in line:
                parts = line.split('|')
                if len(parts) >= 3:
                    logs.append({
                        "hash": parts[0][:8],
                        "date": parts[1],
                        "message": parts[2]
                    })
        return logs
    except Exception as e:
        return []

def get_git_status():
    """获取Git状态"""
    try:
        result = subprocess.run(
            [GIT_PATH, "status", "--short"],
            capture_output=True,
            text=True,
            encoding='utf-8',
            cwd=PROJECT_PATH
        )
        if result.returncode != 0:
            return {"has_changes": False, "changed_files": 0}
        
        lines = [l for l in result.stdout.strip().split('\n') if l]
        return {
            "has_changes": len(lines) > 0,
            "changed_files": len(lines),
            "files": lines[:10]  # 最多显示10个
        }
    except Exception:
        return {"has_changes": False, "changed_files": 0}

@router.get("/logs")
def get_backup_logs(limit: int = 20):
    """获取备份记录列表"""
    logs = get_git_log(limit)
    return {
        "success": True,
        "total": len(logs),
        "logs": logs
    }

@router.get("/status")
def get_backup_status():
    """获取备份状态"""
    status = get_git_status()
    logs = get_git_log(1)
    last_backup = logs[0] if logs else None
    
    return {
        "success": True,
        "has_changes": status["has_changes"],
        "changed_files": status["changed_files"],
        "last_backup": last_backup,
        "auto_backup_enabled": True  # 计划任务已在系统中配置
    }

@router.post("/backup")
def manual_backup(message: str = None):
    """手动执行备份"""
    if not message:
        message = f"手动备份 {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    
    try:
        # git add .
        subprocess.run(
            [GIT_PATH, "add", "."],
            capture_output=True,
            cwd=PROJECT_PATH
        )
        
        # git commit
        result = subprocess.run(
            [GIT_PATH, "commit", "-m", message],
            capture_output=True,
            text=True,
            encoding='utf-8',
            cwd=PROJECT_PATH
        )
        
        if result.returncode == 0:
            return {"success": True, "message": f"备份成功: {message}"}
        else:
            # 检查是否有变更
            if "nothing to commit" in result.stdout:
                return {"success": True, "message": "没有变更需要备份"}
            return {"success": False, "message": result.stdout}
    except Exception as e:
        return {"success": False, "message": str(e)}
