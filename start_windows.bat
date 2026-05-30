@echo off
echo === IoT Telemetry Pipeline — Quick Start (Windows) ===
echo.

REM 1. Generate dataset
echo [1/4] Generating energy dataset...
python src\dataset_generator.py
if errorlevel 1 (echo ERROR: dataset generation failed & pause & exit /b 1)

REM 2. Init database
echo.
echo [2/4] Initialising PostgreSQL schema...
python src\database.py
if errorlevel 1 (echo ERROR: database init failed & pause & exit /b 1)

echo.
echo [3/4] Instructions for next steps:
echo   Open THREE separate terminals and run:
echo.
echo   Terminal 1 (MQTT subscriber):
echo     venv\Scripts\activate
echo     python src\mqtt_subscriber.py
echo.
echo   Terminal 2 (MQTT publisher):
echo     venv\Scripts\activate
echo     python src\mqtt_publisher.py
echo.
echo   Terminal 3 (Modbus server  in one terminal, client in another):
echo     venv\Scripts\activate ^& python src\modbus_server.py
echo     venv\Scripts\activate ^& python src\modbus_client.py
echo.
pause