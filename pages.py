from history import history
import settings as cfg
from metadata_site import metadata,versioned
from partners import presentation
from html import escape as esc
from urllib.parse import urlencode, quote
from uuid import uuid4
from catalog import (ROOT, PORTFOLIO, LINES, VARIANTS, FORMATS, MARKETS, IMPORTERS,
                     GOALS, OFFICES, PACKS, label, format_name, line_of, documents, sellers)
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markupsafe import Markup

TEMPLATES = Environment(loader=FileSystemLoader(ROOT / "templates"),autoescape=True,undefined=StrictUndefined)
import re

LANGS = ('ru','en','uz','kz')
WORDS = {row[0]:row for row in (s.split('|') for s in (ROOT/'translations.txt').read_text().splitlines() if s)}
PAGES = {'/':'Главная','/products/':'Продукция','/where-to-buy/':'Где купить','/partners/':'Партнёрам',
         '/quality/':'Качество','/about/':'О компании','/feedback/':'Контакты','/export-import/':'Экспорт',
         '/vendors/':'Отдел продаж','/research/':'Исследования','/heritage-history/':'История Чартака',
         '/production/':'Производство','/privacy/':'Обработка данных','/request/':'Запрос партнёра',
         '/sources/':'Источники','/quality/archive/':'Архив документов'}
PRODUCTS = {v[0]:k for k,v in LINES.items()}
PAGES.update({v[0]:v[2] for v in LINES.values()})
PREFIX = {lang:('' if lang=='ru' else '/'+lang) for lang in LANGS}

def link(path,text,cls='text-link',**params):
    query = '?'+urlencode({k:v for k,v in params.items() if v}) if any(params.values()) else ''
    return f'<a class="{cls}" href="{esc(path+query)}">{esc(text)}</a>'

def phone(number):
    return link('tel:'+number.replace(' ',''),number)

def email(address):
    return link('mailto:'+address,address)

def select(name,title,items,current='',auto=False):
    options=''
    group=False
    for k,v in items.items():
        if name=='sku' and k in LINES:
            if group:options+='</optgroup>'
            group=True
            options+=f'<optgroup label="{esc(v)}">'
        options+=f'<option value="{esc(k)}" {"selected" if k==current else ""}>{esc(v)}</option>'
    if group:options+='</optgroup>'
    return f'<label>{title}<select name="{name}" {"data-submit" if auto else ""}>{options}</select></label>'

def product_options(t,help_label):
    items={'':help_label}
    for key in LINES:
        items[key]=label(key,t)
        for sku,(line,pack,taste) in VARIANTS.items():
            if line==key:
                items[sku]=label(sku,t)
    return items

def navlinks(paths,t):
    return ''.join(link(p,t(PAGES[p]),'nav-link') for p in paths)

def compare_water(pack,t):
    water=[line for line in PORTFOLIO if line['key'] in ('classic','suv','premium')]
    formats={fmt:format_name(fmt,t) for line in water for fmt in FORMATS[line['key']]}
    selected=pack if pack in formats else 'glass-500'
    variants={line['key']:[] for line in water}
    for code,(key,fmt,taste) in VARIANTS.items():
        if key in variants and fmt==selected:
            name=formats[fmt]+(' · '+t(taste) if taste else '')
            variants[key].append((code,name))
    return TEMPLATES.get_template('compare.html').render(
        t=t,water=water,formats=formats,selected=selected,variants=variants)

def render(lang,path,q,fields=None,errors=None,receipt=None):
    def t(value):
        return WORDS[value][LANGS.index(lang)] if value in WORDS else value
    t.lang=lang
    pref=PREFIX[lang]
    title=t(PAGES.get(path,'Страница не найдена'))
    sku=q.get('sku','')
    menu=['/products/','/partners/','/quality/','/about/','/feedback/']
    more=['/export-import/','/vendors/','/sources/','/production/','/heritage-history/','/research/','/privacy/']
    query='?'+urlencode(q) if q else ''
    langs=''.join(f'<a href="{PREFIX[l]}{esc(path+query)}" lang="{l if l!="kz" else "kk"}" {"aria-current=true" if l==lang else ""}>{l.upper()}</a>' for l in LANGS)
    logo='<a class="brand" href="/"><img src="/assets/logo-symbol.svg" alt=""><span>CHORTOQ</span></a>'
    header=f'''<a class="skip" href="#content">{t('К содержанию')}</a>
    <header class="topbar" id="top" tabindex="-1"><div class="shell header-inner">{logo}
    <nav class="desktop-nav">{navlinks(menu,t)}</nav><div class="header-actions">
    <details class="languages"><summary aria-label="{t('Язык')}">{lang.upper()} ⌄</summary><div>{langs}</div></details>
    {link('/where-to-buy/',t('Где купить'),'button head-buy',sku=sku or ('premium' if path=='/' else PRODUCTS.get(path,'')))}
    <details class="mobile-menu"><summary aria-label="{t('Меню')}"><span></span><span></span></summary>
    <nav><div class="switch-lang">{langs}</div>{navlinks(menu+more,t)}</nav></details></div></div></header>'''
    footer=f'''<footer class="footer"><div class="shell foot"><div class="foot-signature">{logo}
    <a class="back-top" href="#top">{t('Наверх')} <span aria-hidden="true">↑</span></a></div><nav>{navlinks(menu,t)}</nav>
    <nav>{navlinks(more,t)}</nav><div>{link('/where-to-buy/',t('Где купить'))}
    {phone('+998 99 887 05 55')}{email('info@chortoq.com')}{link('/feedback/#supply',t('Стать поставщиком CHORTOQ'))}
    <div class="switch-lang">{langs}</div><label class="stats" hidden><input type="checkbox" id="statistics">{t('Анонимная статистика действий')}</label></div></div>
    <div class="tide" aria-hidden="true"><div class="tide-mark">CHORTOQ</div></div></footer>'''
    # Localize navigation targets once, keeping alternate-language links absolute.
    def scoped(markup):
        return re.sub(r'href="(/(?!assets/)[^"]*)"(?!(?: lang=))',lambda m:'href="'+pref+m[1]+'"',markup)
    section=path.strip('/').split('/')[0]
    if path!='/':
        active='products' if path in PRODUCTS else 'quality' if section=='research' else 'partners' if section in ('export-import','request','vendors') else 'about' if section in ('production','sources','heritage-history') else section
        header=header.replace(f'class="nav-link" href="/{active}/"', f'class="nav-link" aria-current="{"page" if active==section else "location"}" href="/{active}/"')
    if path=='/':
        details={}
        for key,fmt in [('classic','В зелёном стекле'),('suv','Стекло и ПЭТ'),('premium','Стеклянная бутылка')]:
            _,_,name,caption=LINES[key]
            desc={'classic':caption,'suv':'Артезианская вода с газом и без газа.','premium':'Вода в фигурном стекле для сервировки и особых случаев.'}[key]
            details[key]=dict(title=name,description=t(desc),label=t(caption),format=t(fmt))
        body=TEMPLATES.get_template('home.html').render(t=t,lines=PORTFOLIO,listing=False,details=details)
    elif path=='/partners/':
        body=presentation(t,link,sku)
    elif path=='/products/':
        cards=TEMPLATES.get_template('catalog.html').render(t=t,lines=PORTFOLIO,listing=True)
        body='<div class="catalog-surface listing">'+cards+'</div>'
        body+=compare_water(q.get('pack'),t)
        body+='<div class="shell actions">' +link('/where-to-buy/',t('Где купить'),'cta')+link('/partners/',t('Партнёрам'),'cta alt')+'</div>'
    else:
        trail=link('/',t('Главная'),'crumb')
        if path in PRODUCTS:
            trail+=' / '+link('/products/',t('Продукция'),'crumb')
        inner=content(path,q,t,title,fields or {},errors or {},receipt)
        body=f'<div class="shell inner" data-page="{esc(section)}"><nav class="trail">{trail} / {esc(title)}</nav>{inner}</div>'
    locale='kk' if lang=='kz' else lang
    alternatives=metadata(path,lang,title,t,body,PRODUCTS,PREFIX,PAGES)
    # Only existing HTML renderers return trusted markup. Template values autoescape.
    markup=TEMPLATES.get_template('layout.html').render(locale=locale,title=title,path=path,
        metadata=Markup(alternatives),header=Markup(scoped(header)),
        body=Markup(scoped(body)),footer=Markup(scoped(footer)))
    return versioned(markup)

def product(key,q,t):
    path,img,name,desc=LINES[key]
    img=img.replace('.png','.webp')
    choices={s:' · '.join(filter(None,[format_name(p,t),t(f)])) for s,(k,p,f) in VARIANTS.items() if k==key}
    sku=q.get('sku',next(iter(choices)))
    valid=sku in choices
    message='' if valid else '<p role="alert">'+t('Этот вариант недоступен. Выберите другой формат.')+'</p>'
    options=''.join(link(path,text,'variant'+(' chosen' if s==sku else ''),sku=s) for s,text in choices.items())
    if len(choices)>5:
        options=''
        for pack in FORMATS[key]:
            siblings=[s for s in choices if VARIANTS[s][1]==pack]
            if len(siblings)==1:
                options+=link(path,format_name(pack,t),'variant'+(' chosen' if sku==siblings[0] else ''),sku=siblings[0])
            else:
                options+='<div class="pack-options"><span>'+format_name(pack,t)+'</span><div>'+''.join(link(path,t(VARIANTS[s][2]),'variant'+(' chosen' if s==sku else ''),sku=s) for s in siblings)+'</div></div>'
    options=options.replace('class="variant chosen"', 'class="variant chosen" aria-current="true"')
    details={'classic':'Минеральная вода из скважины № 32. Глубина источника — 507 м.',
             'suv':'Артезианская вода из скважины глубиной 160 м.',
             'premium':'Фигурное стекло для ресторанной и домашней сервировки.',
             'coffee':'Содержит молоко. Перед покупкой проверьте состав на упаковке.'}
    body=f'''<div class="split product-page"><div class="pack tint-{key}"><img src="{img}" alt="{t(name)}"></div>
    <div><h1>{t(name)}</h1><p class="lead">{t(desc)}</p>{message}
    <h2 class="small">{t('Выберите вариант')}</h2><div class="variants">{options}</div>'''
    if valid:
        pack=VARIANTS[sku][1]
        body+='<div class="actions">'+link('/where-to-buy/',t('Где купить'),'cta',sku=sku)+link('/request/',t('Запросить поставку'),'cta alt',goal='wholesale',sku=sku)+'</div>'
        body+=link('/request/',t('Запросить образцы'),'text-link',goal='sample',sku=sku)
        body+='<section class="info"><h2>'+t('Состав и хранение')+'</h2><p>'+t(details.get(key,desc))+'</p>'
        if key=='classic':
            body+='<p>'+t('Минерализация')+' 2,6–3,0 '+t('г/л')+' · pH 7,8</p>'
        body+='<p>'+t('Полный состав, срок годности и условия хранения указаны на этикетке.')+'</p>'
        body+=link('/quality/',t('Документы'),'text-link',sku=sku)+link('https://chortoq.com'+path,t('Данные производителя')+' ↗')+'</section>'
        counts=FORMATS[key][pack][:2]
        if key=='premium' and pack=='glass-750':
            counts=counts[:1]
        body+='<section class="info"><h2>'+t('Логистика')+'</h2>'
        if counts:
            body+='<dl class="spec">'
            for i,(caption,count) in enumerate(zip(['Упаковка','Палета','Фура','Контейнер'],counts)):
                unit='упак.' if key=='coffee' and i in (1,2) else 'шт.'
                body+=f'<div><dt>{t(caption)}</dt><dd>{count:,} {t(unit)}</dd></div>'.replace(',',' ')
            body+='</dl>'
        body+='<p>'+t('Фасовку и загрузку уточняйте в отделе продаж.')+'</p>'+link('/request/',t('Уточнить спецификацию'),'text-link',goal='wholesale',sku=sku)+'</section>'
    return body+'</div></div><div class="related">'+link('/products/',t('Вся продукция'))+''.join(link(v[0],t(v[2])) for k,v in LINES.items() if k!=key)+'</div>'

def filters(path,q,t):
    sku=q.get('sku','')
    market=q.get('market','')
    city=q.get('city','')
    retail=path=='/where-to-buy/'
    archive=path=='/quality/archive/'
    geography=select('city',t('Город'),{'':t('Выберите город'),**{k:t(k) for k in OFFICES}},city) if retail else select('market',t('Рынок'),{'':t('Все рынки'),**{k:t(v) for k,v in MARKETS.items()}},market)
    body='<form class="filters">'+geography+select('sku',t('Продукт'),product_options(t,t('Выберите продукт') if retail else t('Все продукты')),sku)+f'<button class="cta">{t("Найти продавца" if retail else "Показать")}</button></form>'
    if sku and not line_of(sku):
        return body+'<p role="alert">'+t('Этот вариант недоступен. Выберите другой формат.')+'</p>'
    if retail:
        if not sku or not city:
            return body+'<p class="notice">'+t('В Ташкенте можно проверить Classic и SUV. В других городах обратитесь в отдел продаж.')+'</p>'+link('/vendors/',t('Отдел продаж'))
        rows=sellers(city,sku)
        if not rows:
            body+='<p class="notice">'+esc(t(city))+' · '+label(sku,t)+' — '+t('для этого выбора пока нет проверенных продавцов.')+'</p>'
        for other,item,row in rows:
            checked='.'.join(row['checked'].split('-')[::-1])
            caption=t('Другой вариант линейки') if other and sku in VARIANTS else t('Онлайн')
            body+=f'''<section class="info"><h2>{esc(row['seller'])} · {caption}</h2><p>{label(item,t)} · {t(city)}</p>
            <p>{t("Ссылка проверена")} {checked}</p>
            <a class="text-link" href="{esc(row['url'])}" data-store="{esc(row['id'])}" data-sku="{item}">{t("Уточнить наличие у продавца")} ↗</a></section>'''
        return body+phone(OFFICES.get(city,'+998 99 887 05 55'))+link('/vendors/',t('Отдел продаж'))
    results=[doc for doc,expired in documents(sku,market or 'LV') if expired==archive]
    for line,pack,num,issued,end,file in results:
        packaging=t(PACKS[pack]) if pack!='all' else t('Стекло и ПЭТ')
        body+=f'''<section class="info"><h2>{label(line,t)} · {packaging}</h2>
        <p>Latvian Certification Centre · {t("Латвия")} · EN</p><p>№ {num} · {issued} — {end}</p>
        <p>{t("Архив" if archive else "Срок по документу не истёк")}</p>
        <a class="text-link" href="https://chortoq.com/wp-content/uploads/2026/01/{file}">{t("Открыть")} PDF ↗</a></section>'''
    if not results:
        body+='<p class="notice">'+t('По выбранным параметрам документов нет.')+'</p>'
    return body+link('/quality/' if archive else '/quality/archive/',t('Качество' if archive else 'Архив документов'),'text-link',market=market,sku=sku)+link('/research/',t('Исследования'))+link('/production/',t('Производство'))+link('/request/',t('Запросить документы'),'text-link',sku=sku,goal='export',market=market)

def inquiry(q,t,fields,errors,receipt):
    if receipt:
        return f'<div class="notice" role="status"><h2>{t("Заявка сохранена")} № {receipt}</h2><p>{t("Заявка в очереди на передачу в отдел продаж. Сохраните номер для уточнения статуса." if cfg.LIVE else "Локальный стенд. Заявка записана в реестр без отправки в компанию.")}</p></div>'+link('/vendors/',t('Отдел продаж'))
    values={'goal':q.get('goal','sample'),'sku':q.get('sku',''),'country':t(MARKETS.get(q.get('market',''),'Узбекистан' if q.get('goal')!='export' else '')),'token':uuid4().hex}
    if q.get('unit')=='boxes' and re.fullmatch('[1-9][0-9]{0,5}',q.get('amount','')):
        values.update(amount=q['amount'],unit='boxes')
    values.update(fields)
    if values['country']==t('Другой рынок'):
        values['country']=''
    labels=dict(unit='Единица',city='Город или регион',email='Электронная почта',phone='Телефон',country='Страна',company='Организация',name='Имя',amount='Объём заказа',sku='Продукт',goal='Цель',note='Комментарий',consent='Обработка данных')
    issued,signature=cfg.stamp(values['token'])
    if 'signature' in fields:
        issued,signature=fields['issued'],fields['signature']
    packs={key:{} for key in LINES}
    for code,(line,pack,_) in VARIANTS.items():
        counts=FORMATS[line][pack]
        sizes={'boxes':counts[0]} if counts else {}
        if len(counts)>1:
            sizes['pallets']=counts[1]*(counts[0] if line=='coffee' else 1)
        packs[code]=sizes
    return TEMPLATES.get_template('inquiry.html').render(
        t=t,labels=labels,errors=errors,values=values,live=cfg.LIVE,issued=issued,signature=signature,
        goals={key:t(text) for key,text in GOALS.items()},lines=LINES,packs=packs,
        products=product_options(t,t('Нужна помощь с выбором')),
        units={'':t('Выбрать'),'pieces':t('шт.'),'boxes':t('упак.'),'pallets':t('Палета')})

def content(path,q,t,title,fields,errors,receipt):
    sku=q.get('sku','')
    market=q.get('market','')
    if path in PRODUCTS:
        return product(PRODUCTS[path],q,t)
    heading='<h1>'+title+'</h1>'
    captions={
        '/where-to-buy/':'Выберите город и формат упаковки.',
        '/quality/':'Сертификаты по рынкам и видам упаковки.',
        '/quality/archive/':'Документы с истёкшим сроком действия.',
        '/export-import/':'Выберите страну, чтобы связаться с импортёром.',
        '/vendors/':'Выберите регион, чтобы связаться с отделом продаж.'
    }
    if path in captions or path in ('/feedback/','/request/','/privacy/'):
        caption='<p>'+t(captions[path])+'</p>' if path in captions else ''
        heading='<div class="vista">'+heading+caption+'</div>'
    if path in ('/quality/','/quality/archive/','/where-to-buy/'):
        return heading+filters(path,q,t)
    if path=='/request/':
        return heading+inquiry(q,t,fields,errors,receipt)
    if path=='/export-import/':
        body=heading+'<form class="filters">'+select('market',t('Рынок'),{'':t('Выбрать'),**{k:t(v) for k,v in MARKETS.items() if k!='UZ'}},market)+select('sku',t('Продукт'),product_options(t,t('Все продукты')),sku)+f'<button class="cta">{t("Показать")}</button></form>'
        if market in IMPORTERS:
            name,tel,mail=IMPORTERS[market]
            body+=f'<section class="info"><h2>{name}</h2>'+ (phone(tel) if tel else '')+(email(mail) if mail else '')+link('https://chortoq.com/export-import/',t('Все контакты')+' ↗')+'</section>'
        elif market:
            body+='<p class="notice">'+t('Направьте запрос в отдел экспорта.')+'</p>'
        if market:
            body+=link('/quality/',t('Документы'),'text-link',market=market,sku=sku)+link('/request/',t('Уточнить ассортимент'),'text-link',market=market,goal='export',sku=sku)
        return body+'<div class="actions">'+link('/request/',t('Обсудить новый рынок'),'cta',goal='export',market=market,sku=sku)+'</div>'
    if path=='/vendors/':
        return heading+'<div class="offices">'+''.join(f'<div class="office"><span>{t(region)}</span>{phone(tel)}</div>' for region,tel in OFFICES.items())+'</div>'+link('/request/',t('Запросить поставку'),'cta',goal='wholesale')
    if path=='/feedback/':
        body=heading+'<div class="contact-direct">'+phone('+998 99 887 05 55')+email('info@chortoq.com')+link('/vendors/',t('Отдел продаж'))+link('/export-import/',t('Экспорт'))+link('/where-to-buy/',t('Где купить'))+'</div>'
        for anchor,name,address,note in [('supply','Стать поставщиком CHORTOQ','maksudov.jaxongir','Укажите в теме компанию и товар.'),('marketing','Маркетинг','shukurova.shirin','Укажите в теме компанию и услугу.'),('jobs','Вакансии','work','Укажите в теме фамилию и должность.')]:
            body+=f'<section class="info" id="{anchor}"><h2>{t(name)}</h2><p>{t(note)}</p>'+email(address+'@chortoq.com')+'</section>'
        return body
    if path=='/privacy/':
        heading+=f'<p>{t("Срок хранения в днях")} · {cfg.RETENTION}</p>'
        if cfg.LIVE:
            return heading+'<section class="info">'+''.join('<p>'+esc(part)+'</p>' for part in cfg.POLICIES[t.lang].splitlines())+'</section>'
        return heading+'<section class="info"><p>'+t('Организация, имя, контакты и сведения о заказе хранятся в локальной базе для обработки запроса. Доступ есть у оператора стенда. Для удаления записи сообщите ему номер заявки.')+'</p><p>'+t('События выбора товара и переходов к продавцам учитываются отдельно, без контактных данных. При переходе на сайт продавца действуют его правила.')+'</p></section>'+link('/feedback/',t('Контакты'))
    if path=='/heritage-history/':
        return history(title,t,link)
    editorial={
      '/about/':('chortoq-premium-opening.jpg','Из Чартака','История CHORTOQ начинается с источника в Наманганской области.','В Чартаке разливают минеральную и артезианскую воду в стекло и ПЭТ.',['/sources/','/production/','/heritage-history/','/quality/','/feedback/']),
      '/sources/':('well.jpg','Chortoq Classic','Минеральная вода из скважины № 32. Глубина источника — 507 м.','Артезианская вода из скважины глубиной 160 м.',['/product/chortoq-classic/','/product/chortoq-suv/','/production/']),
      '/production/':('factory.jpg','Розлив и контроль','После добычи минеральная вода отстаивается в накопительных ёмкостях.','На линии розлива автоматический контроль дополняют ручной проверкой.',['/sources/','/quality/','/products/']),
      '/research/':('well.jpg','Chortoq Classic','В архиве производителя собраны исследования минеральной воды и заключения профильных институтов.','Минеральная вода из скважины № 32. Глубина источника — 507 м.',['/quality/','/sources/'])
    }
    if path in editorial:
        image,sub,first,second,links=editorial[path]
        body=f'<article class="story"><header class="cover"><img src="/assets/{image}" alt=""><div>{heading}</div></header>'
        if path=='/sources/':
            for key,copy in [('classic',first),('suv',second)]:
                dest,pic,name,_=LINES[key]
                pic=pic.replace('.png','.webp')
                body+=f'<section class="spring"><img src="{pic}" alt=""><div><h2>{name}</h2><p>{t(copy)}</p>'+link(dest,t('Выберите вариант')+' →')+'</div></section>'
            links=links[2:]
        else:
            body+='<div class="chapter"><h2>'+t(sub)+'</h2><div><p>'+t(first)+'</p><p>'+t(second)+'</p>'
            if path=='/research/':
                body+=link('https://chortoq.com/research/',t('Открыть исследования')+' ↗','cta')
            body+='</div></div>'
        return body+'</article><nav class="related">'+navlinks(links,t)+'</nav>'
    return ('<section class="lost"><span aria-hidden="true">404</span>'+heading+
            '<div class="actions">'+link('/',t('Главная'),'cta')+
            link('/products/',t('Вся продукция'),'cta alt')+'</div></section>')
