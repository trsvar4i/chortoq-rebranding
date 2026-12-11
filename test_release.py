import io, json, re, sqlite3, tempfile, unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlencode
from xml.etree import ElementTree
import operations as ops
import server as app
import settings as cfg
from pages import PAGES,LANGS,PREFIX,render
from catalog import SELLERS,VARIANTS,FORMATS,sellers

class Release(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder=Path(tmp.name)
        db=patch.object(app,'DB',self.folder/'test.sqlite3')
        db.start()
        self.addCleanup(db.stop)
        app.setup()
    def hit(self,path,data=None,**extra):
        raw=urlencode(data or {}).encode()
        env=dict(PATH_INFO=path.split('?')[0],QUERY_STRING=path.partition('?')[2],
            REQUEST_METHOD='GET' if data is None else 'POST',HTTP_HOST='127.0.0.1:8787',
            HTTP_ORIGIN='http://127.0.0.1:8787',REMOTE_ADDR='127.0.0.1',
            CONTENT_TYPE='application/x-www-form-urlencoded',CONTENT_LENGTH=str(len(raw)))
        env['wsgi.input']=io.BytesIO(raw)
        env.update(extra)
        result=[]
        body=b''.join(app.application(env,lambda status,headers:result.extend([int(status[:3]),dict(headers)])))
        self.code,self.headers=result
        return body
    def fields(self):
        with patch('settings.time.time',return_value=1700000000):
            html=self.hit('/request/').decode()
        return dict(re.findall(r'name="(token|issued|signature)" value="([^"]+)"',html),
            name='Test',company='Test',email='qa@example.org',country='UZ',city='Ташкент',
            consent='yes',goal='sample',sku='premium-glass-500')
    def test_outbox(self):
        data=self.fields()
        with patch('settings.time.time',return_value=1700000005):
            for attempt in range(2):
                html=self.hit('/request/',data)
                self.assertEqual(self.code,200)
                self.assertIn(b'CH-',html)
            with closing(sqlite3.connect(app.DB)) as db,db:
                self.assertEqual(db.execute('select count(*),delivery,consent_version from requests').fetchone(),(1,0,cfg.POLICY))
                db.execute('update requests set delivery=1')
            def fail(*args):raise TimeoutError()
            ops.drain(fail)
            sent=[]
            ops.drain(lambda *args:sent.append(args))
            self.assertFalse(sent)
        ops.drain(lambda *args:sent.append(args))
        self.assertEqual(len(sent),1)
        self.assertTrue(sent[0][1].startswith('sample:'))
        ops.maintain(self.folder/'backups')
        with closing(sqlite3.connect(next((self.folder/'backups').glob('*.sqlite3')))) as db:
            self.assertEqual(db.execute('select status from requests').fetchone()[0],'sent')
    def test_protection(self):
        data=self.fields()
        for extra,code in [({'HTTP_ORIGIN':''},403),({'HTTP_ORIGIN':'https://other.invalid'},403),
                           ({'CONTENT_LENGTH':''},411),({'CONTENT_LENGTH':'abc'},400),({'CONTENT_LENGTH':'99999'},413)]:
            self.hit('/request/',data,**extra)
            self.assertEqual(self.code,code)
        for change,code in [({'website':'bot'},403),({'consent':''},422),({'signature':'x'},422),({'name':'x'*181},422)]:
            self.hit('/request/',dict(data,**change))
            self.assertEqual(self.code,code)
        for i in range(11):self.hit('/request/',data)
        self.assertEqual(self.code,429)
        self.hit('/events/',{'kind':'variant'},REMOTE_ADDR='127.0.0.2')
        self.assertEqual(self.code,400)
        for i in range(61):self.hit('/events/',{'kind':'search','consent':'yes'})
        self.assertEqual(self.code,429)
        with closing(sqlite3.connect(app.DB)) as db:
            self.assertEqual(db.execute('select count(*) from requests').fetchone()[0],0)
            self.assertEqual(db.execute('select count(*),sum(n) from totals').fetchone(),(1,60))
    def test_http(self):
        self.assertEqual(len(self.hit('/assets/chortoq-premium.mp4',HTTP_RANGE='bytes=-123')),123)
        self.assertEqual(self.code,206)
        self.hit('/assets/missing.mp4',HTTP_RANGE='bytes=0-1')
        self.assertEqual(self.code,404)
        self.hit('/product/chortoq-classic/?sku=classic-glass-500')
        self.assertEqual(self.code,301)
        self.assertIn('-sparkling',self.headers['Location'])
        self.assertNotIn(b'canonical',self.hit('/missing/'))
        self.assertIn('Content-Security-Policy',self.headers)
        self.assertEqual(len(ElementTree.fromstring(self.hit('/sitemap.xml'))),92)
        self.assertIn(b'data-save=',self.hit('/',HTTP_SAVE_DATA='on'))
        for lang in LANGS:
            desc=set()
            for p in PAGES:
                html=render(lang,p,{})
                desc.add(re.search(r'name="description" content="([^"]+)"',html)[1])
                self.assertIn('hreflang="x-default"',html)
                self.assertIn('og:image',html)
            self.assertEqual(len(desc),len(PAGES))
    def test_data(self):
        for row in SELLERS:
            self.assertIn(row['sku'],VARIANTS)
            self.assertTrue(row['url'].startswith('https://'))
            self.assertLessEqual(row['checked'],row['expires'])
        for line,items in FORMATS.items():
            for pack,counts in items.items():
                if counts:self.assertTrue(all(isinstance(n,int) and n>0 for n in counts))
                if counts and line!='coffee' and not 18<=counts[2]/counts[1]<=34:
                    self.assertEqual((line,pack),('premium','glass-750'))
        self.assertNotIn('16 416',render('ru','/product/chortoq-premium/',{'sku':'premium-glass-750'}))
        self.assertNotIn('74 880',render('ru','/product/chortoq-coffe/',{}))

if __name__=='__main__':unittest.main()
