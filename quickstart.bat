@echo off
echo ========================================
echo EVE Online Market Analyzer - Quick Start
echo ========================================
echo.

echo Step 1: Installing dependencies...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo Failed to install dependencies!
    pause
    exit /b 1
)
echo.

echo Step 2: Running API tests...
python test_api.py
if %errorlevel% neq 0 (
    echo Tests failed! Please check the errors above.
    pause
    exit /b 1
)
echo.

echo Step 3: Starting the API server...
echo.
echo The API will be available at:
echo   - Swagger UI: http://localhost:8000/docs
echo   - ReDoc: http://localhost:8000/redoc
echo.
echo Press Ctrl+C to stop the server
echo.

python main.py
