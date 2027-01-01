"""Optional UI smoke check: pip install playwright; playwright install chromium."""
import json
import os
from playwright.sync_api import expect, sync_playwright

results=[]
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True, executable_path=os.environ.get("CHROMIUM_PATH"))
    for width,height in [(1440,900),(390,844)]:
        page=browser.new_page(viewport={'width':width,'height':height})
        errors=[]
        page.on('pageerror',lambda e: errors.append(str(e)))
        page.goto('http://127.0.0.1:8000')
        page.get_by_role('button',name='Search / Найти').click()
        page.wait_for_function("document.querySelector('#status').textContent === '1 results'")
        assert page.locator('article').count()==1
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.locator('#q').fill('Стабилизатор от 45 В')
        page.get_by_role('button',name='Search / Найти').click()
        page.wait_for_function("document.querySelector('#status').textContent === '2 results'")
        assert page.locator('article').count()==2
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.locator('#q').fill('generator or')
        page.get_by_role('button',name='Search / Найти').click()
        expect(page.get_by_role('status')).to_have_text('Expected one to eight nonempty OR clauses')
        assert page.locator('article').count()==0
        assert not errors
        results.append({'viewport':[width,height],'generator_hits':1,'stabilizer_hits':2,'horizontal_overflow':False,'js_errors':errors})
        page.close()
    browser.close()
print(json.dumps(results,indent=2))
