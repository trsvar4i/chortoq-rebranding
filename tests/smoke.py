"""Run against an isolated demo DB only. Browsers installed by CI."""
from playwright.sync_api import sync_playwright,expect
import sys, re, os
from urllib.parse import parse_qs
base='http://127.0.0.1:'+os.getenv('SMOKE_PORT','8787')
with sync_playwright() as api:
    browser=getattr(api,sys.argv[1]).launch()
    for width,height in [(375,812),(1440,900)]:
        page=browser.new_page(viewport={'width':width,'height':height})
        page.set_default_navigation_timeout(120000)
        errors=[]
        page.on('pageerror',lambda error: errors.append(str(error)))
        page.goto(base+'/',wait_until='domcontentloaded')
        page.evaluate('document.fonts.ready.then(() => true)')
        if width==375:
            assert page.locator('video').evaluate('v => v.paused')
        sizes=page.evaluate('''() => performance.getEntriesByType("resource").filter(r=>!r.name.includes(".mp4")).map(r=>[r.name,r.encodedBodySize])''')
        print(width, 'bytes excluding video:',sum(n for url,n in sizes)+len(page.content().encode()),flush=True)
        assert not any('.png' in url for url,n in sizes),sizes
        expect(page.locator('#hero-products')).to_be_visible()
        expect(page.locator('#hero-title')).to_have_css('opacity','1',timeout=1800)
        page.locator('[data-switch=suv]').click()
        expect(page.locator('.head-buy')).to_have_attribute('href',re.compile('sku=suv$'))
        page.locator('#hero-products').click()
        expect(page.locator('.product-card')).to_have_count(7)
        page.locator('#compare select').select_option('pet-1500')
        page.locator('#compare button').click()
        expect(page.locator('#compare select')).to_have_value('pet-1500')
        expect(page.locator('#compare a')).to_have_count(3)
        expect(page.locator('#compare a[href$=suv-pet-1500-still]')).to_have_count(1)
        page.locator('#line-classic a').click()
        page.locator('.variant[href$="classic-glass-500-sparkling"]').click()
        page.locator('.product-page a[href*="where-to-buy"]').click()
        page.locator('[name=city]').select_option(label='Ташкент')
        page.locator('.filters button').click()
        expect(page.locator('.filters + *')).to_contain_text(re.compile('Saxiy|Ташкент'))
        page.goto(base+'/partners/')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.locator('.estimate input[name=amount]').fill('25')
        expect(page.locator('output')).to_have_text('300')
        page.locator('.estimate button').click()
        expect(page.locator('.inquiry input[name=amount]')).to_have_value('25')
        total=page.locator('[data-order-total]')
        expect(total).to_have_text('300 шт.')
        page.locator('[name=unknown]').check()
        expect(page.locator('#field-amount')).to_be_disabled()
        expect(page.locator('.order-print')).to_be_hidden()
        page.locator('[name=unknown]').uncheck()
        expect(total).to_have_text('300 шт.')
        page.locator('.inquiry button[type=submit]').click()
        expect(total).to_have_text('300 шт.')
        expect(page.locator('.error-summary')).to_be_visible()
        city=page.locator('#field-city')
        expect(city).to_have_attribute('aria-invalid','true')
        expect(page.locator('.error-summary')).to_be_focused()
        page.locator('.error-summary a[href="#field-city"]').click()
        city.click()
        expect(city).to_be_focused()
        city.press_sequentially('Toshkent')
        expect(city).to_have_value('Toshkent')
        city.select_text()
        if sys.argv[1]=='webkit' and sys.platform.startswith('linux'):
            # WebKitGTK's automation insertText drops Cyrillic. Exercise the
            # browser editor (including its input event), never assign .value.
            assert page.evaluate("document.execCommand('insertText',false,'Ташкент')")
        else:
            page.keyboard.insert_text('Ташкент')
        expect(city).to_have_value('Ташкент')
        page.go_back()
        expect(city).to_have_value('Ташкент')
        for name,value in [('name','QA'),('email','sample@example.org'),('company','Demo')]:
            page.locator(f'.inquiry input[name={name}]').fill(value)
        page.locator('[name=consent]').check()
        # The server rejects form submissions faster than three seconds.
        page.wait_for_timeout(3100)
        expect(city).to_have_value('Ташкент')
        with page.expect_response(lambda r:r.request.method=='POST' and '/request/' in r.url) as result:
            page.locator('.inquiry button[type=submit]').click()
        assert parse_qs(result.value.request.post_data)['city']==['Ташкент']
        assert result.value.status==200,result.value.status
        expect(page.locator('.notice[role=status]')).to_contain_text('CH-')
        page.goto(base+'/product/chortoq-premium/?sku=premium-glass-500')
        page.locator('footer a[lang=en]').click()
        expect(page.locator('html')).to_have_attribute('lang','en')
        expect(page.locator('.variant.chosen')).to_contain_text('500')
        page.goto(base+'/request/?sku=premium-glass-750&amount=2&unit=boxes')
        expect(total).to_have_text('18 шт.')
        page.locator('#field-unit').select_option('pallets')
        expect(page.locator('[data-equation]')).to_contain_text('уточнит')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert not errors,errors
        page.close()
    browser.close()
