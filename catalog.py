from pathlib import Path
import json
import re
from datetime import date

ROOT = Path(__file__).resolve().parent
PUBLIC = ROOT / 'public'
HOME = (ROOT / 'home.html').read_text()
CATALOG = (ROOT / 'catalog.html').read_text()
FORMATS = json.loads((ROOT / 'formats.json').read_text())
OFFICES = json.loads((ROOT / 'offices.json').read_text())
LINES = {}
for key, path, image, title, desc in re.findall(
        r'id="line-([^"]+)">\s*<a class="product-link" href="([^"]+)">.*?<img src="([^"]+)".*?<h3>(.*?)</h3><p>(.*?)</p>', CATALOG, re.S):
    LINES[key] = (path, image, title, desc)

FLAVOURS = {
    'mineral-flavoured': ['Лимон','Лайм','Мята','Базилик'],
    'artesian-flavoured': ['Лимон','Апельсин','Груша','Гранат','Манго','Виноград','Клубника','Яблоко','Мята'],
    'juice': ['Апельсин','Яблоко','Вишня','Гранат'],
    'coffee': ['Latte','Cappuccino'],
    'classic': ['Газированная'],
    'suv': ['Без газа','Газированная'],
}
PACKS = {'pet':'ПЭТ', 'glass':'Стекло', 'aseptic':'Асептическая упаковка','can':'Банка'}
VARIANTS = {}
for line, formats in FORMATS.items():
    for pack in formats:
        for taste in FLAVOURS.get(line, ['']):
            code = {'Газированная':'sparkling','Без газа':'still','Лимон':'lemon','Мята':'mint',
                    'Лайм':'lime','Базилик':'basil','Апельсин':'orange','Груша':'pear','Гранат':'pomegranate',
                    'Манго':'mango','Виноград':'grape','Клубника':'strawberry','Яблоко':'apple',
                    'Вишня':'cherry'}.get(taste,taste.lower())
            sku = '-'.join(filter(None,[line,pack,code]))
            VARIANTS[sku] = (line,pack,taste)

def format_name(pack,t):
    kind, _, size = pack.partition('-')
    return t(PACKS[kind]) + (' · ' + size + ' ' + t('мл') if size else '')

def label(sku,t):
    if sku in LINES:
        return t(LINES[sku][2])
    if sku not in VARIANTS:
        return t('Нужна помощь с выбором')
    line,pack,taste = VARIANTS[sku]
    return ' · '.join(filter(None,[t(LINES[line][2]),format_name(pack,t),t(taste)]))

def line_of(sku):
    return VARIANTS[sku][0] if sku in VARIANTS else sku if sku in LINES else ''

MARKETS = {'UZ':'Узбекистан','KZ':'Казахстан','LV':'Латвия','RU':'Россия','CN':'Китай','US':'США','other':'Другой рынок'}
IMPORTERS = {
    'KZ':('Caspian Beverage Holding','+7 701 035 79 91','dorosh.y@cbh.kz'),
    'RU':('ЧАРТАК АКВАРЕСУРС','+7 910 487 14 42','chortoq-aqua@yandex.ru'),
    'LV':('MOTTRA TRADE HOUSE SIA','','manager@mottra.lv'),
    'US':('FORTUNA INTER TRADING INC','+1 917 561 4797','fortunaexpressinc@yahoo.com'),
    'CN':('SINO-VODA SUPPLY CHAIN MANAGEMENT BEIJING LLC','+86 10 82377377','')
}
GOALS = {'sample':'Образцы для HoReCa','horeca':'Поставка для HoReCa','retail':'Торговая сеть',
         'wholesale':'Оптовая закупка','distribution':'Дистрибуция','export':'Экспорт'}
DOCS = [
    ('classic','glass','ŪR – 23.00.00/A','2023-05-08','2028-05-08','Glass-Mineral-Water.pdf'),
    ('classic','pet','ŪR – 23.01.00/A','2023-12-29','2028-05-08','PET-Mineral-Water.pdf'),
    ('suv','all','S01-PR-344.00.00/A','2025-01-31','2030-01-31','%D0%A1%D0%B5%D1%80%D1%82%D0%B8%D1%84%D0%B8%D0%BA%D0%B0%D1%82-ENG.pdf')
]
def documents(sku,market,today=None):
    if market != 'LV':
        return []
    today = today or date.today().isoformat()
    pack = VARIANTS[sku][1].split('-')[0] if sku in VARIANTS else ''
    return [(doc,doc[4] < today) for doc in DOCS
            if (not sku or line_of(sku)==doc[0]) and (not pack or doc[1] in (pack,'all')) and doc[3]<=today]

SELLERS = [
    ('classic-glass-500-sparkling','chortoq-mineralnaya-voda-gazirovannaya-0-5l-steklo'),
    ('suv-pet-1500-still','chortoq-suv-voda-negazirovannaya-1-5l'),
    ('suv-pet-1500-sparkling','gazirovannaya-voda-chortoq-suv-1-5l')
]
def sellers(city,sku,today=None):
    today = today or date.today().isoformat()
    if city!='Ташкент' or not '2026-12-11' <= today <= '2027-01-10':
        return []
    return sorted([(item!=sku,item,'https://saxiygo.uz/product/'+slug)
                   for item,slug in SELLERS if line_of(item)==line_of(sku)])
