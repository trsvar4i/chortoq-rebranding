from html import escape
from hashlib import sha256
from functools import lru_cache
import json, re
import settings as cfg
from history import INTRO
from catalog import PUBLIC,LINES

@lru_cache(None)
def hash_asset(url):
    file=PUBLIC/url.lstrip('/')
    return url+'?v='+sha256(file.read_bytes()).hexdigest()[:12]

def versioned(html):
    return re.sub(r'((?:src|srcset|poster|href)=")(/(?:assets/[a-zA-Z0-9_.-]+|[a-z]+\.(?:css|js)))"',lambda m:m[1]+hash_asset(m[2])+'"',html)

def metadata(path,lang,title,t,body,products,prefix,pages):
    if path not in pages:
        return '<meta name="robots" content="noindex">'
    url=cfg.BASE+prefix[lang]+path
    image='/assets/chortoq-premium-opening.jpg'
    schema={'@context':'https://schema.org','@type':'WebPage','name':title,'url':url}
    if path in products:
        _,image,_,desc=LINES[products[path]]
        description=title+' — '+t(desc)+'. '+t('Выберите вариант')+'.'
        schema.update({'@type':'Product','brand':{'@type':'Brand','name':'CHORTOQ'},'image':cfg.BASE+image})
    elif path=='/':
        description=t('Вода и напитки из Чартака. Выберите линейку, найдите продавца или обсудите поставку.')
        schema.update({'@type':'Organization','name':'CHORTOQ','logo':cfg.BASE+'/assets/logo-symbol.svg'})
    else:
        # Only editorial paragraphs, never form values or query parameters.
        snippets={'/heritage-history/':INTRO,'/products/':'Минеральная и артезианская вода, знакомые вкусы и стекло для сервировки.',
          '/where-to-buy/':'Выберите город и формат упаковки.','/partners/':'Поставки воды для ресторанов, магазинов и дистрибьюторов.',
          '/feedback/':'Отдел продаж','/vendors/':'Выберите регион, чтобы связаться с отделом продаж.',
          '/request/':'Поставки для ресторанов, торговых сетей, опта и дистрибьюторов.',
          '/export-import/':'Выберите страну, чтобы связаться с импортёром.','/quality/':'Сертификаты по рынкам и видам упаковки.',
          '/quality/archive/':'Документы с истёкшим сроком действия.','/privacy/':'Контактные данные'}
        match=re.search(r'<p>([^<>]+)</p>',body)
        description=title+' · '+(t(snippets[path]) if path in snippets else match[1] if match else 'CHORTOQ')
    schema['description']=description
    tags=[f'<link rel="canonical" href="{url}">',f'<link rel="alternate" hreflang="x-default" href="{cfg.BASE}{path}">']
    for key,pref in prefix.items():
        tags.append(f'<link rel="alternate" hreflang="{"kk" if key=="kz" else key}" href="{cfg.BASE}{pref}{path}">')
    for key,value in [('description',description),('og:title',title+' · CHORTOQ'),('og:type','website'),('og:description',description),('og:image',cfg.BASE+image),('og:url',url),('twitter:card','summary_large_image'),('twitter:title',title+' · CHORTOQ'),('twitter:description',description),('twitter:image',cfg.BASE+image)]:
        tags.append(f'<meta {"property" if key.startswith("og:") else "name"}="{key}" content="{escape(value)}">')
    tags.append('<script type="application/ld+json">'+json.dumps(schema,ensure_ascii=False).replace('<',r'\u003c')+'</script>')
    if path not in ('/','/partners/','/products/'):
        trail=['/']+(['/products/'] if path in products else [])+[path]
        crumbs={'@context':'https://schema.org','@type':'BreadcrumbList',
                'itemListElement':[{'@type':'ListItem','position':i,'name':t(pages[p]),
                                    'item':cfg.BASE+prefix[lang]+p} for i,p in enumerate(trail,1)]}
        tags.append('<script type="application/ld+json">'+json.dumps(crumbs,ensure_ascii=False).replace('<',r'\u003c')+'</script>')
    return ''.join(tags)
