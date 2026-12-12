"""Compare the approved product artwork in the same Chromium build and OS."""
import io, math, sys
from PIL import Image, ImageChops
from pathlib import Path
from playwright.sync_api import sync_playwright

port,folder=sys.argv[1:3]
target=Path(folder)
target.mkdir(parents=True,exist_ok=True)
with sync_playwright() as api:
    browser=api.chromium.launch(args=['--disable-gpu','--disable-lcd-text'])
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
        # A single frame avoids scrolling, hover and per-card clip rounding.
        frame=Image.open(io.BytesIO(page.screenshot(full_page=True,animations='disabled'))).convert('RGB')
        for card in cards.all():
            name=f"{width}-{card.get_attribute('id')}.png"
            rect=card.bounding_box()
            x,y=rect['x'],rect['y']
            bounds=(math.floor(x),math.floor(y),math.ceil(x+rect['width']),math.ceil(y+rect['height']))
            shot=frame.crop(bounds)
            shot.save(target/name)
            if len(sys.argv)>3:
                original=Image.open(Path(sys.argv[3])/name).convert('RGB')
                assert original.size==shot.size,(name,original.size,shot.size)
                diff=ImageChops.difference(original,shot)
                assert diff.getbbox() is None,(name,bounds,diff.getbbox(),diff.getextrema())
        page.close()
        print('7 cards checked',width,flush=True)
    browser.close()
