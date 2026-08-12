@echo off
chcp 65001 >nul
cd /d "e:\AI编程\彩票系统V1.0（qoder）"

echo ========================================
echo           Git 查看脚本 v1.0
echo ========================================
echo.

echo [1/2] 查看当前状态...
git status

echo.
echo [2/2] 查看提交历史...
git log --oneline --graph --all -15

echo.
echo ========================================
echo 提示: 运行 git_backup.bat 进行备份
echo ========================================
pause
