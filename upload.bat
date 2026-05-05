@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

set LOCAL_DIR=C:\Users\29488\Desktop\Python\myWeb为了解决项目太大撑爆远程仓库而创建的文件夹\AI增强后的图片\info_container_hd
set SERVER_USER=deploy
set SERVER_IP=47.101.196.26
set SERVER_PATH=/home/deploy/my-web
set REMOTE_DIR=info_container_hd

echo ==========================================
echo  先清理服务器旧目录，再上传新目录
echo ==========================================
echo.

if not exist "%LOCAL_DIR%" (
    echo [错误] 本地目录 %LOCAL_DIR% 不存在
    pause
    exit /b
)

echo [步骤1] 正在删除服务器上的旧目录 ...
ssh %SERVER_USER%@%SERVER_IP% "rm -rf %SERVER_PATH%/%REMOTE_DIR%"
echo 服务器目录已清除。

echo.
echo [步骤2] 正在上传新目录 ...
scp -r "%LOCAL_DIR%" %SERVER_USER%@%SERVER_IP%:%SERVER_PATH%/

if %errorlevel% equ 0 (
    echo.
    echo ==========================================
    echo [成功] 上传完成，服务器端目录已更新。
    echo ==========================================
) else (
    echo.
    echo [错误] 上传失败，请检查连接或服务器权限。
)
echo.
pause