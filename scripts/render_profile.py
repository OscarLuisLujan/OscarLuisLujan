"""Render the approved Pages portfolio at README widths using Chrome."""
from base64 import b64encode
from io import BytesIO
from pathlib import Path
from shutil import which
from PIL import Image
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
out = root / 'assets/v5'
out.mkdir(parents=True, exist_ok=True)


def picture(image, x=0, y=0, animation=''):
    buffer = BytesIO()
    image.save(buffer, 'PNG', optimize=True)
    data = b64encode(buffer.getvalue()).decode()
    return (f'<image x="{x}" y="{y}" width="{image.width}" height="{image.height}" '
            f'xlink:href="data:image/png;base64,{data}">{animation}</image>')


def render_stack(page, mode):
    # Capture both states once. Only the highlighted tiles animate in Markdown.
    area = page.locator('#skills')
    base = Image.open(BytesIO(area.screenshot())).convert('RGB')
    base.save(out / f'{mode}-still.png', optimize=True)
    page.locator('li').evaluate_all("items => items.forEach(item => item.classList.add('lit'))")
    active = Image.open(BytesIO(area.screenshot())).convert('RGB')
    box = area.bounding_box()
    scale = base.width / box['width']
    layers = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {base.width} {base.height}">', picture(base)]
    for row, group in enumerate(area.locator('ul').all()):
        tiles = group.locator('.disc').all()
        count = len(tiles)
        for index, tile in enumerate(tiles):
            rect = tile.bounding_box()
            left = round((rect['x'] - box['x'] - 1) * scale)
            top = round((rect['y'] - box['y'] - 1) * scale)
            size = round((rect['width'] + 2) * scale)
            crop = active.crop((left, top, left + size, top + size))
            offset = (row - index) % count
            times = f'0;{.20/count};{.84/count};{1.04/count};1'
            fade = (f'<animate attributeName="opacity" values="0;1;1;0;0" keyTimes="{times}" '
                    f'begin="-{offset*1.12+.24:.3f}s" dur="{count*1.12:.3f}s" repeatCount="indefinite"/>')
            layers.append(picture(crop, left, top, fade))
    layers.append('</svg>')
    (out / f'{mode}-wave.svg').write_text(''.join(layers))


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=which('google-chrome'))
    for mode, width in [('mobile', 390), ('tablet', 768), ('desktop', 1100)]:
        page = browser.new_page(viewport={'width':width,'height':3200}, device_scale_factor=1.5, reduced_motion='reduce')
        page.goto((root / 'docs/portafolio.html').as_uri())
        page.evaluate('Promise.all([...document.images].map(img=>img.decode()))')
        assert page.locator('article').count() == 5
        assert page.locator('.disc').count() == 30
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.locator('button').click()
        page.wait_for_function("document.querySelectorAll('li.lit').length === 5", timeout=5000)
        page.locator('button').click()
        assert page.locator('li.lit').count() == 0
        page.locator('li').first.hover()
        assert page.locator('li.lit').count() == 1
        page.mouse.move(0,0)
        page.evaluate("""() => {
          const stack = document.createElement('div');
          stack.id = 'skills';
          document.body.append(stack);
          stack.append(...document.querySelectorAll('section'));
        }""")
        page.locator('main').screenshot(path=out / f'{mode}-projects.png')
        render_stack(page, mode)
        print(mode, 'verified', flush=True)
        page.close()
    browser.close()
