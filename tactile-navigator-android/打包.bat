@echo off
chcp 65001 >nul
echo ========================================
echo 触感导航者 - 安卓打包脚本
echo ========================================
echo.

echo 正在检查Python环境...
python --version
if %errorlevel% neq 0 (
    echo [错误] 未找到Python，请先安装Python 3.7+
    pause
    exit /b 1
)

echo [成功] Python环境正常
echo.

echo 正在安装依赖包...
python -m pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [错误] 依赖包安装失败
    pause
    exit /b 1
)

echo [成功] 依赖包安装完成
echo.

echo 正在检查Buildozer...
python -m pip show buildozer
if %errorlevel% neq 0 (
    echo [提示] 未找到Buildozer，正在安装...
    python -m pip install buildozer
    if %errorlevel% neq 0 (
        echo [错误] Buildozer安装失败
        pause
        exit /b 1
    )
    echo [成功] Buildozer安装完成
) else (
    echo [成功] Buildozer已安装
)

echo.
echo ========================================
echo 打包选项
echo ========================================
echo.
echo 1. 打包调试版本（推荐用于测试）
echo    命令: buildozer -v android debug
echo.
echo 2. 打包发布版本（用于正式发布）
echo    命令: buildozer -v android release
echo.
echo 3. 初始化Buildozer（首次使用）
echo    命令: buildozer init
echo.
echo ========================================
echo.

set /p choice="请选择打包选项 (1/2/3): "
if "%choice%"=="" set choice=1

if "%choice%"=="1" (
    echo.
    echo [选项1] 开始打包调试版本...
    echo.
    buildozer -v android debug
    if %errorlevel% neq 0 (
        echo [错误] 打包失败
        pause
        exit /b 1
    )
    echo [成功] 调试版本打包完成！
    echo 文件位置: bin\TactileNavigator-0.1-arm64-v8a-debug.apk
) else if "%choice%"=="2" (
    echo.
    echo [选项2] 开始打包发布版本...
    echo.
    buildozer -v android release
    if %errorlevel% neq 0 (
        echo [错误] 打包失败
        pause
        exit /b 1
    )
    echo [成功] 发布版本打包完成！
    echo 文件位置: bin\TactileNavigator-0.1-arm64-v8a-release.apk
) else if "%choice%"=="3" (
    echo.
    echo [选项3] 初始化Buildozer...
    echo.
    buildozer init
    if %errorlevel% neq 0 (
        echo [错误] 初始化失败
        pause
        exit /b 1
    )
    echo [成功] Buildozer初始化完成！
    echo 请重新运行此脚本选择打包选项
) else (
    echo [错误] 无效的选项
    pause
    exit /b 1
)

echo.
echo ========================================
echo 打包完成！
echo ========================================
echo.
echo 提示：
echo 1. APK文件位于 bin\ 目录下
echo 2. 首次打包可能需要较长时间（10-30分钟）
echo 3. 请确保网络连接正常
echo 4. 详细打包说明请查看 "打包说明.md"
echo.
pause
