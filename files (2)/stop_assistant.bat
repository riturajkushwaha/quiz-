@echo off
title Stop GestureOS
echo Stopping the GestureOS Assistant...
taskkill /F /IM python.exe /T >nul 2>&1
taskkill /F /IM pythonw.exe /T >nul 2>&1
echo.
echo GestureOS has been successfully stopped. The webcam is now free.
pause
