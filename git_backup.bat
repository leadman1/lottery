@echo off
chcp 65001 >nul
cd /d "e:\AI编程\彩票系统V1.0（qoder）"

echo ========================================
echo           Git 备份脚本 v1.0
echo ========================================
echo.

set GIT_PATH=C:\Users\Administrator\.workbuddy\vendor\PortableGit\cmd\git.exe

echo [1/4] 检查Git状态...
"%GIT_PATH%" status

echo.
echo [2/4] 添加所有更改到暂存区...
"%GIT_PATH%" add .

echo.
echo [3/4] 请输入本次提交的描述:
set /p message=
if "%message%"=="" set message=自动备份 %date% %time%

echo.
echo 提交中: %message%
"%GIT_PATH%" commit -m "%message%"

echo.
echo [4/4] 查看提交历史 (最近5条):
"%GIT_PATH%" log --oneline -5

echo.
echo ========================================
echo           备份完成!
echo ========================================
pause
