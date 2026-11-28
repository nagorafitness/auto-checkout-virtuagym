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

def es_reto(html):
    b = html.lower()
    return ('one moment' in b) or ('verifying' in b) or ('challenge') in b or ('npcr' in b) or ('imunify' in b)

with sync_playwright() as p:
    nav = p.chromium.launch(channel="chrome", args=["--no-sandbox"])
    ctx = nav.new_context(user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36")
    pag = ctx.new_page()
    r = pag.goto("https://nagorafitness.com/", wait_until="domcontentloaded", timeout=60000)
    print("status inicial:", r.status if r else "?")
    for i in range(12):
        pag.wait_for_timeout(5000)
        html = pag.content()
        print(f"[{i*5+5}s] titulo={pag.title()[:60]!r} len={len(html)} reto={es_reto(html)} cookies={len(ctx.cookies())}")
        if not es_reto(html):
            break
    print("--- recarga manual:")
    pag.reload(wait_until="domcontentloaded", timeout=60000)
    pag.wait_for_timeout(6000)
    html = pag.content()
    print("titulo:", pag.title()[:80], "len:", len(html), "reto:", es_reto(html))
    print("--- POST al kit desde el navegador (token de prueba):")
    try:
        print(json.dumps(pag.evaluate(JS_POST), ensure_ascii=False))
    except Exception as e:
        print("error evaluate:", str(e)[:200])
    print("--- GET a una ruta REST:")
    try:
        res = pag.evaluate("async () => { const r = await fetch('/wp-json/nagora-kit/v1/status'); return {s: r.status, t: (await r.text()).slice(0,200)}; }")
        print(json.dumps(res, ensure_ascii=False))
    except Exception as e:
        print("error:", str(e)[:200])
    nav.close()
