import os
from flask import Flask, jsonify, request, render_template_string
from werkzeug.middleware.proxy_fix import ProxyFix

app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)

HOME = """<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ANAT-2026 | Verificación</title>
<style>
:root{--navy:#173b45;--pink:#f26b78;--pink2:#d94e64;--cream:#fff8f5;--gold:#f2c66d}
*{box-sizing:border-box}body{margin:0;background:var(--cream);color:#263c3c;font-family:Arial,sans-serif}
header{background:linear-gradient(125deg,var(--navy),#245a58);color:#fff;padding:32px 20px;border-bottom:6px solid var(--pink)}
.wrap{max-width:850px;margin:auto;padding:0 18px}.brand{font-size:12px;letter-spacing:1.5px;color:#ffe2df;font-weight:bold}
h1{font-size:clamp(27px,5vw,42px);margin:14px 0}.sub{color:#f7e8df}
main{padding:32px 0}.card{background:white;border:1px solid #f1dcd8;border-radius:18px;padding:24px;box-shadow:0 12px 35px #4c25300d}
.pill{display:inline-block;background:#ffe2df;color:#b53c55;border-radius:30px;padding:7px 12px;font-size:11px;font-weight:bold;letter-spacing:1px}
p{line-height:1.6;color:#70817b}form{display:flex;gap:10px;margin-top:20px}
input{flex:1;min-width:0;padding:14px;border:1px solid #e5c9c6;border-radius:10px;font-size:16px}
button{background:var(--pink2);color:white;border:0;border-radius:10px;padding:14px 20px;font-weight:bold}
.notice{background:#fff4f1;border:1px solid #f5dfdb;padding:14px;border-radius:12px;margin-top:18px}
@media(max-width:600px){form{flex-direction:column}}
</style></head><body>
<header><div class="wrap"><div class="brand">UNIVERSIDAD AUTÓNOMA TOMÁS FRÍAS · FACULTAD DE MEDICINA</div>
<h1>IV CONGRESO NACIONAL<br>DE ANATOMÍA</h1><div class="sub">ANAT-2026 · Anatomía Humana Deportiva · Potosí, Bolivia</div></div></header>
<main class="wrap"><section class="card"><span class="pill">SISTEMA DE VERIFICACIÓN</span>
<h2>Autenticidad de certificados</h2><p>Portal de verificación del IV Congreso Nacional de Anatomía. La consulta se habilitará cuando la base oficial sea cargada con autorización institucional.</p>
<form action="/api/verificar" method="get"><input name="codigo" placeholder="Código de verificación" required><button type="submit">Consultar</button></form>
<div class="notice"><b>22–24 de octubre de 2026</b><br>35 horas académicas · UATF · Potosí</div></section></main></body></html>"""

@app.get("/")
def home():
    return render_template_string(HOME)

@app.get("/health")
def health():
    return jsonify({"status": "ok", "service": "ANAT-2026 verification API", "database": "not_connected"})

@app.get("/api/verificar")
def verify():
    code = (request.args.get("codigo") or "").strip()
    if not code or len(code) > 120:
        return jsonify({"resultado": "CODIGO_NO_ENCONTRADO", "mensaje": "Código no encontrado"}), 400
    # Deliberately no participant data is loaded into this public staging service.
    return jsonify({
        "resultado": "BASE_OFICIAL_NO_CONECTADA",
        "mensaje": "La verificación oficial todavía no está habilitada.",
        "codigo_consultado": code
    }), 503

@app.errorhandler(404)
def not_found(_):
    return jsonify({"error": "No encontrado"}), 404

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
