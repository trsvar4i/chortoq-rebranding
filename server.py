from urllib.parse import urlsplit, parse_qsl
from pathlib import Path
from contextlib import closing
from uuid import uuid4
import os
import sqlite3
from ipaddress import ip_address
import json
import re
import sys

import settings as cfg
import time, logging, mimetypes, hashlib, hmac
from http import HTTPStatus
from urllib.parse import urlencode,quote
from wsgiref.simple_server import make_server, WSGIServer, WSGIRequestHandler
from socketserver import ThreadingMixIn
from catalog import canonical_sku,SELLERS
from pages import render, PAGES, LANGS, PREFIX
from catalog import PUBLIC, ROOT, OFFICES, GOALS, line_of, VARIANTS

DB=cfg.DATA/('live.sqlite3' if cfg.LIVE else 'requests.sqlite3')
log=logging.getLogger('chortoq')
if cfg.LIVE:
    logging.basicConfig(level=logging.INFO)
    log.setLevel(logging.INFO)

def setup():
    DB.parent.mkdir(mode=0o700,exist_ok=True)
    with closing(sqlite3.connect(DB)) as conn:
        conn.executescript("""
        PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS limits(bucket TEXT PRIMARY KEY,expires INTEGER,hits INTEGER);
        CREATE TABLE IF NOT EXISTS totals(day TEXT,kind TEXT,language TEXT,sku TEXT,city TEXT,seller TEXT,n INTEGER,
            PRIMARY KEY(day,kind,language,sku,city,seller));
        CREATE TABLE IF NOT EXISTS requests(
            token TEXT PRIMARY KEY, number TEXT UNIQUE, created TEXT DEFAULT CURRENT_TIMESTAMP,
            owner TEXT, language TEXT, payload TEXT, status TEXT DEFAULT 'pending');
        CREATE TABLE IF NOT EXISTS events(
            created TEXT DEFAULT CURRENT_TIMESTAMP, kind TEXT, language TEXT, sku TEXT, city TEXT, seller TEXT);
        """)
        columns={row[1] for row in conn.execute("pragma table_info(requests)")}
        for key,kind in [('consent_version','TEXT'),('attempts','INTEGER DEFAULT 0'),('next_try','INTEGER DEFAULT 0'),
                         ('delivery','INTEGER DEFAULT 0'),('last_error','TEXT')]:
            if key not in columns:
                conn.execute(f'ALTER TABLE requests ADD COLUMN {key} {kind}')
    DB.chmod(0o600)

def validate(data):
    errors={}
    for field in ('country','company','name'):
        if not data.get(field):
            errors[field]='Заполните поле'
    goal=data.get('goal')
    if goal not in GOALS:
        errors['goal']='Выберите цель'
    if goal!='export' and not data.get('city'):
        errors['city']='Укажите город или регион'
    if data.get('sku') and not line_of(data['sku']):
        errors['sku']='Этот вариант недоступен. Выберите другой формат.'
    mail=data.get('email','')
    phone=data.get('phone','')
    if not mail and not phone:
        errors['email']='Укажите телефон или почту'
    if mail and not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',mail):
        errors['email']='Проверьте почту'
    if phone and (not re.fullmatch(r'[+]?[\d ()-]+',phone) or not 7<=len(re.sub(r'\D','',phone))<=15):
        errors['phone']='Проверьте телефон'
    if data.get('unit') not in (None,'','pieces','boxes','pallets'):
        errors['amount']='Укажите количество и единицу или выберите уточнение'
    if not data.get('unknown') and (goal in ('retail','wholesale') or data.get('amount')):
        if not re.fullmatch('[1-9][0-9]{0,8}',data.get('amount','')) or data.get('unit') not in ('pieces','boxes','pallets'):
            errors['amount']='Укажите количество и единицу или выберите уточнение'
    if not re.fullmatch('[a-f0-9]{32}',data.get('token','')):
        errors['save']='Обновите страницу'
    if data.get('consent')!='yes':
        errors['consent']='Подтвердите согласие'
    for k,v in data.items():
        if len(v)>(1500 if k=='note' else 180):
            errors[k if k in ('note','company','country','city','name','email','phone') else 'save']='Слишком длинное значение'
    return errors

def save(data,lang):
    goal=data['goal']
    city=data.get('city','').casefold()
    territory=next((region for region in OFFICES if city==region.casefold()),None)
    if city in ('tashkent','toshkent','ташкент'):
        territory='Ташкент'
    owner='export' if goal=='export' else goal+':'+OFFICES[territory] if territory else 'sales'
    payload=json.dumps({k:v for k,v in data.items() if k not in ('token','signature','issued','website')},ensure_ascii=False,sort_keys=True)
    with closing(sqlite3.connect(DB)) as conn, conn:
        number='CH-'+uuid4().hex[:12].upper()
        conn.execute('INSERT INTO requests(token,number,owner,language,payload,consent_version,delivery) VALUES(?,?,?,?,?,?,?) ON CONFLICT(token) DO NOTHING',
                     (data['token'],number,owner,lang,payload,cfg.POLICY,int(cfg.LIVE)))
        result,previous=conn.execute('SELECT number,payload FROM requests WHERE token=?',(data['token'],)).fetchone()
        if previous!=payload:
            raise ValueError('token reused')
    return result

def route(url):
    parts=urlsplit(url)
    first=parts.path.split('/')[1]
    lang=first if first in LANGS[1:] else 'ru'
    path=parts.path[len(PREFIX[lang]):] or '/'
    query={k:v[:100] for k,v in parse_qsl(parts.query,max_num_fields=50) if k in {'sku','city','market','goal','amount','unit','pack'}}
    return lang,path,query

def limited(ip,kind,cap):
    now=int(time.time())
    bucket=hmac.new(cfg.SECRET,(ip+kind).encode(),hashlib.sha256).hexdigest()
    with closing(sqlite3.connect(DB)) as db,db:
        db.execute('DELETE FROM limits WHERE expires<=?',(now,))
        db.execute('INSERT INTO limits VALUES(?,?,1) ON CONFLICT(bucket) DO UPDATE SET hits=hits+1',(bucket,now+60))
        return db.execute('SELECT hits FROM limits WHERE bucket=?',(bucket,)).fetchone()[0]>cap

def post(env,lang,path,q,reply):
    if path not in ('/request/','/events/'):
        return reply(404)
    origin=env.get('HTTP_ORIGIN','')
    expected=cfg.BASE if cfg.LIVE else 'http://'+env.get('HTTP_HOST','')
    if origin!=expected or (not cfg.LIVE and not re.fullmatch(r'http://(?:127\.0\.0\.1|localhost)(?::[0-9]+)?',origin)):
        return reply(403)
    size=env.get('CONTENT_LENGTH','')
    if not size:return reply(411)
    if not re.fullmatch('[0-9]{1,10}',size):return reply(400)
    if int(size)>24000:return reply(413)
    if env.get('CONTENT_TYPE','').split(';')[0].lower()!='application/x-www-form-urlencoded':
        return reply(415)
    ip=env.get('HTTP_X_REAL_IP') if cfg.LIVE else env.get('REMOTE_ADDR')
    if cfg.LIVE:
        try:
            ip=str(ip_address(ip or ''))
        except ValueError:
            log.error('Missing or invalid X-Real-IP from reverse proxy')
            return reply(500)
    if limited(ip or 'unknown',path,20 if path=='/request/' else 60):
        return reply(429,extra=[('Retry-After','60')])
    try:
        data=dict(parse_qsl(env['wsgi.input'].read(int(size)).decode(),keep_blank_values=True,max_num_fields=40,errors='strict'))
    except ValueError:
        return reply(400)
    if path=='/events/':
        kind,sku,city,seller=(data.get(k,'') for k in ('kind','sku','city','seller'))
        if data.get('consent')!='yes' or kind not in ('retailer','variant','search','request') or (sku and not line_of(sku)):
            return reply(400)
        with closing(sqlite3.connect(DB)) as db,db:
            db.execute("""INSERT INTO totals VALUES(date('now'),?,?,?,?,?,1)
                ON CONFLICT(day,kind,language,sku,city,seller) DO UPDATE SET n=n+1""",
                (kind,lang,sku,city if city in OFFICES else '',seller if seller in {s['id'] for s in SELLERS} else ''))
        return reply(204)
    if data.get('website'):return reply(403)
    allowed='company name country city goal email phone amount unit unknown sku note token consent'.split()
    fields={k:data[k].strip() for k in allowed if k in data}
    fields['unknown']='on' if fields.get('unknown')=='on' else ''
    if fields['unknown']:
        fields.update(amount='',unit='')
    errors=validate(fields)
    if cfg.verify(data):
        if errors:
            fields.update(issued=data['issued'],signature=data['signature'])
    else:
        errors['save']='Проверьте данные и повторите отправку'
    if 'save' in errors:
        for key in ('token','signature','issued'):fields.pop(key,None)
    if errors:
        return reply(422,render(lang,path,q,fields,errors))
    try:
        number=save(fields,lang)
    except ValueError:
        fields.pop('token',None)
        return reply(409,render(lang,path,q,fields,{'save':'Обновите страницу'}))
    return reply(200,render(lang,path,q,receipt=number))

def blocks(file,start,length):
    with file.open('rb') as stream:
        stream.seek(start)
        while length:
            chunk=stream.read(min(length,65536))
            if not chunk:break
            length-=len(chunk)
            yield chunk

def static(env,path,reply):
    file=PUBLIC/path[1:]
    if not file.is_file() or PUBLIC not in file.resolve().parents:return reply(404)
    total=file.stat().st_size
    start,end=0,total-1
    headers=[('Accept-Ranges','bytes')]
    status=200
    if env.get('HTTP_RANGE'):
        m=re.fullmatch(r'bytes=([0-9]{0,18})-([0-9]{0,18})',env['HTTP_RANGE'])
        if m and m[1]:
            start=int(m[1])
            if m[2]:end=min(end,int(m[2]))
        elif m and m[2]:start=max(0,total-int(m[2]))
        else:start=total
        if start>end:return reply(416,extra=[('Content-Range',f'bytes */{total}')])
        status=206
        headers.append(('Content-Range',f'bytes {start}-{end}/{total}'))
    return reply(status,blocks(file,start,end-start+1),mimetypes.guess_type(path)[0] or 'application/octet-stream',
        headers,end-start+1,'public, max-age=31536000, immutable' if re.fullmatch(r'v=[a-f0-9]{12}',env.get('QUERY_STRING','')) else 'no-cache')

def handle(env,reply):
    path=env['PATH_INFO']
    query=env.get('QUERY_STRING','')
    method=env['REQUEST_METHOD']
    if not re.fullmatch(r'/[A-Za-z0-9._/-]*',path) or '//' in path or '..' in path or '/./' in path:
        return reply(400)
    if method not in ('GET','HEAD','POST'):return reply(405)
    if method!='POST':
        if path.startswith('/assets/') or path in ('/style.css','/film.css','/pages.css','/site.js','/film.js'):
            return static(env,path,reply)
        if path=='/favicon.ico':return reply(302,extra=[('Location','/assets/logo-symbol.svg')])
        if path=='/healthz':
            with closing(sqlite3.connect(DB)) as db:
                db.execute('SELECT 1 FROM requests LIMIT 1').fetchone()
                if cfg.LIVE and db.execute("SELECT 1 FROM requests WHERE delivery=1 AND (status='failed' OR (status!='sent' AND created<datetime('now','-10 minutes'))) LIMIT 1").fetchone():
                    return reply(503)
            return reply(200,'ok','text/plain')
        if path=='/robots.txt':
            return reply(200,'User-agent: *\n'+('Allow: /' if cfg.LIVE else 'Disallow: /')+'\nSitemap: '+cfg.BASE+'/sitemap.xml\n','text/plain')
        if path=='/sitemap.xml':
            urls=''.join(f'<url><loc>{cfg.BASE}{pref}{page}</loc></url>' for pref in PREFIX.values() for page in PAGES)
            return reply(200,'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+urls+'</urlset>','application/xml')
    try:lang,local,q=route(path+'?'+query)
    except ValueError:return reply(400)
    if method=='POST':return post(env,lang,local,q,reply)
    canonical=local[:-10] if local.endswith('/index.html') else local.rstrip('/')+'/'
    sku=canonical_sku(q.get('sku',''))
    if canonical in PAGES and (path!=PREFIX[lang]+canonical or sku!=q.get('sku','')):
        if sku:q['sku']=sku
        return reply(301,extra=[('Location',PREFIX[lang]+canonical+('?' + urlencode(q) if q else ''))])
    html=render(lang,local,q)
    if env.get('HTTP_SAVE_DATA')=='on':html=html.replace('<video class=', '<video data-save="true" class=',1)
    return reply(200 if local in PAGES else 404,html)

def application(env,start_response):
    started=time.monotonic()
    def reply(status,body='',mime='text/html; charset=utf-8',extra=(),length=None,cache='no-store'):
        if isinstance(body,str):
            body=body.encode('utf8')
            length=len(body)
            body=[body]
        headers=[('Content-Type',mime),('Cache-Control',cache),('X-Content-Type-Options','nosniff'),
            ('X-Frame-Options','DENY'),('Referrer-Policy','strict-origin'),('Permissions-Policy','camera=(), microphone=(), geolocation=()'),
            ('Content-Security-Policy',"default-src 'self'; style-src 'self'; img-src 'self' data:; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'self'")]
        if status!=204:headers.append(('Content-Length',str(length)))
        if cfg.LIVE:headers.append(('Strict-Transport-Security','max-age=31536000'))
        else:headers.append(('X-Robots-Tag','noindex, nofollow'))
        start_response(f'{status} {HTTPStatus(status).phrase}',headers+list(extra))
        path=env.get('PATH_INFO','')
        log.info('%s %s %d %.1fms',env['REQUEST_METHOD'],path if path in PAGES or path in ('/healthz','/events/') else 'other',status,1000*(time.monotonic()-started))
        return [] if env['REQUEST_METHOD']=='HEAD' or status==204 else body
    try:return handle(env,reply)
    except Exception as exc:
        log.error('Request failed: %s',type(exc).__name__)
        return reply(503 if isinstance(exc,sqlite3.Error) else 500,'<!doctype html><meta charset="utf-8"><title>CHORTOQ</title><h1>CHORTOQ</h1><p>Сервис временно недоступен. Повторите попытку позже.</p><a href="/">Главная</a>')

class Local(ThreadingMixIn,WSGIServer):
    daemon_threads=True
class Quiet(WSGIRequestHandler):
    def log_message(self,*args):pass

if __name__=='__main__':
    if cfg.LIVE:raise SystemExit('Use production WSGI service')
    logging.basicConfig(level=logging.INFO)
    setup()
    port=int(sys.argv[1]) if len(sys.argv)>1 else 8787
    if not os.getenv('SITE_URL'):cfg.BASE=f'http://127.0.0.1:{port}'
    make_server('127.0.0.1',port,application,Local,Quiet).serve_forever()
