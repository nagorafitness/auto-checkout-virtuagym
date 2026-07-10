#!/usr/bin/env python3
"""
VIRTUAGYM AUTO CHECKOUT v4 — DEFINITIVO
Funciona desde cualquier ordenador, sin Safari, sin 2FA.
Usa OAuth2 token → cookie de sesión → checkout automático.
"""

import requests
import json
import time
import sys
from datetime import datetime, timezone

# ============================================================
# CONFIGURACIÓN
# ============================================================
import os

CLUB_ID = os.environ.get('CLUB_ID')
API_KEY = os.environ.get('API_KEY')
CLUB_SECRET = os.environ.get('CLUB_SECRET')
OAUTH_CLIENT_ID = os.environ.get('OAUTH_CLIENT_ID')
OAUTH_CLIENT_SECRET = os.environ.get('OAUTH_CLIENT_SECRET')
UMBRAL_MINUTOS = int(os.environ.get('UMBRAL_MINUTOS', '75'))

# Verificar que las credenciales están configuradas
if not all([CLUB_ID, API_KEY, CLUB_SECRET, OAUTH_CLIENT_ID, OAUTH_CLIENT_SECRET]):
    print('[ERROR] Faltan credenciales. Configúralas como variables de entorno o secrets de GitHub.')
    sys.exit(1)
DRY_RUN = '--dry-run' in sys.argv

# ============================================================
# SESIÓN PERSISTENTE (guarda cookies automáticamente)
# ============================================================
session = requests.Session()
session.headers.update({
    'User-Agent': 'Mozilla/5.0 (compatible; AutoCheckout/1.0)',
})

def log(msg, tipo='INFO'):
    ts = datetime.now().strftime('%H:%M:%S')
    print(f'[{ts}] {msg}')

# ============================================================
# FASE 1: OBTENER TOKEN OAUTH2 Y COOKIE DE SESIÓN
# ============================================================
log('🔑 Fase 1: Obteniendo token OAuth2...')

try:
    resp = requests.post(
        'https://iam.services.virtuagym.com/auth/realms/virtuagym/protocol/openid-connect/token',
        data={
            'client_id': OAUTH_CLIENT_ID,
            'client_secret': OAUTH_CLIENT_SECRET,
            'grant_type': 'client_credentials'
        },
        timeout=10
    )
    resp.raise_for_status()
    token_data = resp.json()
    access_token = token_data.get('access_token', '')
    log(f'  ✅ Token OAuth2 obtenido ({len(access_token)} chars)')
except Exception as e:
    log(f'  ❌ Error obteniendo token: {e}', 'ERROR')
    sys.exit(1)

# ============================================================
# FASE 2: OBTENER COOKIE DE SESIÓN
# ============================================================
log('🍪 Fase 2: Obteniendo cookie de sesión...')

try:
    resp = session.get(
        f'https://nagorafitness.virtuagym.com/signin/token?access_token={access_token}',
        timeout=10
    )
    
    # Extraer cookies de la respuesta
    virtuagym_sid = ''
    for cookie in session.cookies:
        if cookie.name == 'virtuagym_sid':
            virtuagym_sid = cookie.value
            break
    
    if virtuagym_sid:
        log(f'  ✅ Cookie de sesión obtenida: {virtuagym_sid[:20]}...')
    else:
        log(f'  ❌ No se pudo obtener cookie de sesión', 'ERROR')
        log(f'  Respuesta: {resp.text[:200]}')
        sys.exit(1)
except Exception as e:
    log(f'  ❌ Error obteniendo cookie: {e}', 'ERROR')
    sys.exit(1)

# ============================================================
# FASE 3: OBTENER VISITAS ACTIVAS
# ============================================================
log(f'📋 Fase 3: Buscando visitas activas (> {UMBRAL_MINUTOS} min)...')

try:
    resp = requests.get(
        f'https://api.virtuagym.com/api/v1/club/{CLUB_ID}/visits',
        params={
            'api_key': API_KEY,
            'club_secret': CLUB_SECRET,
            'page': 1,
            'limit': 500
        },
        timeout=10
    )
    resp.raise_for_status()
    data = resp.json()
except Exception as e:
    log(f'  ❌ Error obteniendo visitas: {e}', 'ERROR')
    sys.exit(1)

visits = data.get('result', [])
ahora = int(time.time() * 1000)  # timestamp en milisegundos
umbral_ms = UMBRAL_MINUTOS * 60 * 1000

activas = []
for v in visits:
    checkin_ts = v.get('check_in_timestamp')
    if not checkin_ts or checkin_ts == 0:
        continue
    
    # Verificar que no tenga checkout
    checkout_ts = v.get('check_out_timestamp')
    if checkout_ts and checkout_ts != 0:
        continue
    
    duracion_ms = ahora - checkin_ts
    duracion_min = duracion_ms / (60 * 1000)
    
    if duracion_min >= UMBRAL_MINUTOS:
        activas.append({
            'visit_id': v.get('id'),
            'member_id': v.get('member_id'),
            'duracion_min': round(duracion_min, 1),
            'checkin_date': datetime.fromtimestamp(checkin_ts / 1000, tz=timezone.utc).strftime('%Y-%m-%d %H:%M')
        })

log(f'  📊 Total visitas activas: {len(visits)}')
log(f'  🎯 Visitas con >{UMBRAL_MINUTOS}min: {len(activas)}')

if not activas:
    log('  ✅ No hay visitas pendientes de cerrar.')
    sys.exit(0)

# Mostrar las primeras 10
log(f'  📝 Primeras visitas a cerrar:')
for v in activas[:10]:
    log(f'    • Visit #{v["visit_id"]} | Member #{v["member_id"]} | {v["duracion_min"]} min | Desde: {v["checkin_date"]}')
if len(activas) > 10:
    log(f'    ... y {len(activas) - 10} más')

# ============================================================
# FASE 4: EJECUTAR CHECKOUT
# ============================================================
if DRY_RUN:
    log(f'\n🧪 DRY RUN - No se ejecutaron cambios.')
    log(f'   {len(activas)} visitas serían cerradas.')
    sys.exit(0)

log(f'\n🔄 Fase 4: Cerrando {len(activas)} visitas...')

exitos = 0
fallos = 0
saltados = 0

for i, v in enumerate(activas, 1):
    visit_id = v['visit_id']
    
    try:
        resp = session.post(
            'https://nagorafitness.virtuagym.com/visitorsregistration',
            data={
                'visit_action': 'check-out',
                'id': visit_id
            },
            headers={
                'X-Requested-With': 'XMLHttpRequest',
                'Content-Type': 'application/x-www-form-urlencoded'
            },
            timeout=10
        )
        
        # Intentar parsear la respuesta como JSON
        try:
            result = resp.json()
            if isinstance(result, list) and len(result) > 0:
                checkout_time = result[0].get('CHECKOUT', '')
                if checkout_time:
                    log(f'  [{i}/{len(activas)}] ✅ Visit #{visit_id} cerrado a las {checkout_time}')
                    exitos += 1
                else:
                    log(f'  [{i}/{len(activas)}] ⚠️ Visit #{visit_id}: respuesta vacía (CHECKOUT="")')
                    saltados += 1
            else:
                log(f'  [{i}/{len(activas)}] ⚠️ Visit #{visit_id}: respuesta inesperada: {resp.text[:100]}')
                saltados += 1
        except:
            # No es JSON - puede ser HTML (sesión no válida) o error
            if 'DOCTYPE' in resp.text[:100]:
                log(f'  [{i}/{len(activas)}] ❌ Visit #{visit_id}: sesión expirada (HTML response)')
                fallos += 1
                # Reintentar obtener cookie
                log(f'     🔑 Reobteniendo cookie de sesión...')
                try:
                    r = session.get(
                        f'https://nagorafitness.virtuagym.com/signin/token?access_token={access_token}',
                        timeout=10
                    )
                    log(f'     ✅ Cookie renovada')
                except:
                    log(f'     ❌ No se pudo renovar cookie')
                    break
            else:
                log(f'  [{i}/{len(activas)}] ❌ Visit #{visit_id}: error: {resp.text[:100]}')
                fallos += 1
    except Exception as e:
        log(f'  [{i}/{len(activas)}] ❌ Visit #{visit_id}: {e}', 'ERROR')
        fallos += 1
    
    # Pequeña pausa para no saturar
    time.sleep(0.5)

# ============================================================
# REPORTE FINAL
# ============================================================
log(f'\n{"="*50}')
log(f'📊 REPORTE FINAL')
log(f'{"="*50}')
log(f'   Visitantes con >{UMBRAL_MINUTOS}min: {len(activas)}')
log(f'   ✅ Checkouts exitosos:         {exitos}')
log(f'   ⚠️  Sin cambios (ya ok):       {saltados}')
log(f'   ❌ Fallos:                     {fallos}')
log(f'{"="*50}')

if exitos > 0:
    log(f'🎉 {exitos} visitas cerradas automáticamente.')
