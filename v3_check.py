import hashlib, json, os, sys, urllib.request, urllib.parse, urllib.error

CLUB = os.environ.get("CLUB_ID") or "90508"
CID = os.environ.get("OAUTH_CLIENT_ID") or ""
CSEC = os.environ.get("OAUTH_CLIENT_SECRET") or ""
API_KEY = os.environ.get("API_KEY") or ""
CLUB_SECRET = os.environ.get("CLUB_SECRET") or ""
TOKEN_URL = "https://iam.services.virtuagym.com/auth/realms/virtuagym/protocol/openid-connect/token"

def h(s):
    return hashlib.sha256(s.encode()).hexdigest()[:10] if s else "-"

print("== Identificadores (sin mostrar valores) ==")
print("   CLUB_ID:", CLUB)
print("   client_id      len=%d sha=%s empieza_vg=%s" % (len(CID), h(CID), str(CID).startswith("vg-")))
print("   client_secret  len=%d sha=%s" % (len(CSEC), h(CSEC)))
print("   api_key        len=%d sha=%s" % (len(API_KEY), h(API_KEY)))
print("   club_secret    len=%d sha=%s" % (len(CLUB_SECRET), h(CLUB_SECRET)))
print("   client_id == api_key ?", CID == API_KEY and bool(CID))
print("   client_secret == club_secret ?", CSEC == CLUB_SECRET and bool(CSEC))

def post(url, data, headers):
    body = urllib.parse.urlencode(data).encode() if isinstance(data, dict) else data
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:
        return 0, "ERROR %s" % e

def get(url, headers):
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:
        return 0, "ERROR %s" % e

print("== Variantes del token ==")
variantes = [
    ("A: form + cabecera club", {"Content-Type": "application/x-www-form-urlencoded", "x-represent-club-id": CLUB},
     {"client_id": CID, "client_secret": CSEC, "grant_type": "client_credentials"}),
    ("B: form sin cabecera", {"Content-Type": "application/x-www-form-urlencoded"},
     {"client_id": CID, "client_secret": CSEC, "grant_type": "client_credentials"}),
    ("C: basic auth", {"Content-Type": "application/x-www-form-urlencoded", "x-represent-club-id": CLUB,
                        "Authorization": "Basic " + __import__("base64").b64encode((CID + ":" + CSEC).encode()).decode()},
     {"grant_type": "client_credentials"}),
]
for nombre, headers, data in variantes:
    st, body = post(TOKEN_URL, data, headers)
    try:
        j = json.loads(body)
        msg = j.get("error_description") or j.get("error") or ""
        ok = bool(j.get("access_token"))
    except Exception:
        msg = body[:120]; ok = False
    print("   %-26s http=%s token=%s %s" % (nombre, st, ok, str(msg)[:90]))

print("== La API v1 del club sigue viva? ==")
url = "https://api.virtuagym.com/api/v1/club/%s/membership/definition?api_key=%s&club_secret=%s" % (CLUB, urllib.parse.quote(API_KEY), urllib.parse.quote(CLUB_SECRET))
st, body = get(url, {"Accept": "application/json"})
print("   GET membership/definition -> http", st, "| bytes", len(body), "|", body[:110])
print("== fin ==")
