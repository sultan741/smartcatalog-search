"""Optional UI smoke check: pip install playwright; playwright install chromium."""
import json
import os
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

results=[]
url = os.environ.get('DEMO_URL', 'http://127.0.0.1:8000')
screenshots = os.environ.get('SCREENSHOT_DIR')
if screenshots:
    Path(screenshots).mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True, executable_path=os.environ.get("CHROMIUM_PATH"))
    for width,height in [(1440,900),(390,844)]:
        page=browser.new_page(viewport={'width':width,'height':height})
        errors=[]
        page.on('pageerror',lambda e: errors.append(str(e)))
        page.goto(url)
        page.get_by_role('button',name='Search / Найти').click()
        page.wait_for_function("document.querySelector('#status').textContent === '1 results'", timeout=60000)
        assert page.locator('article').count()==1
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.locator('#q').fill('Стабилизатор от 45 В')
        page.get_by_role('button',name='Search / Найти').click()
        page.wait_for_function("document.querySelector('#status').textContent === '2 results'")
        assert page.locator('article').count()==2
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.locator('#q').fill('Стабилизатор 100–250 В')
        page.get_by_role('button',name='Search / Найти').click()
        expect(page.get_by_role('status')).to_have_text('2 results')
        assert page.get_by_text('Stabilizer / Стабилизатор 45').count() == 0
        if screenshots:
            page.screenshot(path=str(Path(screenshots) / f'demo-{width}.png'), full_page=True)
        page.locator('#q').fill('generator or')
        page.get_by_role('button',name='Search / Найти').click()
        expect(page.get_by_role('status')).to_have_text('Expected one to eight nonempty OR clauses')
        assert page.locator('article').count()==0
        assert not errors
        results.append({'viewport':[width,height],'generator_hits':1,'stabilizer_hits':2,'horizontal_overflow':False,'js_errors':errors})
        page.close()
    browser.close()
print(json.dumps(results,indent=2))
