@echo off
:: UTF-8 강제 지정
chcp 65001 > nul

echo ====================================================================
echo     Project 2: Vision Dashboard Direct Runner
echo ====================================================================
echo.

:: 1. Detect Python Command
set "PYTHON_CMD="
py --version >nul 2>nul
if %errorlevel% equ 0 (
    set "PYTHON_CMD=py"
) else (
    python --version >nul 2>nul
    if %errorlevel% equ 0 (
        set "PYTHON_CMD=python"
    )
)

if "%PYTHON_CMD%"=="" (
    echo [Error] Python command not found in your system.
    pause
    exit /b
)

:: 2. Check Virtual Environment
if not exist ".venv" (
    echo [Error] .venv folder not found. Please run run_all.bat first to setup.
    pause
    exit /b
)

echo [*] Activating local virtual environment...
call .venv\Scripts\activate

:: 3. Run Pipeline to ensure data is updated
echo [*] Updating OCR and Imputation pipelines...
python perform_ocr.py --mode simulation
python clean_ocr_dataset.py

:: 4. Start Dashboard
echo.
echo ====================================================================
echo   [Run] Starting Streamlit Vision Dashboard...
echo ====================================================================
echo [*] Web browser will pop up automatically. (http://localhost:8501)
echo [*] Press Ctrl + C in this window to stop the server.
echo.
streamlit run app/vision_dashboard.py --server.headless=true

pause
