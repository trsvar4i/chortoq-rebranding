"""Milestones from the manufacturer's Classic and heritage publications."""
from html import escape

INTRO = (
    'Чартак — город в Ферганской долине, в Наманганской области Узбекистана. Здесь, в долине реки Чартак-Сай, геологи искали нефть и нашли горячую минеральную воду.',
    'Несколько лет спустя неподалёку пробурили скважину № 32. Именно из неё сегодня добывают воду для Chortoq Classic.',
)
CHAPTERS = (
    ('1947','Как открыли источники','Во время разведки нефти сразу из трёх скважин под напором забила горячая вода. У неё был отчётливый горько-солёный вкус. Так началась история минеральных источников Чартака.'),
    ('1953','Скважина № 32','На этот раз бурильщики искали пресную питьевую воду. На глубине 507 метров они нашли минеральную. Первые бутылки наполняли прямо у скважины и продавали под названием «Наманган».'),
    ('1970-е','Первый завод','По воспоминаниям местных жителей, к 1974 году строительство завода близилось к завершению. Воду от скважины привозили в цистернах, а готовые бутылки отправляли по железной дороге в другие республики.'),
    ('Сегодня','Два источника CHORTOQ','Минеральную воду Classic добывают рядом с заводом. Артезианскую воду SUV добывают из скважины глубиной 160 метров в 14 километрах от завода. Обе воды разливают в Чартаке.'),
)

SOURCES = (
    ('https://chortoq.com/product/chortoq-classic/', 'Chortoq Classic', 'Страница продукта'),
    ('https://chortoq.com/heritage/chortoq-proizvodstvo.html', 'История завода', 'Архив производителя'),
    ('https://chortoq.com/about/', 'Производство', 'Описание скважин и розлива'),
)
ANCHORS = ('discovery','well-32','first-plant','today')
CITATIONS = (1,2,2,3)

def history(title,t,link):
    def tr(text):
        return escape(t(text))
    def cite(n):
        return f'<sup class="wiki-ref"><a href="#reference-{n}" aria-label="{tr("Источник")} {n}">[{n}]</a></sup>'
    intro = ''.join(f'<p{"" if i else " class=wiki-lead"}>{tr(text)}{cite(i+1)}</p>' for i,text in enumerate(INTRO))
    sections, index = [], []
    for anchor, source, (date,topic,copy) in zip(ANCHORS,CITATIONS,CHAPTERS):
        index.append(f'<li><a href="#{anchor}">{tr(topic)}</a></li>')
        sections.append(f'<section id="{anchor}"><h2>{tr(topic)}</h2>'
                        f'<p><strong>{tr(date)}.</strong> {tr(copy)}{cite(source)}</p></section>')
    refs = ''.join(f'<li id="reference-{i}"><a href="{url}">{tr(name)}</a>. CHORTOQ, {tr(kind)}.</li>'
                   for i,(url,name,kind) in enumerate(SOURCES,1))
    data = ''.join(f'<div><dt>{tr(term)}</dt><dd>{tr(value)}</dd></div>' for term,value in (
        ('Страна','Узбекистан'),('Регион','Наманганская область'),('Местность','Ферганская долина'),
        ('Скважина № 32','507 м'),('Открытие источников','1947'),
    ))
    return f"""<article class="wiki-article">
      <header class="wiki-head" id="history-top"><h1>{escape(title)}</h1></header>
      <div class="wiki-intro">{intro}</div>
      <nav class="wiki-toc" aria-labelledby="history-contents"><h2 id="history-contents">{tr('Содержание')}</h2>
      <ol>{''.join(index)}<li><a href="#notes">{tr('Примечания')}</a></li><li><a href="#further">{tr('См. также')}</a></li></ol></nav>
      <aside class="wiki-facts" aria-labelledby="history-facts"><h2 id="history-facts">{tr('Чартак')}</h2>
        <figure><img src="/assets/heritage.jpg" width="1280" height="1278" alt="{tr('Скульптура оленя в Чартаке')}">
        <figcaption>{tr('Скульптура оленя в Чартаке')}</figcaption></figure><dl>{data}</dl></aside>
      <div class="wiki-text">{''.join(sections)}
        <section id="notes"><h2>{tr('Примечания')}</h2><ol class="wiki-notes">{refs}</ol></section>
        <section id="further"><h2>{tr('См. также')}</h2><ul>
          <li>{link('/sources/',t('Источники'),'wiki-link')}</li>
          <li>{link('/product/chortoq-classic/','Chortoq Classic','wiki-link')}</li>
          <li>{link('/about/',t('О компании'),'wiki-link')}</li></ul></section>
      </div></article>"""
