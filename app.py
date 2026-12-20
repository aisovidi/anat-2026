import os, json, html
from collections import defaultdict
from flask import Flask, jsonify, request, render_template_string
from werkzeug.middleware.proxy_fix import ProxyFix

app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)
DATA_PATH = os.environ.get('ANAT_REGISTRY_PATH', '/etc/secrets/registry.json')

PAGE = '''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ANAT-2026 | Verificación</title>
<style>:root{--navy:#173b45;--pink:#ef7180;--cream:#fff8f5;--gold:#d7b56d}*{box-sizing:border-box}body{margin:0;background:var(--cream);font-family:Arial,sans-serif;color:#263c3c}header{background:linear-gradient(125deg,var(--navy),#245a58);color:#fff;padding:34px 20px;border-bottom:6px solid var(--pink)}.wrap{max-width:850px;margin:auto}header small{color:#ffe2df;letter-spacing:1px;font-weight:bold}h1{font-size:clamp(26px,5vw,40px);margin:15px 0 8px}main{max-width:850px;margin:32px auto;padding:0 16px}.card{background:white;border:1px solid #eadbd4;border-radius:18px;padding:24px;box-shadow:0 12px 35px #4c25300d}p{color:#657775;line-height:1.5}form{display:flex;gap:10px;margin-top:20px}input{flex:1;min-width:0;padding:14px;border:1px solid #ddc9c2;border-radius:10px;font-size:16px}button{background:var(--pink);color:white;border:0;border-radius:10px;padding:14px 22px;font-weight:bold;cursor:pointer}.result{margin-top:22px;border:1px solid #eadbd4;border-left:5px solid #25845c;border-radius:12px;padding:18px}.field{padding:12px 0;border-bottom:1px solid #eee}.field:last-child{border:0}.label{display:block;font-size:11px;letter-spacing:1px;color:#78817f;font-weight:bold;margin-bottom:6px}.value{font-weight:600}.status{color:#18734c;font-weight:bold}.cats{margin:8px 0 0;padding-left:22px;line-height:1.8}.error{border-left-color:#c14b61}.meta{margin-top:20px;background:#fff3f0;border-radius:12px;padding:14px;color:#596967}@media(max-width:560px){form{flex-direction:column}}</style></head><body>
<header><div class="wrap"><small>UNIVERSIDAD AUTÓNOMA TOMÁS FRÍAS · FACULTAD DE MEDICINA</small><h1>IV CONGRESO NACIONAL DE ANATOMÍA</h1>ANAT-2026 · Anatomía Humana Deportiva · Potosí, Bolivia</div></header>
<main><section class="card"><b>SISTEMA DE VERIFICACIÓN</b><h2>Autenticidad de certificados</h2><p>Introduce el código único del participante o escanea el QR individual de un certificado.</p><form action="/consulta" method="get"><input name="codigo" placeholder="ANAT-2026-0001" required><button>Consultar</button></form>
<div id="result">{{ result|safe }}</div><div class="meta">22 al 24 de octubre de 2026 · 35 horas académicas</div></section></main></body></html>'''


def load_records():
    with open(DATA_PATH, encoding='utf-8') as f:
        data = json.load(f)
    if isinstance(data, dict):
        records = data.get('records', data.get('certificates', []))
    elif isinstance(data, list):
        records = data
    else:
        records = []
    if not isinstance(records, list):
        raise ValueError('El JSON debe contener una lista "records".')
    return [r for r in records if isinstance(r, dict)]


def norm(s):
    return str(s or '').strip().casefold()


def is_valid(r):
    # Los registros pendientes se consideran emitidos por instrucción expresa de la organización.
    status = norm(r.get('status', r.get('estado', '')))
    if status == 'pendiente':
        return True
    return status in ('emitido correctamente', 'emitido', 'válido', 'valido')


def categories_for(records, participant_code):
    cats = []
    for r in records:
        if str(r.get('participant_code', r.get('codigo', ''))).strip() == participant_code and is_valid(r):
            cat = str(r.get('category', r.get('categoria', ''))).strip()
            if cat and cat not in cats:
                cats.append(cat)
    return cats


def participant_result(records, code):
    matches = [r for r in records if str(r.get('participant_code', r.get('codigo', ''))).strip() == code and is_valid(r)]
    if not matches:
        return None
    name = str(matches[0].get('full_name', matches[0].get('nombre', ''))).strip()
    cats = categories_for(records, code)
    return {'nombre': name, 'codigo': code, 'categorias': cats,
            'estado': 'Certificado registrado en la base oficial.'}


def render_result(data=None, error=None, status=200):
    if error:
        body = f'<div class="result error"><b>{html.escape(error)}</b></div>'
    elif data:
        cats = ''.join(f'<li>{html.escape(c)}</li>' for c in data['categorias'])
        body = ('<div class="result">'
                f'<div class="field"><span class="label">NOMBRE DEL TITULAR</span><div class="value">{html.escape(data["nombre"])}</div></div>'
                f'<div class="field"><span class="label">CÓDIGO ÚNICO</span><div class="value">{html.escape(data["codigo"])}</div></div>'
                f'<div class="field"><span class="label">CATEGORÍAS DE PARTICIPACIÓN</span><ul class="cats">{cats}</ul></div>'
                f'<div class="field"><span class="label">ESTADO DE AUTENTICIDAD</span><div class="status">{html.escape(data["estado"])}</div></div></div>')
    else:
        body = ''
    return render_template_string(PAGE, result=body), status


@app.get('/')
def home():
    return render_template_string(PAGE, result='')

@app.get('/health')
def health():
    try:
        records = load_records()
        return jsonify(status='ok', service='ANAT-2026', registry_loaded=True, registry_records=len(records))
    except Exception as e:
        return jsonify(status='error', service='ANAT-2026', registry_loaded=False, error=str(e)), 500

@app.get('/consulta')
def consulta():
    code = (request.args.get('codigo') or '').strip()
    if not code or len(code) > 100:
        return render_result(error='CÓDIGO NO ENCONTRADO', status=400)
    try:
        records = load_records()
    except Exception:
        return render_result(error='BASE DE DATOS NO DISPONIBLE. CONTACTE AL ADMINISTRADOR.', status=503)
    data = participant_result(records, code)
    if not data:
        return render_result(error='CÓDIGO NO ENCONTRADO', status=404)
    return render_result(data=data)

@app.get('/verificar/<token>')
def verificar_qr(token):
    try:
        records = load_records()
    except Exception:
        return render_result(error='BASE DE DATOS NO DISPONIBLE. CONTACTE AL ADMINISTRADOR.', status=503)
    cert = next((r for r in records if str(r.get('token', '')).strip() == token), None)
    if not cert or not is_valid(cert):
        return render_result(error='CÓDIGO NO ENCONTRADO O CERTIFICADO NO VÁLIDO', status=404)
    code = str(cert.get('participant_code', cert.get('codigo', ''))).strip()
    data = participant_result(records, code)
    if not data:
        return render_result(error='CÓDIGO NO ENCONTRADO', status=404)
    # En QR se informa solo la categoría de ESE certificado; consulta manual agrupa todas.
    data['categorias'] = [str(cert.get('category', cert.get('categoria', ''))).strip()]
    return render_result(data=data)

@app.get('/api/verificar')
def api_verificar():
    code = (request.args.get('codigo') or '').strip()
    try:
        records = load_records()
    except Exception as e:
        return jsonify(resultado='BASE_DE_DATOS_NO_DISPONIBLE'), 503
    data = participant_result(records, code)
    if not data:
        return jsonify(resultado='CODIGO_NO_ENCONTRADO'), 404
    return jsonify(resultado='CERTIFICADO_REGISTRADO', nombre=data['nombre'], codigo=data['codigo'], categorias=data['categorias'], estado=data['estado'] )

@app.get('/api/verificar/<token>')
def api_verificar_qr(token):
    try:
        records = load_records()
    except Exception:
        return jsonify(resultado='BASE_DE_DATOS_NO_DISPONIBLE'), 503
    cert = next((r for r in records if str(r.get('token', '')).strip() == token), None)
    if not cert or not is_valid(cert):
        return jsonify(resultado='CODIGO_NO_ENCONTRADO'), 404
    code = str(cert.get('participant_code', cert.get('codigo', ''))).strip()
    return jsonify(resultado='CERTIFICADO_REGISTRADO', nombre=cert.get('full_name', ''), codigo=code,
                   categoria=cert.get('category', ''), estado='Certificado registrado en la base oficial.')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))

        if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
    if x.get("status") != "EMITIDO CORRECTAMENTE":
        return jsonify(resultado="CERTIFICADO_NO_VALIDO"), 410
    return jsonify(resultado="CERTIFICADO_REGISTRADO", certificado=public_view(x))
