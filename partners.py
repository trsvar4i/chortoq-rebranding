"""Standalone partner presentation. All links and essential content work without JS."""
from html import escape
from catalog import LINES, FORMATS, VARIANTS, label, line_of

def presentation(t, link, sku):
    sku=sku if line_of(sku) else ''
    def action(path, title, kind='solid', **params):
        return link(path,t(title),'deal '+kind,**params)
    def request(goal,title,kind='solid',fallback=''):
        return action('/request/',title,kind,goal=goal,sku=sku or fallback)
    scenes=[
      ('premium','HoReCa','Для сервировки','Фигурное стекло Chortoq Premium для ресторанов, отелей и банкетов. Закажите образцы, чтобы выбрать объём под вашу сервировку.',
       request('sample','Запросить образцы',fallback='premium')+request('horeca','Обсудить поставку','plain','premium')),
      ('classic','Chortoq Classic','Для торговой сети','Соберите полку из минеральной воды Classic и артезианской SUV. Сравните форматы в стекле и ПЭТ, добавьте вкусовые линейки.',
       request('retail','Обсудить ассортимент',fallback='classic')+action('/products/','Все линейки','plain')),
      ('suv','Chortoq SUV','Для дистрибьюторов','Выберите территорию и формат поставки. Региональный отдел продаж поможет уточнить ассортимент, объём партии и условия доставки.',
       request('distribution','Стать дистрибьютором',fallback='suv')+action('/vendors/','Отдел продаж','plain'))
    ]
    photos=chapters=''
    for i,(key,kicker,heading,copy,links) in enumerate(scenes):
        path,img,name,_=LINES[key]
        img=img.replace('.png','.webp')
        photos+=f'<img src="{img}" alt="" loading="lazy" class="edition e-{key}">'
        chapters+=f'''<article id="for-{key}" class="pitch"><img class="inline-pack" loading="lazy" alt="" src="{img}">
          <div><span class="signature">{kicker}</span><h2>{t(heading)}</h2><p>{t(copy)}</p>
          <div class="deals">{links}</div></div></article>'''
    options=''
    default=sku if sku in VARIANTS and line_of(sku) in ('premium','suv','classic') else next(k for k in VARIANTS if line_of(k)==(sku if sku in ('suv','classic') else 'premium'))
    for code,(key,pack,taste) in VARIANTS.items():
        if key not in ('premium','classic','suv'):continue
        counts=FORMATS[key][pack]
        if not counts:continue
        options+=f'<option value="{code}" data-size="{counts[0]}" {"selected" if code==default else ""}>{escape(label(code,t))}</option>'
    count=FORMATS[line_of(default)][VARIANTS[default][1]][0]
    selected='<p class="carry">'+t('Ваш выбор')+' · '+escape(label(sku,t))+'</p>' if sku else ''
    return f'''<div class="partner">
      <header class="overture" id="intro">
       <img alt="" src="/assets/chortoq-premium-opening.jpg" fetchpriority="high">
       <div class="shell"><div class="opening">
        <h1>{t('Партнёрам')}</h1>
        <p>{t('Поставки воды для ресторанов, магазинов и дистрибьюторов.')}</p>
        <div class="deals">{action('#collection','Выбрать направление','light')}{request('wholesale','Запросить поставку','plain')}</div>
        {selected}
       </div></div>
      </header>
      <section class="showcase" id="collection">
        <div class="theatre" aria-hidden="true"><div class="pool"><div class="ripple"></div>{photos}
         <div class="index"><span>Premium</span><span>Classic</span><span>SUV</span></div></div></div>
        <div class="script">{chapters}</div>
      </section>
      <section class="freight" id="estimate"><div class="shell">
        <div><h2>{t('Объём поставки')}</h2><p>{t('Выберите воду и укажите число упаковок. Точную фасовку и условия отгрузки подтвердит отдел продаж.')}</p>
        {action('/products/','Вся продукция','plain')}</div>
        <form action="/request/" method="get" class="estimate">
          <input type="hidden" name="goal" value="wholesale"><input type="hidden" name="unit" value="boxes">
          <label>{t('Продукт')}<select name="sku">{options}</select></label>
          <div class="load"><label>{t('Упаковок')}<input name="amount" type="number" min="1" max="999999" value="10" required></label>
          <div hidden><span>{t('Бутылок в упаковке')}</span><span class="multiple">× {count}</span></div></div>
          <div class="total" hidden><span>{t('Всего бутылок')}</span><output aria-live="polite"></output></div>
          <button class="deal light">{t('Запросить оптовую поставку')}</button>
        </form>
      </div></section>
      <section class="origin shell" id="bottling"><div class="inspection"><img src="/assets/factory.jpg" alt="" loading="lazy"></div>
        <div><span class="signature">{t('Чартак, Ферганская долина')}</span><h2>{t('Розлив и контроль')}</h2>
        <p>{t('На линии розлива автоматический контроль дополняют ручной проверкой.')}</p>
        <div class="deals">{action('/quality/','Сертификаты','solid',sku=sku)}{action('/production/','Производство','plain')}</div></div>
      </section>
      <section class="overseas" id="export"><div class="shell"><h2>{t('Экспорт')}</h2><p>{t('Найдите импортёра в своей стране или обсудите с нами выход на новый рынок.')}</p>
      <div class="deals">{action('/export-import/','Найти импортёра','solid',sku=sku)}{request('export','Обсудить новый рынок','plain')}</div></div></section>
      </div>'''
