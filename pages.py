from history import history
import settings as cfg
from metadata_site import metadata,versioned
from partners import presentation
from html import escape as esc
from urllib.parse import urlencode, quote
from uuid import uuid4
from catalog import (ROOT, CATALOG, HOME, LINES, VARIANTS, FORMATS, MARKETS, IMPORTERS,
                     GOALS, OFFICES, PACKS, label, format_name, line_of, documents, sellers)
import json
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

def render(lang,path,q,fields=None,errors=None,receipt=None):
    def t(value):
        return WORDS[value][LANGS.index(lang)] if value in WORDS else value
    def localize(markup):
        return re.sub(r'>([^<>]+)<',lambda m:'>'+m[1].replace(m[1].strip(),t(m[1].strip()))+'<' if m[1].strip() else m[0],markup)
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
    <header class="topbar" id="top"><div class="shell header-inner">{logo}
    <nav class="desktop-nav">{navlinks(menu,t)}</nav><div class="header-actions">
    <details class="languages"><summary aria-label="{t('Язык')}">{lang.upper()} ⌄</summary><div>{langs}</div></details>
    {link('/where-to-buy/',t('Где купить'),'button head-buy',sku=sku or ('premium' if path=='/' else PRODUCTS.get(path,'')))}
    <details class="mobile-menu"><summary aria-label="{t('Меню')}"><span></span><span></span></summary>
    <nav><div class="switch-lang">{langs}</div>{navlinks(menu+more,t)}</nav></details></div></div></header>'''
    footer=f'''<footer class="footer"><div class="shell foot">{logo}<nav>{navlinks(menu,t)}</nav>
    <nav>{navlinks(more,t)}</nav><div>{link('/where-to-buy/',t('Где купить'))}
    {phone('+998 99 887 05 55')}{email('info@chortoq.com')}{link('/feedback/#supply',t('Стать поставщиком CHORTOQ'))}
    <div class="switch-lang">{langs}</div><label class="stats" hidden><input type="checkbox" id="statistics">{t('Анонимная статистика действий')}</label></div></div></footer>'''
    # Localize navigation targets once, keeping alternate-language links absolute.
    def scoped(markup):
        return re.sub(r'href="(/(?!assets/)[^"]*)"(?!(?: lang=))',lambda m:'href="'+pref+m[1]+'"',markup)
    section=path.strip('/').split('/')[0]
    if path!='/':
        active='products' if path in PRODUCTS else 'quality' if section=='research' else 'partners' if section in ('export-import','request','vendors') else 'about' if section in ('production','sources','heritage-history') else section
        header=header.replace(f'class="nav-link" href="/{active}/"', f'class="nav-link" aria-current="{"page" if active==section else "location"}" href="/{active}/"')
    cards=localize(CATALOG)
    if path=='/':
        details={}
        for key,fmt in [('classic','В зелёном стекле'),('suv','Стекло и ПЭТ'),('premium','Стеклянная бутылка')]:
            _,_,name,caption=LINES[key]
            desc={'classic':caption,'suv':'Артезианская вода с газом и без газа.','premium':'Вода в фигурном стекле для сервировки и особых случаев.'}[key]
            details[key]=dict(title=name,description=t(desc),label=t(caption),format=t(fmt))
        body=localize(HOME).replace('{catalog}', '<div class="catalog-surface">'+cards+'<div class="shell all">'+link('/products/',t('Вся продукция')+' →')+'</div></div>')
        body=body.replace('id="film"', 'id="film" data-details="'+esc(json.dumps(details,ensure_ascii=False))+'"')
        body=body.replace('<div class="film-shade"',f'<button class="playback" hidden aria-label="{t("Пауза")}" data-play="{t("Воспроизвести")}" data-pause="{t("Пауза")}">Ⅱ</button><div class="film-shade"')
        body=body.replace('href="/research/"','href="/quality/"')
        body=body.replace('Линейка на первом экране',t('Продукция')).replace('Покупателям и партнёрам',t('Где купить')).replace('Упаковка Chortoq','Chortoq').replace('Ролик Chortoq','Chortoq').replace('Скульптура оленя на постаменте',t('История Чартака')).replace('Открыть ролик Chortoq','Chortoq')
    elif path=='/partners/':
        body=presentation(t,link,sku)
    elif path=='/products/':
        body='<div class="catalog-surface listing">'+cards.replace('<h2 id="products-title">','<h1 id="products-title">').replace('</h2>','</h1>',1)+'</div>'
        jump='<nav class="jump">'+link('#water',t('Вода')+' ↓','jump-link')+link('#drinks',t('Кофе и соки')+' ↓','jump-link')+'</nav>'
        body=body.replace('<div class="product-grid">',jump+'<h2 class="visually-hidden">'+t('Вода')+'</h2><div id="water" class="product-grid">').replace('<div class="sub-intro">','<div class="sub-intro" id="drinks">')
        body+='<div class="shell actions">' +link('/where-to-buy/',t('Где купить'),'cta')+link('/partners/',t('Партнёрам'),'cta alt')+'</div>'
    else:
        trail=link('/',t('Главная'),'crumb')
        if path in PRODUCTS:
            trail+=' / '+link('/products/',t('Продукция'),'crumb')
        inner=content(path,q,t,title,fields or {},errors or {},receipt)
        body=f'<div class="shell inner" data-page="{esc(section)}"><nav class="trail">{trail} / {esc(title)}</nav>{inner}</div>'
    locale='kk' if lang=='kz' else lang
    alternatives=metadata(path,lang,title,t,body,PRODUCTS,PREFIX,PAGES)
    inside='<link rel="stylesheet" href="/assets/interior.css">' if path!='/' else ''
    if path=='/partners/':
        inside+='<link rel="stylesheet" href="/assets/partners.css"><script defer src="/assets/partners.js"></script>'
    markup=f'''<!doctype html><html lang="{locale}"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#102b48">
    <title>{esc(title)} · CHORTOQ</title>{alternatives}
    <link rel="icon" href="/assets/logo-symbol.svg"><link rel="stylesheet" href="/style.css">
    <link rel="stylesheet" href="/film.css"><link rel="stylesheet" href="/pages.css">{inside}
    <script defer src="/site.js"></script>{'<script defer src="/film.js"></script>' if path=='/' else ''}</head>
    <body>{scoped(header)}<main id="content">{scoped(body)}</main>{scoped(footer)}</body></html>'''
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
    def field(name,caption,kind='text',required=False):
        return f'<label>{t(caption)}{" *" if required else ""}<input name="{name}" type="{kind}" value="{esc(values.get(name,""))}" maxlength="180" {"required" if required else ""}></label>'
    def error(name):
        return f'<span class="error" id="err-{name}">'+t(errors[name])+'</span>' if name in errors else ''
    def row(name,control):
        attrs=f'id="field-{name}" '
        if name=='city':
            attrs+='autocomplete="address-level2" '
        elif name=='country':
            attrs+='autocomplete="country-name" '
        if name=='consent' and name not in errors:
            attrs+='aria-describedby="consent-policy" '
        if name in errors:
            attrs+=f'aria-invalid="true" aria-describedby="err-{name}" '
        control=re.sub(r'<(input|select|textarea) ',r'<\1 '+attrs,control,count=1)
        return '<div>'+control+error(name)+'</div>'
    labels=dict(city='Город или регион',email='Электронная почта',phone='Телефон',country='Страна',company='Организация',name='Имя',amount='Объём заказа',sku='Продукт',goal='Цель',note='Комментарий',consent='Обработка данных')
    summary=''
    if errors:
        entries=''.join(f'<li><a href="#field-{k}">{t(labels[k])} — {t(v)}</a></li>' if k in labels else '<li>'+t(v)+'</li>' for k,v in errors.items())
        summary=f'<div class="wide error-summary" tabindex="-1" role="alert" autofocus><strong>{t("Исправьте ошибки в форме")}</strong><ul>{entries}</ul></div>'
    issued,signature=cfg.stamp(values['token'])
    if 'signature' in fields:
        issued,signature=fields['issued'],fields['signature']
    note=row('note',f'<label>{t("Комментарий")}<textarea name="note" rows="3" maxlength="1500">{esc(values.get("note",""))}</textarea></label>')
    consent=row('consent',f'<label class="check"><input type="checkbox" name="consent" value="yes" required {"checked" if values.get("consent")=="yes" else ""}>{t("Согласен на обработку данных для ответа на заявку")} *</label>')
    body=f'''<form class="inquiry" method="post" action="./" novalidate>
      {summary}<input type="hidden" name="issued" value="{issued}"><input type="hidden" name="signature" value="{signature}">
      <label hidden aria-hidden="true">Website<input name="website" autocomplete="off" tabindex="-1"></label>
      <h2 class="wide">{t("Условия поставки")}</h2><input type="hidden" name="token" value="{esc(values['token'])}">
      {row('goal',select('goal',t('Цель'),{k:t(v) for k,v in GOALS.items()},values['goal']))}
      {row('sku',select('sku',t('Продукт'),product_options(t,t('Нужна помощь с выбором')),values['sku']))}
      {row('country',field('country','Страна',required=True))}
      {row('city',field('city','Город или регион',required=values['goal']!='export'))}
      <h2 class="wide">{t("Контактные данные")}</h2>
      {row('company',field('company','Организация',required=True))}
      {row('name',field('name','Имя',required=True))}
      <p class="wide">{t("Укажите телефон или почту. Для поставок внутри страны укажите регион.")}</p>
      {row('email',field('email','Электронная почта','email'))}
      {row('phone',field('phone','Телефон','tel'))}
      <h2 class="wide">{t("Объём и комментарий")}</h2>
      {row('amount',field('amount','Объём заказа','number'))}
      {row('unit',select('unit',t('Единица'),{'':t('Выбрать'),'pieces':t('шт.'),'boxes':t('упак.'),'pallets':t('Палета')},values.get('unit','')))}
      <label class="wide check"><input type="checkbox" name="unknown" {"checked" if values.get("unknown") else ""}>{t("Объём нужно уточнить")}</label>
      <div class="wide">{note}</div>
      {'' if cfg.LIVE else '<p class="wide">'+t("На этом стенде заявки сохраняются локально. Для обращения в компанию используйте контакты.")+'</p>'}
      <div class="wide">{consent} <a id="consent-policy" href="/privacy/" target="_blank" rel="noopener">{t('Обработка данных')} ↗</a></div>
      <div class="wide"><button class="cta">{t("Отправить заявку" if cfg.LIVE else "Сохранить заявку")}</button> {link('/feedback/',t('Контакты'))}</div>
    </form>'''
    return body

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
                body+=f'<section class="spring"><img src="{pic}" alt=""><div><h2>{name}</h2><p>{t(copy)}</p>'+link(dest,t('Выберите вариант')+' ↗')+'</div></section>'
            links=links[2:]
        else:
            body+='<div class="chapter"><h2>'+t(sub)+'</h2><div><p>'+t(first)+'</p><p>'+t(second)+'</p>'
            if path=='/research/':
                body+=link('https://chortoq.com/research/',t('Открыть исследования')+' ↗','cta')
            body+='</div></div>'
        return body+'</article><nav class="related">'+navlinks(links,t)+'</nav>'
    return heading+link('/',t('Главная'),'cta')
