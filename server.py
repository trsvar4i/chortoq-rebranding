from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qsl
from pathlib import Path
from contextlib import closing
from uuid import uuid4
import os
import sqlite3
import json
import re
import sys

from pages import render, PAGES, LANGS, PREFIX
from catalog import PUBLIC, ROOT, OFFICES, GOALS, line_of, VARIANTS

DB=ROOT/'private'/'requests.sqlite3'

def setup():
    DB.parent.mkdir(mode=0o700,exist_ok=True)
    with closing(sqlite3.connect(DB)) as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS requests(
            token TEXT PRIMARY KEY, number TEXT UNIQUE, created TEXT DEFAULT CURRENT_TIMESTAMP,
            owner TEXT, language TEXT, payload TEXT, status TEXT DEFAULT 'pending');
        CREATE TABLE IF NOT EXISTS events(
            created TEXT DEFAULT CURRENT_TIMESTAMP, kind TEXT, language TEXT, sku TEXT, city TEXT, seller TEXT);
        """)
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
    if not data.get('unknown') and (goal in ('retail','wholesale') or data.get('amount')):
        if not re.fullmatch('[1-9][0-9]{0,8}',data.get('amount','')) or data.get('unit') not in ('pieces','boxes','pallets'):
            errors['amount']='Укажите количество и единицу или выберите уточнение'
    if not re.fullmatch('[a-f0-9]{32}',data.get('token','')):
        errors['save']='Обновите страницу'
    return errors

def save(data,lang):
    goal=data['goal']
    city=data.get('city','').casefold()
    territory=next((region for region in OFFICES if city==region.casefold()),None)
    if city in ('tashkent','toshkent','ташкент'):
        territory='Ташкент'
    owner='export' if goal=='export' else goal+':'+OFFICES[territory] if territory else 'sales'
    payload=json.dumps({k:v for k,v in data.items() if k!='token'},ensure_ascii=False,sort_keys=True)
    with closing(sqlite3.connect(DB)) as conn, conn:
        number='CH-'+uuid4().hex[:12].upper()
        conn.execute('INSERT INTO requests(token,number,owner,language,payload) VALUES(?,?,?,?,?) ON CONFLICT(token) DO NOTHING',
                     (data['token'],number,owner,lang,payload))
        result,previous=conn.execute('SELECT number,payload FROM requests WHERE token=?',(data['token'],)).fetchone()
        if previous!=payload:
            raise ValueError('token reused')
    return result

def route(url):
    parts=urlsplit(url)
    first=parts.path.split('/')[1]
    lang=first if first in LANGS[1:] else 'ru'
    path=parts.path[len(PREFIX[lang]):] or '/'
    query={k:v[:100] for k,v in parse_qsl(parts.query) if k in {'sku','city','market','goal','amount','unit'}}
    return lang,path,query

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,directory=str(PUBLIC),**kwargs)

    def log_message(self,*args):
        pass

    def list_directory(self,path):
        self.send_error(404)

    def page(self,code,html,head=False):
        content=html.encode()
        self.send_response(code)
        self.send_header('Content-Type','text/html; charset=utf-8')
        self.send_header('Content-Length',str(len(content)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','strict-origin')
        self.end_headers()
        if not head:
            self.wfile.write(content)

    def do_HEAD(self):
        self.do_GET(True)

    def do_GET(self,head=False):
        raw=urlsplit(self.path)
        if raw.path.startswith('/assets/') or raw.path in ('/style.css','/film.css','/pages.css','/site.js','/film.js'):
            if raw.path.endswith('.mp4') and self.headers.get('Range'):
                video=(PUBLIC/'assets/chortoq-premium.mp4').read_bytes()
                match=re.fullmatch(r'bytes=(\d+)-(\d*)',self.headers['Range'])
                if not match:
                    return self.send_error(416)
                start=int(match[1])
                end=min(int(match[2] or len(video)-1),len(video)-1)
                if start>end:
                    return self.send_error(416)
                self.send_response(206)
                self.send_header('Content-Type','video/mp4')
                self.send_header('Content-Length',str(end-start+1))
                self.send_header('Content-Range',f'bytes {start}-{end}/{len(video)}')
                self.send_header('Accept-Ranges','bytes')
                self.end_headers()
                if not head:
                    self.wfile.write(video[start:end+1])
                return
            return super().do_HEAD() if head else super().do_GET()
        lang,path,q=route(self.path)
        if path.endswith('/index.html') or not raw.path.endswith('/') and (path+'/' in PAGES or path=='/'):
            self.send_response(301)
            self.send_header('Location',PREFIX[lang]+path.replace('index.html','').rstrip('/')+'/'+('?' +raw.query if raw.query else ''))
            self.end_headers()
            return
        self.page(200 if path in PAGES else 404,render(lang,path,q),head)

    def do_POST(self):
        lang,path,q=route(self.path)
        if path not in ('/request/','/events/'):
            return self.send_error(404)
        if self.headers.get('Origin') and urlsplit(self.headers['Origin']).netloc!=self.headers.get('Host'):
            return self.send_error(403)
        size=self.headers.get('Content-Length','')
        if not size.isdigit() or int(size)>24000:
            return self.send_error(413)
        data=dict(parse_qsl(self.rfile.read(int(size)).decode('utf8','replace'),keep_blank_values=True))
        if path=='/events/':
            if data.get('kind') in ('retailer','variant','search','request') and (not data.get('sku') or line_of(data['sku'])):
                with closing(sqlite3.connect(DB)) as conn, conn:
                    conn.execute('INSERT INTO events(kind,language,sku,city,seller) VALUES(?,?,?,?,?)',
                                 (data['kind'],lang,data.get('sku',''),data.get('city') if data.get('city') in OFFICES else '', 'saxiy' if data.get('seller')=='saxiy' else ''))
            self.send_response(204)
            self.end_headers()
            return
        allowed='company name country city goal email phone amount unit unknown sku note token'.split()
        fields={k:data[k].strip() for k in allowed if k in data}
        errors=validate(fields)
        if errors:
            return self.page(422,render(lang,path,q,fields,errors))
        try:
            number=save(fields,lang)
        except ValueError:
            return self.page(409,render(lang,path,q,fields,{'save':'Обновите страницу'}))
        except sqlite3.Error:
            return self.page(503,render(lang,path,q,fields,{'save':'Ошибка записи. Повторите попытку.'}))
        self.page(200,render(lang,path,q,receipt=number))

if __name__=='__main__':
    setup()
    port=int(sys.argv[1]) if len(sys.argv)>1 else 8784
    ThreadingHTTPServer(('127.0.0.1',port),Handler).serve_forever()
