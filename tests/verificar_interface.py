from pathlib import Path
import json
import sys
from functools import partial
from http.server import ThreadingHTTPServer
from threading import Thread

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from camada_preventiva.visualizacao import Handler, FRONTEND

servidor = ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, directory=str(FRONTEND)))
Thread(target=servidor.serve_forever, daemon=True).start()
from playwright.sync_api import sync_playwright

destino = Path('tmp/entrega/interface')
destino.mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=['--no-sandbox'])
    page = browser.new_page(viewport={'width': 1440, 'height': 1100}, device_scale_factor=2)
    errors = []
    page.on('pageerror', lambda err: errors.append(str(err)))
    page.goto(f'http://127.0.0.1:{servidor.server_port}', wait_until='networkidle')
    page.wait_for_selector('.row')
    page.evaluate('document.fonts.ready')
    assert page.locator('.row').count() == 891
    assert page.evaluate("document.fonts.check('700 20px \"Space Grotesk\"')")
    page.screenshot(path=str(destino/'desktop.png'))
    page.select_option('#priority-filter', 'ALTA')
    assert page.locator('.row').count() == 67
    page.select_option('#confidence-filter', 'CONFIRMADO')
    assert page.locator('.row').count() > 0
    page.locator('.row').nth(1).click()
    assert page.locator('.row.selected').count() == 1
    assert page.locator('#details h2').inner_text()
    page.locator('#clear-filters').click()
    page.locator('[data-sort="N_DENUNCIAS"]').click()
    assert page.locator('.row').count() == 891
    page.locator('#map-link').click()
    page.wait_for_selector('.leaflet-container')
    page.wait_for_selector('.complaint-marker')
    page.select_option('#neighborhood', label='IPUTINGA')
    assert page.locator('.complaint-marker').count() > 0
    page.locator('.complaint-marker').first.click(force=True)
    assert page.locator('#open-group').is_visible()
    page.locator('#open-group').click()
    assert page.locator('#table-screen').is_visible()
    page.locator('#map-link').click()
    page.locator('#mode-heat').click()
    assert page.locator('#mode-heat').get_attribute('aria-pressed') == 'true'
    assert page.locator('.leaflet-heatmap-layer').count() == 1
    page.screenshot(path=str(destino/'mapa-calor.png'))
    page.locator('#mode-points').click()
    page.locator('#back-city').click()
    assert page.locator('#neighborhood').input_value() == ''
    page.screenshot(path=str(destino/'mapa.png'))
    page.set_viewport_size({'width':390,'height':844})
    page.locator('#table-link').click()
    page.locator('#clear-filters').click()
    assert page.locator('.row').count() == 891
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.screenshot(path=str(destino/'mobile.png'))
    page.locator('#map-link').click()
    page.wait_for_selector('#mode-heat', state='visible')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.select_option('#neighborhood', label='IPUTINGA')
    page.wait_for_selector('.complaint-marker')
    page.locator('.complaint-marker').first.press('Enter')
    page.wait_for_selector('#open-group', state='visible')
    page.locator('#open-group').click()
    page.locator('#details').scroll_into_view_if_needed()
    page.screenshot(path=str(destino/'mobile-ficha.png'))
    page.locator('#map-link').click()
    page.wait_for_selector('#mode-heat', state='visible')
    page.locator('#mode-heat').click()
    page.wait_for_selector('.leaflet-heatmap-layer')
    page.locator('#geo-map').scroll_into_view_if_needed()
    page.screenshot(path=str(destino/'mobile-mapa.png'))
    for largura in [320, 768, 1024]:
        page.set_viewport_size({'width': largura, 'height': 900})
        page.locator('#table-link').click()
        page.wait_for_selector('#table-screen', state='visible')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), largura
    assert not errors, errors
    evidencia = {'status': 'APROVADO', 'navegador': browser.version, 'larguras_px': [320, 390, 768, 1024, 1440], 'erros_javascript': errors, 'fluxos': ['fontes locais', '891 pontos', 'filtros', 'ordenacao', 'selecao', 'ficha pelo mapa', 'foco no bairro', 'retorno a cidade', 'pontos e calor', 'sem rolagem horizontal']}
    (destino / 'evidencia.json').write_text(json.dumps(evidencia, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(evidencia, ensure_ascii=False))
    browser.close()
servidor.shutdown()
servidor.server_close()
