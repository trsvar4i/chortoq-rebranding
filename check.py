from html.parser import HTMLParser
from urllib.parse import urlsplit
from tempfile import TemporaryDirectory
from pathlib import Path
import sqlite3
import server
from pages import *
from catalog import *

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.paths=[]
        self.ids=set()
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if 'srcset' in attrs:
            self.paths.append(attrs['srcset'])
        if 'id' in attrs:
            self.ids.add(attrs['id'])
        if tag in ('a','img','source','script','link') and ('src' in attrs or 'href' in attrs):
            self.paths.append(attrs.get('href',attrs.get('src','')))

def check_logistics(formats):
    # Only published levels. Coffee pallet and truck counts use cases.
    for line,packs in formats.items():
        for pack,row in packs.items():
            if not row:
                assert line=='juice', (line,pack)
                continue
            assert 1<=len(row)<=4 and all(type(n) is int and n>0 for n in row),(line,pack)
            case=row[0]
            units=[n*case if line=='coffee' and i in (1,2) else n for i,n in enumerate(row)]
            assert all(n%case==0 for n in units),(line,pack)
            if len(row)>=3:
                assert 15<=units[2]/units[1]<=40,(line,pack)
            if len(row)==4:
                assert units[3]>=units[2],(line,pack)

def check():
    check_logistics(FORMATS)
    assert len(LINES)==7
    assert all(len(v)==4 for v in WORDS.values())
    results={}
    for lang in LANGS:
        for path in PAGES:
            page=render(lang,path,{})
            parsed=Links()
            parsed.feed(page)
            results[lang,path]=parsed
            for url in parsed.paths:
                if url.startswith(('http','tel:','mailto:','#')):
                    continue
                target=urlsplit(url).path
                if (PUBLIC/target.lstrip('/')).is_file():
                    continue
                assert server.route(url)[1] in PAGES,(path,url)
            if path in PRODUCTS:
                for sku,(key,pack,taste) in VARIANTS.items():
                    if key==PRODUCTS[path]:
                        view=render(lang,path,{'sku':sku})
                        assert PREFIX[lang]+'/where-to-buy/?sku='+sku in view
                        assert PREFIX[lang]+'/quality/?sku='+sku in view
    for (lang,path),page in results.items():
        for url in page.paths:
            if url.startswith('/') and '#' in url:
                target=server.route(url)
                assert urlsplit(url).fragment in results[target[:2]].ids,(path,url)
    for lang in LANGS:
        sku='premium-glass-330'
        presentation_page=render(lang,'/partners/',{'sku':sku})
        assert 'data-size="12" selected' in presentation_page
        assert 'goal=sample&amp;sku='+sku in presentation_page
        _,path,q=server.route(PREFIX[lang]+'/request/?goal=wholesale&amount=25&unit=boxes&sku='+sku)
        inquiry_page=render(lang,path,q)
        assert 'name="amount" type="number" value="25"' in inquiry_page
        assert 'value="boxes" selected' in inquiry_page
    assert not documents('classic','US')
    assert documents('classic-glass-500-sparkling','LV','2028-05-09')[0][1]
    assert not sellers('Ташкент','classic','2030-01-01')
    assert sellers('Ташкент','suv-pet-1500-still','2026-12-11')[0][0] is False
    with TemporaryDirectory() as folder:
        server.DB=Path(folder)/'test.sqlite'
        server.setup()
        for goal in GOALS:
            fields=dict(consent='yes',goal=goal,country='UZ',city='Tashkent',email='test@example.com',name='QA',company='Test',sku='premium-glass-500',token=uuid4().hex,amount='12',unit='pieces')
            assert not server.validate(fields)
            assert server.save(fields,'en')==server.save(fields,'en')
            assert server.validate(dict(fields,sku='bad',email='invalid'))
        with sqlite3.connect(server.DB) as db:
            assert db.execute('select count(*) from requests').fetchone()[0]==6
    print(len(results),'pages,',len(VARIANTS),'variants, all links, markets and form checks passed')
if __name__=='__main__':
    check()
