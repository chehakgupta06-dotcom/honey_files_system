"""
Activity Logger and Forensic Records Module
SQLite-backed logging with full forensic trail
"""

import sqlite3
import json
import uuid
import hashlib
import getpass
import platform
import os
from datetime import datetime


class ActivityLogger:
    def __init__(self, db_path: str, log_path: str):
        self.db_path = db_path
        self.log_path = log_path
        self.init_db()

    def init_db(self):
        """Initialize SQLite database"""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('''CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_id TEXT UNIQUE,
            event_type TEXT,
            file_name TEXT,
            action TEXT,
            username TEXT,
            severity TEXT,
            details TEXT,
            timestamp TEXT,
            host TEXT
        )''')
        
        c.execute('''CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            alert_id TEXT UNIQUE,
            event_type TEXT,
            file_name TEXT,
            action TEXT,
            username TEXT,
            severity TEXT,
            details TEXT,
            timestamp TEXT,
            host TEXT,
            resolved INTEGER DEFAULT 0
        )''')
        
        c.execute('''CREATE TABLE IF NOT EXISTS honey_files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_id TEXT,
            name TEXT UNIQUE,
            type TEXT,
            path TEXT,
            watermark TEXT,
            created TEXT
        )''')
        
        conn.commit()
        conn.close()

    def _get_host(self):
        try:
            return platform.node()
        except:
            return 'unknown'

    def log_event(self, event: dict) -> str:
        """Log a regular activity event"""
        event_id = str(uuid.uuid4())
        timestamp = datetime.now().isoformat()
        host = self._get_host()
        
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('''INSERT OR IGNORE INTO events 
            (event_id, event_type, file_name, action, username, severity, details, timestamp, host)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (event_id, event.get('event_type', 'UNKNOWN'),
             event.get('file_name', ''), event.get('action', ''),
             event.get('username', 'unknown'), event.get('severity', 'INFO'),
             event.get('details', ''), timestamp, host))
        conn.commit()
        conn.close()
        
        # Write to log file
        self._write_log(f"[{timestamp}] [{event.get('severity','INFO')}] {event.get('event_type')} | "
                       f"User: {event.get('username')} | File: {event.get('file_name')} | "
                       f"Action: {event.get('action')} | {event.get('details','')}\n")
        
        return event_id

    def trigger_alert(self, event: dict) -> str:
        """Trigger a security alert"""
        alert_id = f"ALT-{str(uuid.uuid4())[:8].upper()}"
        timestamp = datetime.now().isoformat()
        host = self._get_host()
        
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('''INSERT OR IGNORE INTO alerts
            (alert_id, event_type, file_name, action, username, severity, details, timestamp, host)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (alert_id, event.get('event_type', 'INTRUSION'),
             event.get('file_name', ''), event.get('action', ''),
             event.get('username', 'unknown'), event.get('severity', 'CRITICAL'),
             event.get('details', ''), timestamp, host))
        conn.commit()
        conn.close()
        
        # Also log as event
        self.log_event({**event, 'event_id': alert_id})
        
        # Write alert to log file
        self._write_log(f"⚠️  ALERT [{alert_id}] [{timestamp}] HONEY FILE TRIGGERED | "
                       f"User: {event.get('username')} | File: {event.get('file_name')} | "
                       f"Action: {event.get('action')} | Severity: {event.get('severity')}\n")
        
        return alert_id

    def register_honey_file(self, metadata: dict):
        """Register a honey file in the database"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('''INSERT OR REPLACE INTO honey_files
            (file_id, name, type, path, watermark, created)
            VALUES (?, ?, ?, ?, ?, ?)''',
            (metadata.get('file_id'), metadata.get('name'),
             metadata.get('type'), metadata.get('path'),
             metadata.get('watermark'), metadata.get('created', datetime.now().isoformat())))
        conn.commit()
        conn.close()

    def get_alerts(self, limit=50) -> list:
        """Retrieve security alerts"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute('SELECT * FROM alerts ORDER BY id DESC LIMIT ?', (limit,))
        rows = [dict(row) for row in c.fetchall()]
        conn.close()
        return rows

    def get_events(self, limit=100) -> list:
        """Retrieve activity events"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute('SELECT * FROM events ORDER BY id DESC LIMIT ?', (limit,))
        rows = [dict(row) for row in c.fetchall()]
        conn.close()
        return rows

    def get_stats(self) -> dict:
        """Get system statistics"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('SELECT COUNT(*) FROM alerts')
        total_alerts = c.fetchone()[0]
        c.execute('SELECT COUNT(*) FROM events')
        total_events = c.fetchone()[0]
        c.execute('SELECT COUNT(*) FROM honey_files')
        total_files = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM alerts WHERE severity='CRITICAL'")
        critical_alerts = c.fetchone()[0]
        conn.close()
        return {
            'total_alerts': total_alerts,
            'total_events': total_events,
            'total_files': total_files,
            'critical_alerts': critical_alerts
        }

    def generate_forensic_report(self, file_name=None) -> dict:
        """Generate a forensic investigation report"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        
        if file_name:
            c.execute('SELECT * FROM alerts WHERE file_name=? ORDER BY id DESC', (file_name,))
        else:
            c.execute('SELECT * FROM alerts ORDER BY id DESC LIMIT 20')
        
        alerts = [dict(row) for row in c.fetchall()]
        
        c.execute('SELECT * FROM honey_files')
        honey_files = [dict(row) for row in c.fetchall()]
        
        conn.close()
        
        # Aggregate attackers
        attackers = {}
        for a in alerts:
            user = a.get('username', 'unknown')
            attackers[user] = attackers.get(user, 0) + 1
        
        return {
            'report_id': f"FOR-{str(uuid.uuid4())[:8].upper()}",
            'generated_at': datetime.now().isoformat(),
            'file_filter': file_name,
            'total_incidents': len(alerts),
            'top_attackers': sorted(attackers.items(), key=lambda x: x[1], reverse=True)[:5],
            'incidents': alerts[:20],
            'honey_files_deployed': len(honey_files),
            'honey_files': honey_files
        }

    def clear_logs(self):
        """Clear all logs"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('DELETE FROM events')
        c.execute('DELETE FROM alerts')
        conn.commit()
        conn.close()
        # Clear log file
        with open(self.log_path, 'w') as f:
            f.write(f"[{datetime.now().isoformat()}] Logs cleared by admin\n")

    def _write_log(self, message: str):
        """Write to log file"""
        try:
            os.makedirs(os.path.dirname(self.log_path), exist_ok=True)
            with open(self.log_path, 'a', encoding='utf-8') as f:
                f.write(message)
        except:
            pass