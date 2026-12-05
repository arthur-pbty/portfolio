#!/usr/bin/env python3
"""Vérification navigateur de la version statique générée (pas de cargo nécessaire)."""
import http.server
import socketserver
import threading
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
class SiteHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(root/'dist'), **kwargs)
    def end_headers(self):
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; img-src 'self' data:; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self'; form-action 'none'")
        super().end_headers()
    def log_message(self, fmt, *args):
        pass

class ReusableTCPServer(socketserver.TCPServer):
    allow_reuse_address = True

with ReusableTCPServer(('127.0.0.1', 0), SiteHandler) as server:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url = 'about:blank'
    html = (root/'dist/index.html').read_text()
    import re
    css = next((root/'dist/assets').glob('site.*.css')).read_text()
    js = next((root/'dist/assets').glob('app.*.js')).read_text()
    html = re.sub(r'<link rel="stylesheet" href="assets/site[^"]+">', lambda m: '<style>'+css+'</style>', html)
    html = re.sub(r'<script src="assets/app[^"]+" defer></script>', '', html)
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True, executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for view, width, height in [('desktop',1440,900),('mobile',390,844)]:
            page=browser.new_page(viewport={'width':width,'height':height}, device_scale_factor=1, reduced_motion='reduce')
            errors=[]
            page.on('pageerror',lambda e: errors.append(str(e)))
            page.set_content(html, wait_until='domcontentloaded')
            page.add_script_tag(content=js)
            page.wait_for_timeout(400)
            assert page.locator('.sheet').count() >= 7
            assert page.locator('link[rel=stylesheet]').count() > 0
            assert page.locator('.sponsor-card').count()==2
            assert page.locator('.sponsor-fallback').count()==2
            assert page.locator('.photo').count()==4
            assert page.locator('.zoom-dialog').count()==1
            page.screenshot(path=str(root/f'preview_{view}.png'))
            page.locator('.photo').first.evaluate('(el) => el.click()')
            assert page.locator('.zoom-dialog').is_visible()
            assert page.locator('.zoom-caption').inner_text() != ''
            page.keyboard.press('ArrowRight')
            assert page.locator('.zoom-count').inner_text().startswith('02')
            page.keyboard.press('Escape')
            page.wait_for_timeout(330)
            assert page.locator('.zoom-dialog').is_hidden()
            page.set_content((root/'dist/mentions-legales.html').read_text(), wait_until='domcontentloaded')
            assert 'Mentions légales' in page.locator('h1').inner_text()
            page.set_content((root/'dist/confidentialite.html').read_text(), wait_until='domcontentloaded')
            assert 'Confidentialité' in page.locator('h1').inner_text()
            print(view, 'ok', 'errors',errors)
            assert not errors, errors
            page.close()
        browser.close()
    server.shutdown()
