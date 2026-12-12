"""Responsive layout, private printing and JS-free routes in isolated Chromium."""
import os
from playwright.sync_api import sync_playwright,expect

base='http://127.0.0.1:'+os.getenv('SMOKE_PORT','8787')
widths=(320,375,390,430,768,1024,1280,1440,1920,2560)
order='/request/?sku=premium-glass-500&unit=boxes&amount=25'
paths=('/','/products/?pack=pet-1500',order,'/partners/')

with sync_playwright() as api:
    browser=api.chromium.launch()
    page=browser.new_page(reduced_motion='reduce')
    for prefix in ('','/uz','/kz','/en'):
        for path in paths:
            response=page.goto(base+prefix+path)
            assert response.status==200,(prefix,path)
            page.evaluate('document.fonts.ready.then(()=>true)')
            for width in widths:
                page.set_viewport_size({'width':width,'height':900})
                overflow=page.evaluate('document.documentElement.scrollWidth-innerWidth')
                assert overflow<=0,(prefix,path,width,overflow)
                if path==order:
                    expect(page.locator('[data-order-total]')).to_contain_text('300')
    print('160 viewport/locale checks passed')
    page.goto(base+order)
    page.locator('#field-name').fill('Private contact')
    page.locator('#field-note').fill('Private note')
    page.emulate_media(media='print')
    expect(page.locator('.order-sheet')).to_be_visible()
    expect(page.locator('.inquiry :is(input,textarea,select):visible')).to_have_count(0)
    expect(page.locator('body')).not_to_contain_text('Private contact')
    page.close()

    plain=browser.new_page(java_script_enabled=False)
    plain.goto(base+'/products/?pack=pet-1500#compare')
    expect(plain.locator('#compare a')).to_have_count(3)
    plain.locator('#compare select').select_option('glass-500')
    plain.locator('#compare button').press('Enter')
    expect(plain.locator('#compare a')).to_have_count(4)
    plain.goto(base+'/request/')
    expect(plain.locator('.order-sheet')).to_be_hidden()
    plain.locator('.inquiry button[type=submit]').press('Enter')
    expect(plain.locator('.error-summary')).to_be_visible()
    browser.close()
    print('Print privacy and JS-free routes passed')
