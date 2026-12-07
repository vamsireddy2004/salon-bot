@echo off
title WhatsApp Salon Bot Bridge
echo ========================================================
echo Starting WhatsApp Personal Number Bridge...
echo ========================================================
cd /d "%~dp0whatsapp_bridge"
node bridge.js
pause
