"""Check the scroll affordances without assuming animation frame timing."""
import os
from playwright.sync_api import sync_playwright,expect

base='http://127.0.0.1:'+os.getenv('SMOKE_PORT','8787')
with sync_playwright() as api:
    browser=api.chromium.launch()
    page=browser.new_page(viewport={'width':1440,'height':900})
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(base+'/partners/')
    nav=page.locator('.chapter-rail')
    expect(nav.locator('a')).to_have_count(7)
    expect(nav.locator('[aria-current]')).to_have_attribute('href','#intro')
    nav.locator('a[href="#for-classic"]').click()
    expect(nav.locator('[aria-current]')).to_have_attribute('href','#for-classic')
    expect(page.locator('.pool')).to_have_attribute('data-current','1')
    page.evaluate("document.querySelector('#bottling').scrollIntoView({behavior:'instant'})")
    expect(nav.locator('[aria-current]')).to_have_attribute('href','#bottling')
    page.evaluate("window.scrollBy({top:-120,behavior:'instant'})")
    expect(page.locator('.topbar .header-inner')).to_have_css('position','fixed')
    page.set_viewport_size({'width':375,'height':812})
    expect(nav).to_be_hidden()
    page.evaluate("document.querySelector('#for-classic').scrollIntoView({behavior:'instant'})")
    expect(page.locator('.topbar .header-inner')).not_to_have_css('position','fixed')
    page.evaluate("window.scrollTo({top:document.body.scrollHeight,behavior:'instant'})")
    expect(page.locator('.tide')).to_be_in_viewport()
    page.evaluate("window.scrollBy({top:-140,behavior:'instant'})")
    menu=page.locator('.mobile-menu')
    expect(page.locator('.topbar .header-inner')).to_have_css('position','fixed')
    menu.locator('summary').click()
    expect(menu.locator('[lang]')).to_have_count(4)
    page.keyboard.press('Escape')
    expect(menu.locator('summary')).to_be_focused()
    page.emulate_media(reduced_motion='reduce')
    page.goto(base+'/')
    expect(page.locator('.line-switch')).to_have_class('line-switch tracking')
    page.locator('[data-switch=premium]').press('ArrowRight')
    expect(page.locator('[data-switch=classic]')).to_have_attribute('aria-pressed','true')
    assert page.locator('video').evaluate('v => v.paused')
    assert page.evaluate('getComputedStyle(document.documentElement).scrollBehavior')=='auto'
    assert not errors,errors
    browser.close()
    print('Chapter links, floating menu, pinned bottle and reduced motion passed')
