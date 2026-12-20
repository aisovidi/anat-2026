import os, json, html
from flask import Flask, jsonify, request, render_template_string
from werkzeug.middleware.proxy_fix import ProxyFix

app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)

DATA_PATH = os.environ.get(
    "ANAT_REGISTRY_PATH",
    os.path.join(os.path.dirname(__file__), "private", "registry.json")
)
HOME = """<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ANAT-2026 | Verificación</title>
<style>
:root{--navy:#173b45;--pink:#ef7180;--cream:#fff8f5;--gold:#d7b56d}
*{box-sizing:border-box}body{margin:0;background:var(--cream);font-family:Arial,sans-serif;color:#263c3c}
header{background:linear-gradient(125deg,var(--navy),#245a58);color:white;padding:34px 20px;border-bottom:6px solid var(--pink)}
.wrap{max-width:900px;margin:auto}.brand{font-size:12px;letter-spacing:1.5px;color:#ffe2df;font-weight:bold}
h1{font-size:clamp(28px,5vw,42px);margin:16px 0 8px}main{max-width:850px;margin:35px auto;padding:0 18px}
.card{background:white;border:1px solid #eadbd4;border-radius:18px;padding:25px;box-shadow:0 12px 35px #4c25300d}
p{line-height:1.6;color:#657775}form{display:flex;gap:10px;margin-top:22px}
input{flex:1;min-width:0;padding:14px;border:1px solid #ddc9c2;border-radius:10px;font-size:16px}
button{background:var(--pink);color:white;border:0;border-radius:10px;padding:14px 20px;font-weight:bold;cursor:pointer}
.meta{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:20px}
.meta div{background:#fff3f0;padding:15px;border-radius:12px}
.result{margin-top:22px;border:1px solid #eadbd4;border-left:5px solid #25845c;border-radius:12px;padding:18px;background:#fff}
.result h2{font-size:18px;margin:0 0 12px}.field{padding:10px 0;border-bottom:1px solid #eee}.field:last-child{border:0}
.label{display:block;font-size:11px;letter-spacing:1px;color:#78817f;font-weight:bold;margin-bottom:5px}
.valid{color:#18734c;font-weight:bold}.invalid{border-left-color:#c14b61}
footer{text-align:center;color:#8a9290;font-size:12px;padding:24px}
@media(max-width:600px){form{flex-direction:column}.meta{grid-template-columns:1fr}}
</style></head><body>
<header><div class="wrap"><div class="brand">UNIVERSIDAD AUTÓNOMA TOMÁS FRÍAS · FACULTAD DE MEDICINA</div>
<h1>IV CONGRESO NACIONAL DE ANATOMÍA</h1>ANAT-2026 · Anatomía Humana Deportiva · Potosí, Bolivia</div></header>
<main><section class="card"><div class="brand" style="color:#b64e65">SISTEMA DE VERIFICACIÓN</div>
<h2>Autenticidad de certificados</h2><p>Introduce el código único o escanea el QR del certificado.</p>
<form action="/consulta" method="get"><input name="codigo" placeholder="ANAT-2026-0001" required><button>Consultar</button></form>
<div id="result"></div><div class="meta"><div><b>22–24 de octubre de 2026</b><br>Fecha del congreso</div>
<div><b>35 horas académicas</b><br>Carga horaria</div><div><b>UATF · Potosí</b><br>Institución organizadora</div></div>
</section></main><footer>ANAT-2026 · Universidad Autónoma Tomás Frías · Verificación de certificados</footer>
</body></html>"""

def load_registry():
    try:
        with open(DATA_PATH, encoding="utf-8") as f:
            data = json.load(f)
        return data.get("records", []) if isinstance(data, dict) else data
    except (OSError, ValueError, TypeError):
        return []

def public_view(x):
    # Only the approved public fields plus category-count summary requested by the organizer.
    return {
        "nombre": x.get("full_name", ""),
        "categoria": x.get("category", ""),
        "codigo": x.get("participant_code", ""),
        "estado": "Certificado registrado en la base oficial.",
        "categorias_participadas": x.get("categories_count", 1)
    }

def result_page(title, message, records=None, status=200):
    records = records or []
    parts = []
    for x in records:
        v = public_view(x)
        parts.append(
            '<div class="result"><h2 class="valid">CERTIFICADO REGISTRADO EN LA BASE OFICIAL</h2>'
            f'<div class="field"><span class="label">NOMBRE DEL TITULAR</span>{html.escape(v["nombre"])}</div>'
            f'<div class="field"><span class="label">CATEGORÍA</span>{html.escape(v["categoria"])}</div>'
            f'<div class="field"><span class="label">CÓDIGO ÚNICO</span>{html.escape(v["codigo"])}</div>'
            f'<div class="field"><span class="label">ESTADO DE AUTENTICIDAD</span>{html.escape(v["estado"])}</div>'
            f'<div class="field"><span class="label">PARTICIPACIÓN TOTAL</span>{v["categorias_participadas"]} categorías</div></div>'
        )
    body = "".join(parts) if parts else f'<div class="result invalid"><h2>{html.escape(title)}</h2><p>{html.escape(message)}</p></div>'
    page = HOME.replace('<div id="result"></div>', body)
    return page, status

@app.get("/")
def home():
    return HOME

@app.get("/health")
def health():
    records = load_registry()
    return jsonify(status="ok", service="ANAT-2026",
                   registry_loaded=bool(records), registry_records=len(records))

@app.get("/verificar/<token>")
def verify_token(token):
    records = load_registry()
    x = next((r for r in records if r.get("token") == token), None)
    if not x:
        return result_page("CÓDIGO NO ENCONTRADO", "No existe un certificado registrado con ese QR.", status=404)
    if x.get("status") != "EMITIDO CORRECTAMENTE":
        return result_page("CERTIFICADO NO VÁLIDO", "El certificado no está habilitado para verificación.", status=410)
    return result_page("CERTIFICADO REGISTRADO", "", [x])

@app.get("/consulta")
def consulta():
    code = (request.args.get("codigo") or "").strip()
    if not code or len(code) > 100:
        return result_page("CÓDIGO NO ENCONTRADO", "Introduce un código válido.", status=400)
    records = load_registry()
    matches = [r for r in records if r.get("participant_code") == code and r.get("status") == "EMITIDO CORRECTAMENTE"]
    if not matches:
        return result_page("CÓDIGO NO ENCONTRADO", "No existe un certificado registrado con ese código.", status=404)
    # One entry per category; show all authorized categories for this participant.
    return result_page("CERTIFICADOS REGISTRADOS", "", matches)

@app.get("/api/verificar")
def api_verificar():
    code = (request.args.get("codigo") or "").strip()
    if not code or len(code) > 100:
        return jsonify(resultado="CODIGO_NO_ENCONTRADO"), 400
    matches = [r for r in load_registry()
               if r.get("participant_code") == code and r.get("status") == "EMITIDO CORRECTAMENTE"]
    if not matches:
        return jsonify(resultado="CODIGO_NO_ENCONTRADO"), 404
    return jsonify(resultado="CERTIFICADO_REGISTRADO", certificados=[public_view(r) for r in matches])

@app.get("/api/verificar/<token>")
def api_verificar_token(token):
    x = next((r for r in load_registry() if r.get("token") == token), None)
    if not x:
        return jsonify(resultado="CODIGO_NO_ENCONTRADO"), 404
    if x.get("status") != "EMITIDO CORRECTAMENTE":
        return jsonify(resultado="CERTIFICADO_NO_VALIDO"), 410
    return jsonify(resultado="CERTIFICADO_REGISTRADO", certificado=public_view(x))
