@echo off
chcp 65001 >nul
cd /d "e:\AI编程\彩票系统V1.0（qoder）"

echo ========================================
echo      Git 备份状态检查
echo ========================================
echo.

echo [1/4] 检查计划任务是否存在...
schtasks /query /tn "彩票系统自动备份" 2>nul
if %errorlevel% neq 0 (
    echo   未找到计划任务！请运行 setup_auto_backup.bat
    goto :end
)
echo   ✓ 计划任务已存在

echo.
echo [2/4] 查看计划任务详情...
schtasks /query /tn "彩票系统自动备份" /v /fo list 2>nul | findstr "下次运行时间|状态"

echo.
echo [3/4] 查看Git提交历史...
git log --oneline -10
if %errorlevel% neq 0 (
    echo   还没有任何提交记录
) else (
    echo   ✓ 已有提交历史
)

echo.
echo [4/4] 检查最近的提交时间...
for /f "tokens=1-3" %%a in ('git log -1 --format^="%%ad" --date^=short 2^>nul') do (
    echo   最新提交: %%a %%b %%c
)

:end
echo.
echo ========================================
echo      检查完成
echo ========================================
echo.
echo 提示: 备份脚本位于
echo   auto_git_backup.bat
echo.
pause
