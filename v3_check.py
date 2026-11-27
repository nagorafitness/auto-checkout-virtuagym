import json, os, sys, urllib.request, urllib.parse, urllib.error

CLUB = os.environ.get("CLUB_ID") or "90508"
CID = os.environ.get("OAUTH_CLIENT_ID") or ""
CSEC = os.environ.get("OAUTH_CLIENT_SECRET") or ""
TOKEN_URL = "https://iam.services.virtuagym.com/auth/realms/virtuagym/protocol/openid-connect/token"
LEADS = "https://gateway.services.virtuagym.com/v3/clubs/%s/leads" % CLUB

def post_form(url, data, headers):
    body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:
        return 0, "ERROR %s" % e

def get_json(url, token):
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + token, "Content-Type": "application/json", "x-represent-club-id": CLUB})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:
        return 0, "ERROR %s" % e

print("== 1) Token ==")
print("   client_id presente:", bool(CID), "| client_secret presente:", bool(CSEC))
status, body = post_form(TOKEN_URL, {"client_id": CID, "client_secret": CSEC, "grant_type": "client_credentials"},
                          {"Content-Type": "application/x-www-form-urlencoded", "x-represent-club-id": CLUB})
print("   http:", status)
tok = ""
try:
    j = json.loads(body)
    tok = j.get("access_token") or ""
    print("   access_token obtenido:", bool(tok), "| expires_in:", j.get("expires_in"), "| tipo:", j.get("token_type"))
    if not tok:
        print("   claves:", list(j.keys()), "| mensaje:", str(j.get("error") or j.get("error_description") or "")[:120])
except Exception:
    print("   respuesta (recortada):", body[:200])
if not tok:
    sys.exit(0)

print("== 2) Lista de leads ==")
status, body = get_json(LEADS, tok)
print("   http:", status, "| bytes:", len(body))
try:
    j = json.loads(body)
except Exception:
    print("   no es JSON:", body[:300]); sys.exit(0)
print("   claves de nivel 1:", list(j.keys()) if isinstance(j, dict) else type(j))
data = j.get("data") if isinstance(j, dict) else j
items = None
if isinstance(data, dict):
    print("   claves de data:", list(data.keys()))
    for k in ("leads", "items", "results", "rows"):
        if isinstance(data.get(k), list):
            items = data[k]; print("   lista en data.%s" % k); break
elif isinstance(data, list):
    items = data; print("   data es una lista")
if items is None and isinstance(j, dict):
    for k in ("leads", "items", "results"):
        if isinstance(j.get(k), list):
            items = j[k]; print("   lista en raiz.%s" % k); break
items = items or []
print("   numero de leads devueltos:", len(items))
if items and isinstance(items[0], dict):
    print("   campos del lead:", sorted(items[0].keys()))
    p = items[0]
    print("   metadatos (no personales): status_id=%s deleted=%s source=%s lead_since=%s" % (
        p.get("status_id"), p.get("deleted"), p.get("source"), p.get("lead_since")))
    print("   tipos:", {k: type(v).__name__ for k, v in list(p.items())[:12]})

print("== 3) Filtro por email ==")
status2, body2 = get_json(LEADS + "?email=correo.que.no.existe@example.invalid", tok)
try:
    j2 = json.loads(body2)
    d2 = j2.get("data") if isinstance(j2, dict) else j2
    n2 = len(d2) if isinstance(d2, list) else "?"
    if isinstance(d2, dict):
        for k in ("leads", "items", "results", "rows"):
            if isinstance(d2.get(k), list): n2 = len(d2[k]); break
    print("   http:", status2, "| leads devueltos con email inexistente:", n2)
except Exception:
    print("   http:", status2, "| respuesta:", body2[:150])
print("== fin ==")
