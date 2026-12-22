@echo off
rem Sets up on first run, then opens Tro ly dong tien in the browser.
setlocal
cd /d "%~dp0"
set "PY=.venv\Scripts\python.exe"

if not exist "%PY%" (
  echo Creating the Python 3.11 environment...
  py -3.11 -m venv .venv
  if errorlevel 1 (
    echo Python 3.11 is required. Install it from https://www.python.org/downloads/ and run this file again.
    pause
    exit /b 1
  )
)

"%PY%" -c "import streamlit, langgraph, langchain_openai, langchain_anthropic, reportlab, openpyxl, plotly" >nul 2>&1
if errorlevel 1 (
  echo Installing dependencies. This can take a few minutes...
  "%PY%" -m pip install --disable-pip-version-check -r requirements.lock.txt
  if errorlevel 1 (
    echo Installation failed. Check the internet connection and the message above.
    pause
    exit /b 1
  )
)

echo Dang mo Tro ly dong tien tai http://localhost:8502
echo Dong cua so nay de tat.
"%PY%" -m streamlit run dong_tien_app.py --server.address=localhost --server.port=8502 --theme.base=light --theme.primaryColor=#0b6e4f --theme.backgroundColor=#f7f6f2 --theme.secondaryBackgroundColor=#ebe9e2 --theme.baseFontSize=17 --client.toolbarMode=minimal --browser.gatherUsageStats=false
if errorlevel 1 pause
