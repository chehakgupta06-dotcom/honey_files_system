"""
Cryptographic Watermarking Module
SHA-256 based watermark generation and verification
"""

import hashlib
import hmac
import json
import sqlite3
import os
from datetime import datetime


class WatermarkEngine:
    def __init__(self, secret_key: str):
        self.secret_key = secret_key

    def generate(self, file_id: str, content: str) -> dict:
        """Generate a cryptographic watermark"""
        # Primary SHA-256 hash
        primary_data = f"{file_id}:{content[:256]}:{self.secret_key}"
        primary_hash = hashlib.sha256(primary_data.encode()).hexdigest()
        
        # HMAC for authenticity
        hmac_sig = hmac.new(
            self.secret_key.encode(),
            f"{file_id}:{primary_hash}".encode(),
            hashlib.sha256
        ).hexdigest()
        
        # Short fingerprint
        fingerprint = primary_hash[:16].upper()
        
        return {
            'file_id': file_id,
            'primary_hash': primary_hash,
            'hmac_signature': hmac_sig,
            'fingerprint': fingerprint,
            'generated_at': datetime.now().isoformat(),
            'algorithm': 'SHA-256 + HMAC-SHA256'
        }

    def verify(self, file_name: str, provided_hash: str, db_path: str) -> dict:
        """Verify a watermark against the registry"""
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute(
                "SELECT watermark, file_id, created, type FROM honey_files WHERE name = ?",
                (file_name,)
            )
            row = cursor.fetchone()
            conn.close()
            
            if not row:
                return {
                    'verified': False,
                    'reason': 'File not found in registry',
                    'file_name': file_name,
                    'timestamp': datetime.now().isoformat()
                }
            
            stored_hash, file_id, created, ftype = row
            
            # Compare hashes
            match = hmac.compare_digest(
                stored_hash.lower().strip(),
                provided_hash.lower().strip()
            ) if provided_hash else False
            
            return {
                'verified': match,
                'file_name': file_name,
                'file_id': file_id,
                'file_type': ftype,
                'stored_hash': stored_hash,
                'provided_hash': provided_hash,
                'fingerprint': stored_hash[:16].upper() if stored_hash else None,
                'origin': 'HONEY_FILE_SYSTEM',
                'deployed_at': created,
                'algorithm': 'SHA-256',
                'reason': 'Hash matched — file origin confirmed' if match else 'Hash mismatch',
                'timestamp': datetime.now().isoformat()
            }
        
        except Exception as e:
            return {
                'verified': False,
                'reason': f'Verification error: {str(e)}',
                'file_name': file_name,
                'timestamp': datetime.now().isoformat()
            }

    def extract_watermark_from_file(self, file_path: str) -> dict:
        """Extract embedded watermark metadata from a file"""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            # Parse watermark line
            import re
            match = re.search(r'\[WATERMARK_ID:([A-Z0-9]+)\].*\[HASH:([A-F0-9\.]+)\].*\[GENERATED:([^\]]+)\]', content)
            if match:
                return {
                    'found': True,
                    'file_id': match.group(1),
                    'hash_preview': match.group(2),
                    'generated': match.group(3),
                    'file_path': file_path
                }
            return {'found': False, 'file_path': file_path}
        except Exception as e:
            return {'found': False, 'error': str(e), 'file_path': file_path}