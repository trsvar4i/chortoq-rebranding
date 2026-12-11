"""A short history based on CHORTOQ's product and archive pages."""
from html import escape

INTRO = (
    'История Chortoq началась в Ферганской долине, где во время поисков нефти '
    'обнаружили горячую минеральную воду.'
)
CHAPTERS = (
    ('discovery', '1947', 'Открытие источников',
     'В долине Чартак-Сая из трёх разведочных скважин забила горячая минеральная вода.'),
    ('well-32', '1953', 'Скважина № 32',
     'На глубине 507 метров нашли воду, которую начали разливать под маркой «Наманган».'),
    ('first-plant', '1970-е', 'Первый завод',
     'В Чартаке построили завод. Воду в бутылках отправляли по железной дороге.'),
    ('today', 'Сегодня', 'Два источника',
     'В Чартаке разливают минеральную Chortoq Classic и артезианскую Chortoq SUV.'),
)
SOURCES = (
    ('https://chortoq.com/product/chortoq-classic/', 'Chortoq Classic'),
    ('https://chortoq.com/heritage/chortoq-proizvodstvo.html', 'История завода'),
    ('https://chortoq.com/about/', 'Производство'),
)


def history(title, t, link):
    def tr(text):
        return escape(t(text))

    milestones = ''.join(
        f'<li id="{anchor}"><p class="heritage-year">{tr(year)}</p>'
        f'<h2>{tr(heading)}</h2><p class="heritage-detail">{tr(copy)}</p></li>'
        for anchor, year, heading, copy in CHAPTERS
    )
    sources = ''.join(
        f'<li id="reference-{index}">{link(url, t(label), "heritage-link")}</li>'
        for index, (url, label) in enumerate(SOURCES, 1)
    )
    return f"""<article class="heritage-article">
      <header class="heritage-intro" id="history-top">
        <div class="heritage-summary">
          <p class="heritage-place">{tr('Наманганская область, Ферганская долина')}</p>
          <h1>{escape(title)}</h1>
          <p class="heritage-lead">{tr(INTRO)}</p>
        </div>
        <figure><img src="/assets/heritage.jpg" width="1280" height="1278"
          alt="{tr('Скульптура оленя в Чартаке')}"></figure>
      </header>
      <ol class="heritage-timeline" aria-label="{tr('История Чартака')}">{milestones}</ol>
      <footer class="heritage-footer">
        <div id="notes"><span>{tr('По материалам CHORTOQ')}</span><ul>{sources}</ul></div>
        <div id="further">{link('/sources/',t('Источники')+' →','heritage-link')}</div>
      </footer>
    </article>"""
