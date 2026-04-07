"""
Honey Files System with Cryptographic Watermarking
Main Flask Application
"""

import os
import sys
import json
import hashlib
import hmac
import uuid
import threading
import sqlite3
import logging
from datetime import datetime
from flask import Flask, jsonify, request, send_from_directory, make_response

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.honey_generator import HoneyFileGenerator
from backend.watermark import WatermarkEngine
from backend.monitor import FileMonitor
from backend.logger import ActivityLogger

app = Flask(__name__, static_folder='../frontend', static_url_path='')

@app.after_request
def add_cors(response):
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
    return response

# Configuration
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HONEY_VAULT = os.path.join(BASE_DIR, 'honey_vault')
DB_PATH = os.path.join(BASE_DIR, 'database', 'honey_system.db')
LOG_PATH = os.path.join(BASE_DIR, 'logs', 'activity.log')
SECRET_KEY = "HONEY_SECRET_KEY_SHA256_2024_SECURE"

# Initialize components
generator = HoneyFileGenerator(HONEY_VAULT, SECRET_KEY)
watermark_engine = WatermarkEngine(SECRET_KEY)
activity_logger = ActivityLogger(DB_PATH, LOG_PATH)
monitor = FileMonitor(HONEY_VAULT, activity_logger)

# ─── ROUTES ────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    return send_from_directory('../frontend', 'index.html')

@app.route('/api/status', methods=['GET'])
def get_status():
    """System status overview"""
    stats = activity_logger.get_stats()
    return jsonify({
        'status': 'operational',
        'monitoring': monitor.is_running,
        'honey_files': len(generator.list_honey_files()),
        'total_alerts': stats['total_alerts'],
        'total_events': stats['total_events'],
        'vault_path': HONEY_VAULT
    })

@app.route('/api/generate', methods=['POST'])
def generate_honey_files():
    """Generate a batch of honey files"""
    data = request.get_json() or {}
    count = data.get('count', 5)
    file_types = data.get('types', ['report', 'salary', 'client_list', 'credentials', 'database_backup'])
    
    results = []
    for ftype in file_types[:count]:
        result = generator.generate(ftype)
        if result:
            results.append(result)
            # Register in DB for watermark verification
            activity_logger.register_honey_file(result)
    
    # Log generation event
    activity_logger.log_event({
        'event_type': 'GENERATION',
        'file_name': f'{len(results)} honey files generated',
        'action': 'CREATE',
        'username': 'admin',
        'severity': 'INFO',
        'details': f'Types: {", ".join([r["type"] for r in results])}'
    })
    
    return jsonify({'success': True, 'generated': results, 'count': len(results)})

@app.route('/api/honey-files', methods=['GET'])
def list_honey_files():
    """List all honey files"""
    files = generator.list_honey_files()
    return jsonify({'files': files})

@app.route('/api/monitor/start', methods=['POST'])
def start_monitoring():
    """Start file system monitoring"""
    if not monitor.is_running:
        monitor.start()
        activity_logger.log_event({
            'event_type': 'SYSTEM',
            'file_name': 'monitor',
            'action': 'START',
            'username': 'admin',
            'severity': 'INFO',
            'details': f'Monitoring started on {HONEY_VAULT}'
        })
        return jsonify({'success': True, 'message': 'Monitoring started'})
    return jsonify({'success': False, 'message': 'Already running'})

@app.route('/api/monitor/stop', methods=['POST'])
def stop_monitoring():
    """Stop file system monitoring"""
    if monitor.is_running:
        monitor.stop()
        activity_logger.log_event({
            'event_type': 'SYSTEM',
            'file_name': 'monitor',
            'action': 'STOP',
            'username': 'admin',
            'severity': 'INFO',
            'details': 'Monitoring stopped by admin'
        })
        return jsonify({'success': True, 'message': 'Monitoring stopped'})
    return jsonify({'success': False, 'message': 'Not running'})

@app.route('/api/monitor/status', methods=['GET'])
def monitor_status():
    return jsonify({'running': monitor.is_running, 'vault': HONEY_VAULT})

@app.route('/api/alerts', methods=['GET'])
def get_alerts():
    """Get all security alerts"""
    limit = request.args.get('limit', 50, type=int)
    alerts = activity_logger.get_alerts(limit)
    return jsonify({'alerts': alerts})

@app.route('/api/events', methods=['GET'])
def get_events():
    """Get all activity events"""
    limit = request.args.get('limit', 100, type=int)
    events = activity_logger.get_events(limit)
    return jsonify({'events': events})

@app.route('/api/verify-watermark', methods=['POST'])
def verify_watermark():
    """Verify watermark of a file"""
    data = request.get_json()
    file_name = data.get('file_name', '')
    provided_hash = data.get('hash', '')
    
    # Look up in registry
    result = watermark_engine.verify(file_name, provided_hash, DB_PATH)
    
    activity_logger.log_event({
        'event_type': 'VERIFICATION',
        'file_name': file_name,
        'action': 'VERIFY',
        'username': data.get('username', 'investigator'),
        'severity': 'INFO',
        'details': f'Watermark verification: {"MATCHED" if result["verified"] else "FAILED"}'
    })
    
    return jsonify(result)

@app.route('/api/simulate-access', methods=['POST'])
def simulate_access():
    """Simulate unauthorized file access for demo"""
    data = request.get_json() or {}
    file_name = data.get('file_name', '')
    action = data.get('action', 'OPEN')
    attacker = data.get('username', 'intruder_user')
    
    if not file_name:
        # Pick a random honey file
        files = generator.list_honey_files()
        if files:
            file_name = files[0]['name']
        else:
            return jsonify({'error': 'No honey files available'}), 400
    
    # Trigger alert
    alert_id = activity_logger.trigger_alert({
        'event_type': 'INTRUSION',
        'file_name': file_name,
        'action': action,
        'username': attacker,
        'severity': 'CRITICAL',
        'details': f'[DEMO] Simulated {action} access by {attacker} on honey file {file_name}'
    })
    
    return jsonify({
        'success': True,
        'alert_id': alert_id,
        'message': f'Alert triggered for {action} on {file_name} by {attacker}',
        'file': file_name,
        'attacker': attacker,
        'action': action
    })

@app.route('/api/forensic-report', methods=['GET'])
def forensic_report():
    """Generate forensic report"""
    file_name = request.args.get('file', None)
    report = activity_logger.generate_forensic_report(file_name)
    return jsonify(report)

@app.route('/api/clear-logs', methods=['POST'])
def clear_logs():
    """Clear all logs (admin only)"""
    activity_logger.clear_logs()
    return jsonify({'success': True, 'message': 'Logs cleared'})

if __name__ == '__main__':
    # Ensure directories exist
    os.makedirs(HONEY_VAULT, exist_ok=True)
    os.makedirs(os.path.join(BASE_DIR, 'database'), exist_ok=True)
    os.makedirs(os.path.join(BASE_DIR, 'logs'), exist_ok=True)
    
    # Initialize DB
    activity_logger.init_db()
    
    print("=" * 60)
    print("  HONEY FILES SYSTEM — Cryptographic Watermarking")
    print("  Server: http://localhost:5000")
    print("  Vault:  " + HONEY_VAULT)
    print("=" * 60)
    
    app.run(debug=True, port=5000, threaded=True)