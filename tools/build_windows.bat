@echo off
setlocal EnableExtensions
chcp 65001 >nul
cd /d "%~dp0.."

REM ============================================================================
REM  Сборка «Сергей Боссфайт» для Windows (PyInstaller, onefile .exe).
REM  Локальная замена CI-сборки (Acions -> Release), чтобы собирать exe руками,
REM  когда не хочется тратить лимиты GitHub Actions.
REM
REM  Что делает (ровно как .github/workflows/release.yml, job «build»):
REM    1) находит Python (предпочтительно 3.11, как в CI);
REM    2) создаёт/активирует .venv в корне репозитория;
REM    3) ставит requirements.txt + pyinstaller>=6,<7 (и pytest для тестов);
REM    4) прогоняет автотесты (гейт сборки) — пропустить: skip-tests;
REM    5) запускает tools\build_release.py (--onefile, ассеты вшиты в exe);
REM    6) прогоняет smoke-тест собранного exe (3 секунды, как в CI).
REM
REM  Примеры:
REM    tools\build_windows.bat              — всё, как в CI: тесты + сборка + smoke
REM    tools\build_windows.bat skip-tests   — сразу сборка + smoke (быстро)
REM    tools\build_windows.bat nopause      — не делать паузу в конце (для скриптов)
REM
REM  Результат: dist\sergey-bossfight-<версия>-windows-x64.exe
REM  Лог сборки: dist\build-log.txt
REM ============================================================================

set "SKIP_TESTS="
set "NOPAUSE="
for %%A in (%*) do (
    if /i "%%~A"=="skip-tests" set "SKIP_TESTS=1"
    if /i "%%~A"=="nopause" set "NOPAUSE=1"
)

echo.
echo === Сергей Боссфайт: локальная сборка для Windows ===
echo.

REM --- 1. Python: py -3.11 (как в CI), иначе любой python из PATH ---
set "PY_CMD="
py -3.11 --version >nul 2>nul
if not errorlevel 1 (
    set "PY_CMD=py -3.11"
) else (
    python --version >nul 2>nul
    if not errorlevel 1 (
        set "PY_CMD=python"
    ) else (
        echo [ОШИБКА] Python не найден.
        echo         Установи Python 3.11 с https://www.python.org/downloads/
        echo         и на шаге «Optional Features» обязательно отметь «Add python.exe to PATH».
        goto :fail
    )
)
echo [1/6] Python: %PY_CMD%
%PY_CMD% -c "import sys; print('       ', sys.version.split()[0])"
for /f "delims=" %%V in ('%PY_CMD% -c "from game import __version__; print(__version__)"') do set "GAME_VERSION=%%V"
echo        Версия игры: %GAME_VERSION%

REM --- 2. Виртуальное окружение .venv (создаём один раз, дальше переиспользуем) ---
if not exist ".venv\Scripts\activate.bat" (
    echo [2/6] Создаю .venv ...
    %PY_CMD% -m venv .venv
    if errorlevel 1 (
        echo [ОШИБКА] Не удалось создать .venv
        goto :fail
    )
) else (
    echo [2/6] .venv уже есть — переиспользую
)
call ".venv\Scripts\activate.bat"
if errorlevel 1 (
    echo [ОШИБКА] Не удалось активировать .venv
    goto :fail
)

REM --- 3. Зависимости (те же версии, что в CI: requirements.txt + pyinstaller>=6,<7) ---
echo [3/6] Обновляю pip и ставлю зависимости ^(может занять несколько минут^)...
python -m pip install --upgrade pip
if errorlevel 1 goto :fail
python -m pip install -r requirements.txt "pyinstaller>=6,<7"
if errorlevel 1 (
    echo [ОШИБКА] Не удалось установить зависимости
    goto :fail
)
if not defined SKIP_TESTS (
    python -m pip install pytest pytest-xdist
    if errorlevel 1 goto :fail
)

REM --- 4. Автотесты (в CI сборка зависит от «Тесты»; локально — тоже гейт) ---
if defined SKIP_TESTS (
    echo [4/6] Тесты пропущены по аргументу skip-tests
) else (
    echo [4/6] Автотесты ^(python -m pytest -q -n auto^) ...
    python -m pytest -q -n auto
    if errorlevel 1 (
        echo [ОШИБКА] Автотесты упали — сборка отменена.
        echo         Почини тесты или собери в обход: tools\build_windows.bat skip-tests
        goto :fail
    )
)

REM --- 5. Сборка PyInstaller (onefile; ассеты внутри; лог: dist\build-log.txt) ---
echo [5/6] PyInstaller (onefile) ...
python tools\build_release.py
if errorlevel 1 (
    echo [ОШИБКА] Сборка упала. Смотри dist\build-log.txt
    goto :fail
)

REM --- 6. Smoke-прогон собранного exe (3 секунды, как в CI) ---
echo [6/6] Smoke-прогон собранного exe ...
python tools\build_release.py --smoke-only --smoke-seconds 3
if errorlevel 1 (
    echo [ВНИМАНИЕ] Сборка завершилась, но smoke-прогон упал — открой exe вручную и проверь.
)

echo.
echo === Готово! ===
echo Релизный файл: dist\sergey-bossfight-%GAME_VERSION%-windows-x64.exe
echo Лог сборки:    dist\build-log.txt
echo.
if not defined NOPAUSE pause
exit /b 0

:fail
echo.
echo === СБОРКА НЕ УДАЛАСЬ ===
if not defined NOPAUSE pause
exit /b 1
