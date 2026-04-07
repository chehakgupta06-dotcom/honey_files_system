"""
File Monitoring Module
Watches honey vault for unauthorized access using watchdog
"""

import os
import threading
import time
import getpass
from datetime import datetime

try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
    WATCHDOG_AVAILABLE = True
except ImportError:
    WATCHDOG_AVAILABLE = False


class HoneyFileEventHandler(FileSystemEventHandler if WATCHDOG_AVAILABLE else object):
    def __init__(self, activity_logger, honey_vault):
        if WATCHDOG_AVAILABLE:
            super().__init__()
        self.activity_logger = activity_logger
        self.honey_vault = honey_vault
        self.ignore_patterns = ['.honey_registry.json', '__pycache__', '.DS_Store']

    def _should_ignore(self, path):
        fname = os.path.basename(path)
        return any(p in fname for p in self.ignore_patterns)

    def _get_username(self):
        try:
            return getpass.getuser()
        except:
            return 'unknown'

    def _alert(self, event_type, action, src_path, dest_path=None):
        if self._should_ignore(src_path):
            return
        
        file_name = os.path.basename(src_path)
        username = self._get_username()
        
        details = f"File {action}: {src_path}"
        if dest_path:
            details += f" → {dest_path}"
        
        self.activity_logger.trigger_alert({
            'event_type': event_type,
            'file_name': file_name,
            'action': action,
            'username': username,
            'severity': 'CRITICAL',
            'details': details,
            'src_path': src_path,
            'dest_path': dest_path or ''
        })

    def on_opened(self, event):
        if not event.is_directory:
            self._alert('ACCESS', 'OPENED', event.src_path)

    def on_modified(self, event):
        if not event.is_directory:
            self._alert('TAMPER', 'MODIFIED', event.src_path)

    def on_deleted(self, event):
        if not event.is_directory:
            self._alert('DESTRUCTION', 'DELETED', event.src_path)

    def on_moved(self, event):
        if not event.is_directory:
            self._alert('EXFILTRATION', 'MOVED', event.src_path, event.dest_path)

    def on_created(self, event):
        if not event.is_directory:
            fname = os.path.basename(event.src_path)
            if not self._should_ignore(event.src_path):
                self.activity_logger.log_event({
                    'event_type': 'CREATION',
                    'file_name': fname,
                    'action': 'CREATED',
                    'username': self._get_username(),
                    'severity': 'INFO',
                    'details': f'New file detected in vault: {event.src_path}'
                })


class FileMonitor:
    def __init__(self, vault_path: str, activity_logger):
        self.vault_path = vault_path
        self.activity_logger = activity_logger
        self.is_running = False
        self._observer = None
        self._poll_thread = None

    def start(self):
        """Start file system monitoring"""
        if self.is_running:
            return
        
        self.is_running = True
        
        if WATCHDOG_AVAILABLE:
            self._start_watchdog()
        else:
            self._start_polling()

    def _start_watchdog(self):
        """Use watchdog for real-time monitoring"""
        handler = HoneyFileEventHandler(self.activity_logger, self.vault_path)
        self._observer = Observer()
        self._observer.schedule(handler, self.vault_path, recursive=False)
        self._observer.start()

    def _start_polling(self):
        """Fallback polling-based monitoring"""
        def poll():
            snapshot = {}
            while self.is_running:
                try:
                    current = {}
                    if os.path.exists(self.vault_path):
                        for fname in os.listdir(self.vault_path):
                            if fname.startswith('.'):
                                continue
                            fpath = os.path.join(self.vault_path, fname)
                            if os.path.isfile(fpath):
                                stat = os.stat(fpath)
                                current[fname] = {
                                    'mtime': stat.st_mtime,
                                    'size': stat.st_size
                                }
                    
                    # Detect changes
                    for fname, info in current.items():
                        if fname in snapshot:
                            if info['mtime'] != snapshot[fname]['mtime']:
                                self.activity_logger.trigger_alert({
                                    'event_type': 'TAMPER',
                                    'file_name': fname,
                                    'action': 'MODIFIED',
                                    'username': 'detected_user',
                                    'severity': 'HIGH',
                                    'details': f'File modification detected: {fname}'
                                })
                        else:
                            if snapshot:  # Not first run
                                self.activity_logger.log_event({
                                    'event_type': 'CREATION',
                                    'file_name': fname,
                                    'action': 'CREATED',
                                    'username': 'system',
                                    'severity': 'INFO',
                                    'details': f'New file in vault: {fname}'
                                })
                    
                    # Detect deletions
                    for fname in list(snapshot.keys()):
                        if fname not in current:
                            self.activity_logger.trigger_alert({
                                'event_type': 'DESTRUCTION',
                                'file_name': fname,
                                'action': 'DELETED',
                                'username': 'detected_user',
                                'severity': 'CRITICAL',
                                'details': f'Honey file DELETED: {fname}'
                            })
                    
                    snapshot = current
                    time.sleep(2)
                except Exception as e:
                    time.sleep(5)
        
        self._poll_thread = threading.Thread(target=poll, daemon=True)
        self._poll_thread.start()

    def stop(self):
        """Stop monitoring"""
        self.is_running = False
        if self._observer:
            self._observer.stop()
            self._observer.join()
            self._observer = None