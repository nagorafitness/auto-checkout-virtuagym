import json
from playwright.sync_api import sync_playwright

JS_POST = """
async () => {
    const r = await fetch('/wp-json/nagora-kit/v1/status', {
        method: 'POST',
        headers: {'X-Nagora-Token': 'token-de-prueba', 'Content-Type': 'application/json'},
        body: '{}'
    });
    return {status: r.status, texto: (await r.text()).slice(0, 300)};
}
"""

with sync_playwright() as p:
    navegador = p.chromium.launch(channel="chrome", args=["--no-sandbox"])
    pagina = navegador.new_page()
    r = pagina.goto("https://nagorafitness.com/", wait_until="domcontentloaded", timeout=60000)
    print("status inicial:", r.status if r else "?")
    pagina.wait_for_timeout(8000)
    html = pagina.content()
    print("titulo:", pagina.title()[:120])
    print("longitud html:", len(html))
    baja = html.lower()
    print("reto presente:", ("verifying" in baja) or ("challenge" in baja) or ("request being verified" in baja))
    print("--- POST al kit desde el navegador (token de prueba):")
    res = pagina.evaluate(JS_POST)
    print(json.dumps(res, ensure_ascii=False))
    navegador.close()
