#!/usr/bin/env python3
"""
HoneyShield — Honey Files System with Cryptographic Watermarking
Quick-start entry point
"""
import os
import sys

# Ensure we run from the project root
os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from backend.app import app, activity_logger, HONEY_VAULT
import webbrowser
import threading
import time

def open_browser():
    time.sleep(1.5)
    webbrowser.open('http://localhost:5000')

if __name__ == '__main__':
    # Initialize
    os.makedirs(HONEY_VAULT, exist_ok=True)
    os.makedirs('database', exist_ok=True)
    os.makedirs('logs', exist_ok=True)
    activity_logger.init_db()
    
    # Open browser automatically
    threading.Thread(target=open_browser, daemon=True).start()
    
    print("\n" + "="*60)
    print("  🍯 HoneyShield — Cryptographic Deception Platform")
    print("  ─────────────────────────────────────────────────")
    print("  → Dashboard: http://localhost:5000")
    print("  → Vault:     ./honey_vault/")
    print("  → Database:  ./database/honey_system.db")
    print("  → Logs:      ./logs/activity.log")
    print("="*60 + "\n")
    
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)