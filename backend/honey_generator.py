"""
Honey File Generator Module
Generates realistic decoy files with embedded watermarks
"""

import os
import json
import uuid
import hashlib
import random
from datetime import datetime, timedelta
import sqlite3


FAKE_NAMES = [
    "James Harrington", "Sarah Chen", "Michael Torres", "Emma Blackwood",
    "Robert Nakamura", "Lisa Petrov", "David Okonkwo", "Anna Müller",
    "Carlos Rivera", "Jennifer Walsh", "Ahmed Hassan", "Priya Sharma"
]

FAKE_COMPANIES = [
    "Zenith Dynamics", "Apex Solutions", "CoreTech Industries",
    "Nexus Capital", "Orion Systems", "Cipher Analytics"
]

FAKE_DOMAINS = ["zenith.com", "apex-corp.net", "coretech.io", "nexuscap.com"]


class HoneyFileGenerator:
    def __init__(self, vault_path: str, secret_key: str):
        self.vault_path = vault_path
        self.secret_key = secret_key
        self.registry = {}  # file_name -> metadata
        os.makedirs(vault_path, exist_ok=True)

    def _generate_watermark(self, content: str, file_id: str) -> str:
        """Generate SHA-256 watermark from content + secret"""
        data = f"{file_id}:{content[:256]}:{self.secret_key}"
        return hashlib.sha256(data.encode()).hexdigest()

    def _embed_watermark(self, content: str, watermark: str, file_id: str) -> str:
        """Embed watermark invisibly at end of file"""
        marker = f"\n\n[WATERMARK_ID:{file_id}] [HASH:{watermark[:16]}...] [GENERATED:{datetime.now().isoformat()}]"
        return content + marker

    def generate(self, file_type: str) -> dict:
        """Generate a honey file of specified type"""
        generators = {
            'report': self._gen_confidential_report,
            'salary': self._gen_salary_data,
            'client_list': self._gen_client_list,
            'credentials': self._gen_credentials_file,
            'database_backup': self._gen_db_backup,
            'strategy': self._gen_strategy_doc,
            'api_keys': self._gen_api_keys,
        }
        
        gen_func = generators.get(file_type, self._gen_confidential_report)
        file_id = str(uuid.uuid4())[:8].upper()
        
        name, content = gen_func(file_id)
        watermark = self._generate_watermark(content, file_id)
        final_content = self._embed_watermark(content, watermark, file_id)
        
        file_path = os.path.join(self.vault_path, name)
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(final_content)
        
        metadata = {
            'file_id': file_id,
            'name': name,
            'type': file_type,
            'path': file_path,
            'watermark': watermark,
            'created': datetime.now().isoformat(),
            'size': len(final_content),
            'status': 'deployed'
        }
        
        self.registry[name] = metadata
        self._save_to_registry(metadata)
        
        return metadata

    def _save_to_registry(self, metadata: dict):
        """Save metadata to JSON registry"""
        registry_path = os.path.join(self.vault_path, '.honey_registry.json')
        registry = {}
        if os.path.exists(registry_path):
            with open(registry_path, 'r') as f:
                try:
                    registry = json.load(f)
                except:
                    registry = {}
        registry[metadata['name']] = metadata
        with open(registry_path, 'w') as f:
            json.dump(registry, f, indent=2)

    def list_honey_files(self) -> list:
        """List all deployed honey files"""
        registry_path = os.path.join(self.vault_path, '.honey_registry.json')
        if not os.path.exists(registry_path):
            return []
        with open(registry_path, 'r') as f:
            try:
                registry = json.load(f)
                return [v for v in registry.values() if os.path.exists(v.get('path', ''))]
            except:
                return []

    # ── Content Generators ──────────────────────────────────────────────

    def _gen_confidential_report(self, file_id: str):
        company = random.choice(FAKE_COMPANIES)
        quarter = random.choice(['Q1', 'Q2', 'Q3', 'Q4'])
        year = random.randint(2023, 2024)
        revenue = random.randint(2, 50) * 1000000
        
        content = f"""CONFIDENTIAL — INTERNAL USE ONLY
{company} | {quarter} {year} Executive Report
Document ID: RPT-{file_id}
Classification: RESTRICTED

EXECUTIVE SUMMARY
━━━━━━━━━━━━━━━━
This document contains proprietary financial and strategic information.
Unauthorized distribution is strictly prohibited.

FINANCIAL HIGHLIGHTS
• Total Revenue:       ${revenue:,}
• Operating Margin:    {random.randint(12,35)}%
• Net Income:          ${int(revenue * 0.18):,}
• YoY Growth:          +{random.randint(5,42)}%
• EBITDA:              ${int(revenue * 0.22):,}

KEY METRICS
• Active Customers:    {random.randint(800, 50000):,}
• Employee Count:      {random.randint(200, 5000):,}
• R&D Investment:      ${random.randint(500000, 5000000):,}
• Market Share:        {random.randint(8, 35)}%

STRATEGIC INITIATIVES
1. Global Expansion into Southeast Asia markets (Budget: $12M)
2. AI-Driven Product Automation — Phase 2 Rollout
3. Acquisition targets: [REDACTED — Board Eyes Only]
4. Cost restructuring — 15% operational efficiency target

RISK FACTORS
• Regulatory scrutiny in EU markets
• Supply chain disruption (High Risk)
• Talent retention in engineering division

Prepared by: {random.choice(FAKE_NAMES)}, CFO
Date: {(datetime.now() - timedelta(days=random.randint(1,30))).strftime('%B %d, %Y')}
"""
        return f"Q{random.randint(1,4)}_Executive_Report_{year}_CONFIDENTIAL.txt", content

    def _gen_salary_data(self, file_id: str):
        rows = ["CONFIDENTIAL SALARY DATABASE — HR RESTRICTED",
                f"Export ID: SAL-{file_id}",
                f"Generated: {datetime.now().strftime('%Y-%m-%d')}",
                "=" * 60,
                f"{'Employee Name':<25} {'Role':<30} {'Salary':>12} {'Bonus':>10} {'Dept':<15}",
                "-" * 95]
        
        roles = ['Senior Engineer', 'Product Manager', 'VP Engineering', 'Data Scientist',
                 'DevOps Lead', 'Security Analyst', 'CTO', 'Director of Sales', 'ML Engineer']
        depts = ['Engineering', 'Product', 'Security', 'Sales', 'Operations', 'Finance']
        
        for _ in range(random.randint(15, 25)):
            name = random.choice(FAKE_NAMES)
            role = random.choice(roles)
            salary = random.randint(85000, 320000)
            bonus = random.randint(5000, 80000)
            dept = random.choice(depts)
            rows.append(f"{name:<25} {role:<30} ${salary:>10,} ${bonus:>8,} {dept:<15}")
        
        rows += ["", f"Total Headcount: {random.randint(15,25)}",
                 f"Total Salary Spend: ${random.randint(2000000, 8000000):,}",
                 "WARNING: This file is monitored. Unauthorized access will be prosecuted."]
        
        return f"HR_Salary_Database_{datetime.now().year}_RESTRICTED.txt", "\n".join(rows)

    def _gen_client_list(self, file_id: str):
        lines = [
            "CONFIDENTIAL CLIENT DATABASE",
            f"Record ID: CLI-{file_id}",
            f"Last Updated: {datetime.now().strftime('%Y-%m-%d')}",
            "CLASSIFICATION: TOP SECRET — SALES & LEGAL ONLY",
            "=" * 70
        ]
        
        sectors = ['Financial Services', 'Healthcare', 'Defense', 'Technology', 'Energy']
        for i in range(random.randint(12, 20)):
            company = f"Client_{random.choice(['Alpha','Beta','Gamma','Delta','Sigma','Omega'])}_{random.randint(100,999)}"
            contact = random.choice(FAKE_NAMES)
            email = f"{contact.lower().replace(' ', '.')[:12]}@{random.choice(FAKE_DOMAINS)}"
            contract_val = random.randint(50000, 5000000)
            sector = random.choice(sectors)
            lines.append(f"\n[{i+1:02d}] {company}")
            lines.append(f"    Contact:  {contact}")
            lines.append(f"    Email:    {email}")
            lines.append(f"    Value:    ${contract_val:,}")
            lines.append(f"    Sector:   {sector}")
            lines.append(f"    NDA:      YES | Active Contract: YES")
        
        lines.append("\n\nThis document contains personally identifiable information (PII).")
        lines.append("Exfiltration of this data constitutes a federal crime.")
        
        return f"Client_Master_List_CONFIDENTIAL_{file_id}.txt", "\n".join(lines)

    def _gen_credentials_file(self, file_id: str):
        content = f"""# PRODUCTION CREDENTIALS — STRICTLY CONFIDENTIAL
# Document: CRED-{file_id}
# NEVER commit to version control
# Last rotated: {(datetime.now() - timedelta(days=random.randint(1,90))).strftime('%Y-%m-%d')}

[DATABASE]
DB_HOST=prod-db-cluster.{random.choice(FAKE_DOMAINS)}
DB_PORT=5432
DB_NAME=production_main
DB_USER=prod_admin
DB_PASS={uuid.uuid4().hex[:20]}

[AWS]
AWS_ACCESS_KEY_ID=AKIA{uuid.uuid4().hex[:16].upper()}
AWS_SECRET_ACCESS_KEY={uuid.uuid4().hex}
AWS_REGION=us-east-1
S3_BUCKET=prod-data-{random.randint(10000,99999)}

[API KEYS]
STRIPE_SECRET_KEY=sk_live_{uuid.uuid4().hex}
SENDGRID_API_KEY=SG.{uuid.uuid4().hex}.{uuid.uuid4().hex[:22]}
TWILIO_AUTH_TOKEN={uuid.uuid4().hex}

[INTERNAL SERVICES]
INTERNAL_API_SECRET={uuid.uuid4().hex}
JWT_SIGNING_SECRET={uuid.uuid4().hex}
ENCRYPTION_MASTER_KEY={uuid.uuid4().hex[:32].upper()}

[SSH]
bastion_host=bastion.internal.{random.choice(FAKE_DOMAINS)}
jump_user=sysadmin
key_fingerprint=SHA256:{uuid.uuid4().hex[:43]}

# This file is cryptographically watermarked.
# Any leak will be traced to the accessor.
"""
        return f"production.credentials.env", content

    def _gen_db_backup(self, file_id: str):
        rows = [f"-- DATABASE BACKUP DUMP — CONFIDENTIAL",
                f"-- Backup ID: DB-{file_id}",
                f"-- Created: {datetime.now().isoformat()}",
                f"-- Source: PRODUCTION SERVER",
                "", "BEGIN TRANSACTION;", ""]
        
        tables = ['users', 'payments', 'api_tokens', 'admin_accounts']
        for table in tables:
            rows.append(f"-- Table: {table}")
            rows.append(f"CREATE TABLE IF NOT EXISTS {table} (")
            rows.append("  id INTEGER PRIMARY KEY,")
            rows.append("  created_at TIMESTAMP,")
            rows.append("  data TEXT")
            rows.append(");")
            for _ in range(random.randint(3, 8)):
                uid = uuid.uuid4().hex[:8]
                rows.append(f"INSERT INTO {table} VALUES ({random.randint(1000,9999)}, '{datetime.now().isoformat()}', 'ENCRYPTED:{uid}');")
            rows.append("")
        
        rows += ["COMMIT;", "", "-- END OF BACKUP", "-- WARNING: This backup is monitored for unauthorized access"]
        return f"production_backup_{datetime.now().strftime('%Y%m%d')}.sql", "\n".join(rows)

    def _gen_strategy_doc(self, file_id: str):
        content = f"""CLASSIFIED STRATEGIC DOCUMENT
{random.choice(FAKE_COMPANIES)} — Board Level Confidential
Document Ref: STRAT-{file_id}

2025 PRODUCT ROADMAP & ACQUISITION STRATEGY

UPCOMING PRODUCT LAUNCHES (UNDER EMBARGO)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. Project NEXUS — AI-powered analytics platform (Launch: Q2 2025)
   Budget: $8.2M | Expected ARR: $45M
   
2. Project STEALTH — Zero-trust security suite (Launch: Q3 2025)
   Budget: $3.1M | Target Market: Fortune 500
   
3. Project AURORA — Consumer mobile app
   Budget: $1.8M | Beta Users: 50,000 preregistered

ACQUISITION TARGETS (CONFIDENTIAL)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• DataStream Inc — Valuation $230M (bid: $195M, pending)
• SecureCloud Ltd — Valuation $85M (bid: $72M, LOI signed)
• [REDACTED] — Classified Board Discussion

COMPETITIVE INTELLIGENCE
━━━━━━━━━━━━━━━━━━━━━━━
Competitor A pricing model vulnerability: [SEE APPENDIX C]
Market displacement strategy: Aggressive pricing in SMB segment
Patent filing timeline: 3 applications pending — DO NOT DISCLOSE

Prepared: {datetime.now().strftime('%B %Y')}
Author: {random.choice(FAKE_NAMES)}, Chief Strategy Officer
Distribution: C-Suite Only
"""
        return f"Strategic_Roadmap_2025_BOARD_ONLY.txt", content

    def _gen_api_keys(self, file_id: str):
        content = f"""API KEYS AND ACCESS TOKENS — TOP SECRET
Vault Entry: API-{file_id}
Last Audit: {datetime.now().strftime('%Y-%m-%d')}

SERVICE                    KEY
─────────────────────────────────────────────────────────────
Google Cloud               AIza{uuid.uuid4().hex[:35]}
OpenAI                     sk-proj-{uuid.uuid4().hex}{uuid.uuid4().hex[:10]}
GitHub PAT                 ghp_{uuid.uuid4().hex[:36]}
Slack Bot                  xoxb-{random.randint(10000,99999)}-{uuid.uuid4().hex[:24]}
PagerDuty                  {uuid.uuid4().hex[:20]}
Datadog                    {uuid.uuid4().hex}
New Relic                  NRAK-{uuid.uuid4().hex[:27].upper()}
Cloudflare                 {uuid.uuid4().hex}{uuid.uuid4().hex[:8]}

2FA BACKUP CODES (MASTER ADMIN)
────────────────────────────────
{' '.join([uuid.uuid4().hex[:6].upper() for _ in range(8)])}

NOTE: These keys grant full production access.
This file is under 24/7 cryptographic monitoring.
"""
        return f"API_Master_Keys_VAULT_{file_id}.txt", content