"""Milestones from the manufacturer's Classic and heritage publications."""
from html import escape

# https://chortoq.com/product/chortoq-classic/
# https://chortoq.com/heritage/chortoq-proizvodstvo.html
# https://chortoq.com/about/
INTRO = (
    'Чартак — город в Ферганской долине, в Наманганской области Узбекистана. Здесь, в долине реки Чартак-Сай, геологи искали нефть и нашли горячую минеральную воду.',
    'Несколько лет спустя неподалёку пробурили скважину № 32. Именно из неё сегодня добывают воду для Chortoq Classic.',
)
CHAPTERS = (
    ('1947','Как открыли источники','Во время разведки нефти сразу из трёх скважин под напором забила горячая вода. У неё был отчётливый горько-солёный вкус. Так началась история минеральных источников Чартака.'),
    ('1953','Скважина № 32','На этот раз бурильщики искали пресную питьевую воду. На глубине 507 метров они нашли минеральную. Первые бутылки наполняли прямо у скважины и продавали под названием «Наманган».'),
    ('1970-е','Первый завод','По воспоминаниям местных жителей, к 1974 году строительство завода близилось к завершению. Воду от скважины привозили в цистернах, а готовые бутылки отправляли по железной дороге в другие республики.'),
    ('Сегодня','Два источника CHORTOQ','Минеральную воду Classic добывают рядом с заводом. За артезианской водой SUV нужно проехать ещё 14 километров. Глубина этой скважины — 160 метров. Обе воды разливают в Чартаке.'),
)

def history(title,t,link):
    parts = ''.join(f'<p>{escape(t(text))}</p>' for text in INTRO)
    rows = ''.join(
        f'<details name="history"><summary><span>{escape(t(year))}</span>'
        f'<strong>{escape(t(topic))}</strong></summary><p>{escape(t(copy))}</p></details>'
        for year,topic,copy in CHAPTERS
    )
    return f"""<article class="chronicle">
      <div class="history-photo"><img src="/assets/heritage.jpg" width="1280" height="1278"
        alt="{escape(t('Скульптура оленя в Чартаке'))}" fetchpriority="high"></div>
      <div class="history-copy"><h1>{escape(title)}</h1>{parts}
        <section class="history-years" aria-label="{escape(t('История Чартака'))}">{rows}</section>
        <div class="history-next">{link('/sources/',t('Источники'),'cta')}{link('/product/chortoq-classic/','Chortoq Classic →')}{link('/about/',t('О компании'))}</div>
      </div></article>"""
