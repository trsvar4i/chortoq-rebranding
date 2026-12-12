"""Explicit deployment configuration. The demo never sends requests."""
import os, hmac, hashlib, secrets, time, re
from pathlib import Path
from urllib.parse import urlsplit

LIVE = os.getenv('CHORTOQ_MODE','demo') == 'production'
BASE = os.getenv('SITE_URL','http://127.0.0.1:8787').rstrip('/')
SECRET = os.getenv('FORM_SECRET', '').encode()
POLICY = os.getenv('CONSENT_VERSION','demo-v1')
RETENTION = int(os.getenv('RETENTION_DAYS','30'))
DATA = Path(os.getenv('DATA_DIR',str(Path(__file__).resolve().parent/'private')))
CRM = os.getenv('CRM_URL','')
AUTH = os.getenv('CRM_TOKEN','')
if LIVE:
    required = ('SITE_URL','CONSENT_VERSION','RETENTION_DAYS','DATA_DIR','CRM_URL','CRM_TOKEN','POLICY_DIR','BUSINESS_APPROVED','FORM_SECRET','RESTIC_REPOSITORY','RESTIC_PASSWORD_FILE')
    if not all(os.getenv(k) for k in required) or len(SECRET)<32 or RETENTION<1 or os.getenv('BUSINESS_APPROVED')!='yes':
        raise RuntimeError('Missing release settings or business approval')
    if not os.environ['RESTIC_REPOSITORY'].startswith(('s3:https://','rest:https://','sftp:')) or not Path(os.environ['RESTIC_PASSWORD_FILE']).is_file():
        raise RuntimeError('Configure remote encrypted backups')
    if not re.fullmatch(r'https://[a-zA-Z0-9.-]+',BASE) or urlsplit(CRM).scheme!='https' or not urlsplit(CRM).hostname:
        raise RuntimeError('HTTPS configuration required')
    if not DATA.is_absolute() or Path(__file__).resolve().parent in DATA.resolve().parents:
        raise RuntimeError('Production data must be outside the project')
    POLICIES={l:(Path(os.environ['POLICY_DIR'])/(l+'.txt')).read_text().strip() for l in ('ru','uz','kz','en')}
    if not all(POLICIES.values()):
        raise RuntimeError('Missing privacy text')
else:
    SECRET=SECRET or secrets.token_bytes(32)
    POLICIES={}

def sign(token,issued):
    return hmac.new(SECRET,f'{token}:{issued}:{POLICY}'.encode(),hashlib.sha256).hexdigest()

def stamp(token):
    issued=str(int(time.time()))
    return issued,sign(token,issued)

def verify(data):
    issued=data.get('issued','')
    sig=data.get('signature','')
    return bool(re.fullmatch('[0-9]{10}',issued) and re.fullmatch('[a-f0-9]{64}',sig)
                and hmac.compare_digest(sign(data.get('token',''),issued),sig)
                and 3 <= time.time()-int(issued) <= 7200)
