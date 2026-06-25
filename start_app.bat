@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

:: =====================================================
:: AI Career Pathfinder - Автоматичний запуск
:: =====================================================

title AI Career Pathfinder - Запуск додатку
color 0A

echo.
echo ╔══════════════════════════════════════════════════════╗
echo ║     AI CAREER PATHFINDER - СИСТЕМА ЗАПУСКУ          ║
echo ║     Версія 1.5.0 - Січень 2025                      ║
echo ╚══════════════════════════════════════════════════════╝
echo.

:: Перевірка наявності Python
echo [1/5] Перевірка встановлення Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo.
    echo ❌ ПОМИЛКА: Python не знайдено!
    echo.
    echo Будь ласка, встановіть Python 3.8 або вище з:
    echo https://www.python.org/downloads/
    echo.
    echo Переконайтеся, що відмічено "Add Python to PATH" під час встановлення.
    echo.
    pause
    exit /b 1
)

:: Виведення версії Python
for /f "tokens=2" %%a in ('python --version 2^>^&1') do set PYTHON_VERSION=%%a
echo ✅ Python %PYTHON_VERSION% знайдено

:: Перевірка та створення віртуального середовища
echo.
echo [2/5] Перевірка віртуального середовища...
if not exist "venv" (
    echo 📦 Створення віртуального середовища...
    python -m venv venv
    if errorlevel 1 (
        echo ❌ Помилка створення віртуального середовища
        pause
        exit /b 1
    )
    echo ✅ Віртуальне середовище створено
) else (
    echo ✅ Віртуальне середовище вже існує
)

:: Активація віртуального середовища
echo.
echo [3/5] Активація віртуального середовища...
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo ❌ Помилка активації віртуального середовища
    pause
    exit /b 1
)
echo ✅ Віртуальне середовище активовано

:: Оновлення pip
echo.
echo [4/5] Оновлення pip...
python -m pip install --upgrade pip --quiet
if errorlevel 1 (
    echo ⚠️ Попередження: не вдалося оновити pip
) else (
    echo ✅ pip оновлено
)

:: Встановлення залежностей
echo.
echo [5/5] Перевірка та встановлення залежностей...
echo Це може зайняти кілька хвилин при першому запуску...
pip install -r requirements.txt --quiet
if errorlevel 1 (
    echo.
    echo ❌ ПОМИЛКА: Не вдалося встановити залежності!
    echo.
    echo Спробуйте вручну виконати:
    echo pip install -r requirements.txt
    echo.
    pause
    exit /b 1
)
echo ✅ Всі залежності встановлено

:: Створення .env файлу якщо не існує
if not exist ".env" (
    echo.
    echo 📝 Створення конфігураційного файлу .env...
    (
        echo # AI Career Pathfinder - Конфігурація
        echo SECRET_KEY=career-pathfinder-secret-key-2025
        echo DEBUG=False
        echo HOST=0.0.0.0
        echo PORT=5000
        echo DATABASE_PATH=career_pathfinder.db
        echo JWT_EXPIRY_HOURS=24
    ) > .env
    echo ✅ Файл .env створено
)

:: Ініціалізація бази даних якщо потрібно
if not exist "career_pathfinder.db" (
    echo.
    echo 🗄️ Ініціалізація бази даних...
    python populate_database.py >nul 2>&1
    if errorlevel 1 (
        echo ⚠️ База даних буде створена при першому запуску
    ) else (
        echo ✅ База даних ініціалізована
    )
)

:: Запуск сервера
echo.
echo ╔══════════════════════════════════════════════════════╗
echo ║           ЗАПУСК СЕРВЕРА ДОДАТКУ                    ║
echo ╚══════════════════════════════════════════════════════╝
echo.
echo 🚀 Запуск AI Career Pathfinder...
echo.
echo ┌──────────────────────────────────────────────────────┐
echo │ Додаток буде доступний за адресою:                  │
echo │                                                      │
echo │   🌐 http://localhost:5000                          │
echo │                                                      │
echo │ Для зупинки сервера натисніть Ctrl+C                │
echo └──────────────────────────────────────────────────────┘
echo.

:: Автоматичне відкриття браузера через 2 секунди
timeout /t 2 /nobreak >nul
start http://localhost:5000

:: Запуск Flask сервера
python server.py

:: Якщо сервер зупинено
echo.
echo ╔══════════════════════════════════════════════════════╗
echo ║           СЕРВЕР ЗУПИНЕНО                           ║
echo ╚══════════════════════════════════════════════════════╝
echo.

:: Деактивація віртуального середовища
deactivate

pause