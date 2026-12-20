import os, json
from flask import Flask, jsonify, request, render_template_string
from werkzeug.middleware.proxy_fix import ProxyFix
app=Flask(__name__); app.wsgi_app=ProxyFix(app.wsgi_app,x_for=1,x_proto=1)
DATA_PATH=os.environ.get("ANAT_REGISTRY_PATH","/opt/render/project/src/private/registry.json")
HOME="""<!doctype html><html lang=es><meta charset=utf-8><meta name=viewport content=width=device-width,initial-scale=1><title>ANAT-2026 | Verificación</title><style>:root{--navy:#173b45;--pink:#f26b78;--cream:#fff8f5;--gold:#d7b56d}*{box-sizing:border-box}body{margin:0;background:var(--cream);font-family:Arial;color:#263c3c}header{background:linear-gradient(125deg,var(--navy),#245a58);color:white;padding:34px 20px;border-bottom:6px solid var(--pink)}main{max-width:850px;margin:35px auto;padding:0 18px}.card{background:white;border:1px solid #eadbd4;border-radius:18px;padding:25px;box-shadow:0 12px 35px #4c25300d}.brand{font-size:12px;letter-spacing:1.5px;color:#ffe2df;font-weight:bold}h1{font-size:clamp(28px,5vw,42px)}p{line-height:1.6;color:#657775}form{display:flex;gap:10px}input{flex:1;min-width:0;padding:14px;border:1px solid #ddc9c2;border-radius:10px;font-size:16px}button{background:var(--pink);color:white;border:0;border-radius:10px;padding:14px 20px;font-weight:bold}.meta{margin-top:20px;background:#fff3f0;padding:15px;border-radius:12px}@media(max-width:600px){form{flex-direction:column}}</style><header><div class=brand>UNIVERSIDAD AUTÓNOMA TOMÁS FRÍAS · FACULTAD DE MEDICINA</div><h1>IV CONGRESO NACIONAL DE ANATOMÍA</h1>ANAT-2026 · Anatomía Humana Deportiva · Potosí, Bolivia</header><main><section class=card><b>SISTEMA DE VERIFICACIÓN</b><h2>Autenticidad de certificados</h2><p>Introduce el código de verificación o escanea el QR del certificado.</p><form action=/api/verificar method=get><input name=codigo placeholder="Código ANAT-2026" required><button>Consultar</button></form><div class=meta>22–24 de octubre de 2026 · 35 horas académicas · UATF · Potosí</div></section></main></html>"""
def load_registry():
    try:
        with open(DATA_PATH,encoding="utf-8") as f: return json.load(f)
    except Exception: return []
@app.get("/")
def home(): return HOME
@app.get("/health")
def health(): return jsonify(status="ok",service="ANAT-2026",registry_loaded=bool(load_registry()))
@app.get("/verificar/<token>")
def verify_token(token):
    return verify_record(token=token)
@app.get("/api/verificar")
def verify_code():
    code=(request.args.get("codigo") or "").strip()
    if not code or len(code)>100: return jsonify(resultado="CODIGO_NO_ENCONTRADO"),400
    matches=[x for x in load_registry() if x.get("participant_code")==code and x.get("status")=="EMITIDO CORRECTAMENTE"]
    if not matches: return jsonify(resultado="CODIGO_NO_ENCONTRADO"),404
    # Code lookup can return only the issued certificates; no NO CORRESPONDE entries are stored.
    return jsonify(resultado="CONSULTA_CON_RESULTADOS",certificados=[public_view(x) for x in matches])
def public_view(x):
    return {"nombre":x["full_name"],"categoria":x["category"],"codigo":x["participant_code"],"estado":x["status"],"fecha":"22 al 24 de octubre de 2026","carga_horaria":"35 horas académicas"}
def verify_record(token):
    x=next((x for x in load_registry() if x.get("token")==token),None)
    if not x: return jsonify(resultado="CODIGO_NO_ENCONTRADO"),404
    if x.get("status")=="ANULADO" or x.get("status")=="EMITIDO CON ERROR": return jsonify(resultado="CERTIFICADO_ANULADO",codigo=x.get("participant_code")),410
    if x.get("status")!="EMITIDO CORRECTAMENTE": return jsonify(resultado="CERTIFICADO_PENDIENTE_DE_EMISION"),200
    return jsonify(resultado="CERTIFICADO_VALIDO",certificado=public_view(x))
