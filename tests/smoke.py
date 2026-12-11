"""Run against an isolated demo DB only. Browsers installed by CI."""
from playwright.sync_api import sync_playwright,expect
import sys, re
base='http://127.0.0.1:8787'
with sync_playwright() as api:
    browser=getattr(api,sys.argv[1]).launch()
    for width,height in [(375,812),(1440,900)]:
        page=browser.new_page(viewport={'width':width,'height':height})
        errors=[]
        page.on('pageerror',lambda error: errors.append(str(error)))
        page.goto(base+'/')
        expect(page.locator('#hero-products')).to_be_visible()
        expect(page.locator('#hero-title')).to_have_css('opacity','1',timeout=1800)
        page.locator('[data-switch=suv]').click()
        expect(page.locator('.head-buy')).to_have_attribute('href',re.compile('sku=suv$'))
        page.locator('#hero-products').click()
        expect(page.locator('.product-card')).to_have_count(7)
        page.locator('#line-classic a').click()
        page.locator('.variant[href$="classic-glass-500-sparkling"]').click()
        page.locator('.product-page a[href*="where-to-buy"]').click()
        page.locator('[name=city]').select_option(label='Ташкент')
        page.locator('.filters button').click()
        expect(page.locator('.filters + *')).to_contain_text(re.compile('Saxiy|Ташкент'))
        page.goto(base+'/partners/')
        page.locator('.estimate input[name=amount]').fill('25')
        expect(page.locator('output')).to_have_text('300')
        page.locator('.estimate button').click()
        expect(page.locator('.inquiry input[name=amount]')).to_have_value('25')
        page.locator('.inquiry button').click()
        expect(page.locator('.error-summary')).to_be_visible()
        for name,value in [('name','QA'),('email','sample@example.org'),('city','Ташкент'),('company','Demo')]:
            page.locator(f'.inquiry input[name={name}]').fill(value)
        page.locator('[name=consent]').check()
        # The server rejects form submissions faster than three seconds.
        page.wait_for_timeout(3100)
        page.locator('.inquiry button').click()
        expect(page.locator('.notice[role=status]')).to_contain_text('CH-')
        page.goto(base+'/product/chortoq-premium/?sku=premium-glass-500')
        page.locator('footer a[lang=en]').click()
        expect(page.locator('html')).to_have_attribute('lang','en')
        expect(page.locator('.variant.chosen')).to_contain_text('500')
        assert not errors,errors
        page.close()
    browser.close()
