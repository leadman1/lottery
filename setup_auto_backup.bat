@echo off
chcp 65001 >nul
cd /d "e:\AI编程\彩票系统V1.0（qoder）"

echo ========================================
echo      Git 自动备份配置工具
echo ========================================
echo.
echo 本工具将创建一个每小时自动检查并备份的任务
echo.
echo 按 Ctrl+C 可以取消
echo.
pause

echo.
echo [1/3] 创建自动备份脚本...
copy /Y "e:\AI编程\彩票系统V1.0（qoder）\git_backup.bat" "e:\AI编程\彩票系统V1.0（qoder）\auto_git_backup.bat" >nul

echo [2/3] 创建计划任务...
schtasks /create /tn "彩票系统自动备份" /tr "\"e:\AI编程\彩票系统V1.0（qoder）\auto_git_backup.bat\"" /sc hourly /st 09:00 /f

echo [3/3] 验证任务创建...
schtasks /query /tn "彩票系统自动备份" 2>nul | findstr "下次运行时间"

echo.
echo ========================================
echo      配置完成！
echo ========================================
echo.
echo 已创建每小时自动备份任务
echo 备份将自动进行，无需手动操作
echo.
echo 如需取消，请运行:
echo   schtasks /delete /tn "彩票系统自动备份" /f
echo.
pause
