"""Run from a private systemd timer. No HTTP endpoint exposes the queue."""
import json
import logging
import os
import sqlite3
import sys
import subprocess
import time
from contextlib import closing
from datetime import date,timedelta
from pathlib import Path
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.parse import urlsplit
import server
import settings as cfg
from catalog import SELLERS

log=logging.getLogger('maintenance')
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None

def deliver(number,owner,lang,payload,version):
    if not cfg.LIVE:raise RuntimeError('Delivery disabled for demo')
    body=json.dumps(dict(number=number,owner=owner,language=lang,consent_version=version,
                         request=json.loads(payload))).encode()
    req=Request(cfg.CRM,data=body,headers={'Authorization':'Bearer '+cfg.AUTH,
        'Content-Type':'application/json','Idempotency-Key':number})
    with build_opener(NoRedirect()).open(req,timeout=8) as response:
        if not 200<=response.status<300:raise ValueError('CRM rejected request')

def drain(send=deliver,limit=20):
    with closing(sqlite3.connect(server.DB,timeout=10)) as db:
        for _ in range(limit):
            now=int(time.time())
            with db:
                db.execute('BEGIN IMMEDIATE')
                row=db.execute("""SELECT number,owner,language,payload,consent_version,attempts FROM requests
                    WHERE delivery=1 AND status in ('pending','retry','sending') AND next_try<=?
                    ORDER BY created LIMIT 1""",(now,)).fetchone()
                if not row:break
                number,attempts=row[0],row[-1]+1
                db.execute("UPDATE requests SET status='sending',next_try=?,attempts=? WHERE number=?",
                           (now+180,attempts,number))
            try:
                send(*row[:-1])
                status,error,delay='sent',None,0
            except Exception as exc:
                status='retry' if attempts<8 else 'failed'
                error,delay=type(exc).__name__,min(3600,60*2**(attempts-1))
                log.error('Delivery %s %s %s',number,status,error)
            with db:
                db.execute("UPDATE requests SET status=?,last_error=?,next_try=? WHERE number=? AND attempts=?",
                           (status,error,now+delay,number,attempts))

def maintain(folder):
    folder.mkdir(mode=0o700,parents=True,exist_ok=True)
    with closing(sqlite3.connect(server.DB)) as db:
        with db:
            db.execute('PRAGMA secure_delete=ON')
            cutoff=(f'-{cfg.RETENTION} days',)
            overdue=db.execute("SELECT count(*) FROM requests WHERE delivery=1 AND status!='sent' AND created<datetime('now',?)",cutoff).fetchone()[0]
            if overdue:
                log.error('Overdue undelivered requests require manual review: %d',overdue)
            db.execute("DELETE FROM requests WHERE (delivery=0 OR status='sent') AND created<datetime('now',?)",cutoff)
            db.execute("DELETE FROM events WHERE created<datetime('now',?)",(f'-{cfg.RETENTION} days',))
            db.execute("DELETE FROM limits WHERE expires<=?",(int(time.time()),))
        db.execute('PRAGMA wal_checkpoint(TRUNCATE)')
        dest=folder/f'chortoq-{date.today()}.sqlite3'
        tmp=dest.with_suffix('.tmp')
        with closing(sqlite3.connect(tmp)) as copy:
            db.backup(copy)
            if copy.execute('PRAGMA integrity_check').fetchone()!=('ok',):raise RuntimeError('Backup failed')
        tmp.chmod(0o600)
        tmp.replace(dest)
    if cfg.LIVE:
        # One stable group across dated files. Retain the latest recovery point.
        restic=['restic','--no-cache']
        subprocess.run(restic+['backup','--tag','chortoq',str(dest)],check=True,timeout=1800)
        subprocess.run(restic+['forget','--tag','chortoq','--group-by','host,tags',
            '--keep-last','1','--keep-within',f'{min(30,cfg.RETENTION)}d','--prune'],check=True,timeout=1800)
    for item in folder.glob('chortoq-????-??-??.sqlite3'):
        if date.fromisoformat(item.stem[8:])<=date.today()-timedelta(days=min(30,cfg.RETENTION)):
            item.unlink()
    for seller in SELLERS:
        if seller.get('expires') and date.fromisoformat(seller['expires'])<=date.today()+timedelta(days=7):
            log.warning('Seller review needed: %s %s',seller['id'],seller['sku'])

if __name__=='__main__':
    os.umask(0o077)
    server.setup()
    command=sys.argv[1]
    if command=='deliver' and cfg.LIVE:drain()
    elif command=='backup':maintain(Path(os.environ.get('BACKUP_DIR',cfg.DATA/'backups')))
    elif command=='retry' and cfg.LIVE:
        with closing(sqlite3.connect(server.DB)) as db,db:
            db.execute("UPDATE requests SET attempts=0,next_try=0,status='retry' WHERE number=? AND status='failed' AND delivery=1",(sys.argv[2],))
    else:raise SystemExit('Unknown command or live delivery disabled')
