@echo off
chcp 65001 >nul
cd /d "e:\AI编程\彩票系统V1.0（qoder）"

echo ========================================
echo      GitHub 一键推送
echo ========================================
echo.

set GIT_PATH=C:\Users\Administrator\.workbuddy\vendor\PortableGit\cmd\git.exe
set REPO_URL=https://github.com/leadman1/lottery-prediction.git

echo [1/5] 检查远程仓库...
"%GIT_PATH%" remote -v

echo.
echo [2/5] 添加远程仓库...
"%GIT_PATH%" remote remove origin 2>nul
"%GIT_PATH%" remote add origin %REPO_URL%

echo.
echo [3/5] 检查是否有待提交的文件...
"%GIT_PATH%" status --short

echo.
echo [4/5] 添加所有文件并提交...
"%GIT_PATH%" add .
"%GIT_PATH%" commit -m "更新 %date% %time%"

echo.
echo [5/5] 推送到GitHub...
echo 请在弹出窗口输入GitHub用户名和密码
"%GIT_PATH%" push -u origin master

echo.
echo ========================================
echo      推送完成！
echo ========================================
echo.
echo 仓库地址: %REPO_URL%
echo.
pause
