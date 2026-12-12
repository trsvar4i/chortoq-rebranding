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
    def test_retention(self):
        with closing(sqlite3.connect(app.DB)) as db,db:
            for status in ('pending','sending','retry','failed','sent'):
                db.execute("INSERT INTO requests(token,status,delivery,created) VALUES(?,?,1,'2000-01-01')",(status,status))
            db.execute("INSERT INTO requests(token,created) VALUES('demo','2000-01-01')")
        with self.assertLogs('maintenance',level='ERROR'):
            ops.maintain(self.folder/'copies')
        for file in (app.DB,next((self.folder/'copies').glob('*.sqlite3'))):
            with closing(sqlite3.connect(file)) as db:
                self.assertEqual({r[0] for r in db.execute('SELECT token FROM requests')},{'pending','sending','retry','failed'})
        with patch.object(cfg,'LIVE',True):
            self.hit('/healthz')
            self.assertEqual(self.code,503)

    def test_proxy(self):
        with patch.object(cfg,'LIVE',True),self.assertLogs('chortoq',level='ERROR'):
            for headers in ({},{'HTTP_X_REAL_IP':'invalid'}):
                self.hit('/events/',{},HTTP_ORIGIN=cfg.BASE,**headers)
                self.assertEqual(self.code,500)
            self.hit('/events/',dict(kind='search',consent='yes'),HTTP_ORIGIN=cfg.BASE,HTTP_X_REAL_IP='::1')
            self.assertEqual(self.code,204)
        with closing(sqlite3.connect(app.DB)) as db:
            self.assertEqual(db.execute('SELECT sum(hits) FROM limits').fetchone()[0],1)

    def test_city(self):
        data=self.fields()
        with patch('settings.time.time',return_value=1700000005):
            html=self.hit('/request/',dict(data,city='   '))
            self.assertEqual(self.code,422)
            self.assertIn(b'aria-describedby="err-city"',html)
            self.hit('/request/',data)
            self.assertEqual(self.code,200)
        with closing(sqlite3.connect(app.DB)) as db:
            owner,payload=db.execute('SELECT owner,payload FROM requests').fetchone()
            self.assertEqual(json.loads(payload)['city'],'Ташкент')
            self.assertEqual(owner,'sample:'+app.OFFICES['Ташкент'])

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
        for i in range(20):
            self.hit('/request/',data,REMOTE_ADDR='127.0.0.3')
            self.assertEqual(self.code,422)
        self.hit('/request/',data,REMOTE_ADDR='127.0.0.3')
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
                if p=='/heritage-history/':
                    self.assertGreaterEqual(len(re.search(r'name="description" content="([^"]+)"',html)[1]),60)
                if p=='/request/':
                    self.assertIn('id="consent-policy" href="'+PREFIX[lang]+'/privacy/"',html)
                desc.add(re.search(r'name="description" content="([^"]+)"',html)[1])
                self.assertIn('hreflang="x-default"',html)
                self.assertIn('og:image',html)
            self.assertEqual(len(desc),len(PAGES))
    def test_localized_breadcrumbs(self):
        for lang in LANGS:
            path='/product/chortoq-premium/'
            html=render(lang,path,{'sku':'premium-glass-500'})
            data=[json.loads(block) for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>',html)]
            trail=next(block for block in data if block['@type']=='BreadcrumbList')
            self.assertEqual([item['item'] for item in trail['itemListElement']],
                [cfg.BASE+PREFIX[lang]+p for p in ('/','/products/',path)])

    def test_compare_and_estimate(self):
        for lang in LANGS:
            html=render(lang,'/products/',{'pack':'pet-1500'})
            comparison=html.split('id="compare"',1)[1].split('</section>',1)[0]
            self.assertEqual(comparison.count('?sku='),3)
            self.assertIn(PREFIX[lang]+'/product/chortoq-suv/?sku=suv-pet-1500-still',comparison)
            self.assertNotIn('premium-glass',comparison)
            form=render(lang,'/request/',{})
            from html import unescape
            sizes=json.loads(unescape(re.search(r'data-packs="([^"]+)"',form)[1]))
            self.assertEqual(sizes['premium-glass-750'],{'boxes':9})
            self.assertEqual(sizes['premium-glass-500'],{'boxes':12,'pallets':840})
            self.assertEqual(sizes['coffee-can-250-latte']['pallets'],2880)
            self.assertTrue(all(key in sizes for key in VARIANTS))
            self.assertEqual(form.count('<optgroup '),7)
            self.assertEqual(form.count('</optgroup>'),7)

    def test_form_escaping(self):
        entered='AT&T "Sales" <demo>'
        html=render('ru','/request/',{},fields={'company':entered,'note':entered})
        self.assertNotIn(entered,html)
        self.assertIn('AT&amp;T &#34;Sales&#34; &lt;demo&gt;',html)
        self.assertNotIn('AT&amp;amp;T',html)

    def test_data(self):
        for row in SELLERS:
            self.assertIn(row['sku'],VARIANTS)
            self.assertTrue(row['url'].startswith('https://'))
            self.assertLessEqual(row['checked'],row['expires'])
        from check import check_logistics
        check_logistics(FORMATS)
        for bad in ([9,216,16416,15984],[12,1200,120],[12,1200,24000,12000]):
            with self.assertRaises(AssertionError):
                check_logistics({'premium':{'glass-750':bad}})
        self.assertNotIn('16 416',render('ru','/product/chortoq-premium/',{'sku':'premium-glass-750'}))
        self.assertNotIn('74 880',render('ru','/product/chortoq-coffe/',{}))

if __name__=='__main__':unittest.main()
