@echo off
:: UTF-8 한글 깨짐 방지
chcp 65001 > nul

echo ====================================================================
echo     Project 2: OCR 데이터 정제 및 품질 평가 실습 가동 스크립트
echo ====================================================================
echo.

:: 1. 파이썬 실행 명령어 자동 감지 (Defensive Scripting)
set "PYTHON_CMD="

:: 'py' 명령어 작동 여부 우선 확인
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
    echo [오류] 시스템에 파이썬이 설치되어 있지 않거나 설정이 누락되었습니다.
    echo        Python 3.8 이상 버전을 설치한 뒤 다시 구동해주세요.
    pause
    exit /b
)

echo [*] 감지된 파이썬 실행 명령어: %PYTHON_CMD%

:: 2. 가상환경(venv) 검사 및 구축
if not exist ".venv" (
    echo [*] 로컬 가상환경(.venv)이 존재하지 않아 새로 생성 중입니다...
    %PYTHON_CMD% -m venv .venv
    if %errorlevel% neq 0 (
        echo [오류] 가상환경 생성 도중 에러가 발생했습니다.
        pause
        exit /b
    )
    echo [*] 가상환경 생성이 성공적으로 완료되었습니다.
)

:: 3. 가상환경 활성화
echo [*] 로컬 가상환경 활성화 중...
call .venv\Scripts\activate

:: 4. 필수 패키지 설치
echo [*] requirements.txt 패키지 설치/업데이트 중... (최초 구동 시 1~2분 소요)
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [오류] 패키지 설치 도중 에러가 발생했습니다. 인터넷 연결을 확인해주세요.
    pause
    exit /b
)

:: 5. 디렉토리 구조 사전 보장
if not exist "data\ocr" mkdir data\ocr
if not exist "data\processed" mkdir data\processed
if not exist "reports" mkdir reports

:: 6. OCR 생성 시뮬레이션 및 데이터 정제 분석 실행
echo.
echo ====================================================================
echo   [1단계] OCR 시뮬레이션 가동 및 데이터 정합/정제 분석 실행
echo ====================================================================
python run_ocr.py --mode simulation
if %errorlevel% neq 0 (
    echo [오류] OCR 생성 도중 에러가 발생했습니다.
    pause
    exit /b
)

python process_ocr_results.py
if %errorlevel% neq 0 (
    echo [오류] 정합 분석 및 정제 결과 생성 중 에러가 발생했습니다.
    pause
    exit /b
)

:: 7. Streamlit 대시보드 웹 앱 기동
echo.
echo ====================================================================
echo   [2단계] Streamlit 웹 품질 평가 대시보드 어플리케이션 구동
echo ====================================================================
echo [*] 브라우저에 대시보드가 자동으로 로드됩니다. (잠시 기다려주세요)
echo [*] 대시보드 가동을 종료하려면 터미널 창에서 Ctrl + C를 입력하세요.
echo.
streamlit run app/main.py

pause
