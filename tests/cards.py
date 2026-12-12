"""Compare the approved product artwork in the same Chromium build and OS."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

port,folder=sys.argv[1:3]
target=Path(folder)
target.mkdir(parents=True,exist_ok=True)
with sync_playwright() as api:
    browser=api.chromium.launch()
    for width in (375,1440):
        page=browser.new_page(viewport={'width':width,'height':900},reduced_motion='reduce')
        page.goto('http://127.0.0.1:'+port+'/products/',timeout=120000)
        page.mouse.move(0,0)
        page.evaluate("""async () => {
          await document.fonts.ready;
          await Promise.all([...document.querySelectorAll('.product-card img')].map(img=>{
            img.loading='eager'; return img.decode();
          }));
        }""")
        cards=page.locator('.product-card')
        assert cards.count()==7
        for card in cards.all():
            name=f"{width}-{card.get_attribute('id')}.png"
            # Make the scroll offset deterministic even when a preceding
            # screenshot left this card only partially visible.
            card.evaluate('''async node => {
              node.scrollIntoView({block:'center',behavior:'instant'});
              await document.fonts.ready;
              await new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done)));
            }''')
            assert not card.evaluate('node=>node.matches(":hover")')
            data=card.screenshot(animations='disabled',path=target/name)
            if len(sys.argv)>3:
                assert data==(Path(sys.argv[3])/name).read_bytes(),name
        page.close()
        print('7 cards checked',width,flush=True)
    browser.close()
