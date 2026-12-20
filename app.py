import json
import os
from flask import Flask, jsonify, request, render_template_string
from werkzeug.middleware.proxy_fix import ProxyFix

app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)

DATA_PATH = os.environ.get(
    "ANAT_REGISTRY_PATH",
    "/opt/render/project/src/private/registry.json"
)

PAGE = r"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ANAT-2026 | Verificación</title>
<style>
:root{--navy:#173b45;--pink:#f26b78;--cream:#fff8f5;--gold:#d7b56d;--ink:#263c3c}
*{box-sizing:border-box}
body{margin:0;background:var(--cream);font-family:Arial,sans-serif;color:var(--ink)}
header{background:linear-gradient(125deg,var(--navy),#245a58);color:white;padding:34px 20px;border-bottom:6px solid var(--pink)}
.wrap{max-width:900px;margin:auto}
.brand{font-size:12px;letter-spacing:1.5px;color:#ffe2df;font-weight:bold}
h1{font-size:clamp(27px,5vw,42px);margin:18px 0 8px}
.sub{color:#fff;margin:0}
main{max-width:900px;margin:34px auto;padding:0 18px}
.card{background:white;border:1px solid #eadbd4;border-radius:18px;padding:25px;box-shadow:0 12px 35px #4c25300d}
.pill{display:inline-block;background:#ffe2df;color:#a83e52;border-radius:30px;padding:9px 14px;font-size:12px;font-weight:bold;letter-spacing:1px}
h2{margin:16px 0 10px}
p{line-height:1.6;color:#657775}
form{display:flex;gap:10px;margin-top:20px}
input{flex:1;min-width:0;padding:14px;border:1px solid #ddc9c2;border-radius:10px;font-size:16px}
button{background:var(--pink);color:white;border:0;border-radius:10px;padding:14px 20px;font-weight:bold;cursor:pointer}
button:disabled{opacity:.6;cursor:wait}
.meta{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:20px}
.meta div{background:#fff3f0;padding:15px;border-radius:12px}
.meta b{display:block;margin-bottom:5px}
#results{margin-top:20px}
.result{border:1px solid #eadbd4;border-left:5px solid var(--gold);padding:16px;border-radius:12px;margin-top:12px;background:#fffdfc}
.result.valid{border-left-color:#26845b}
.result.pending{border-left-color:#d7a33c}
.result.invalid{border-left-color:#c54b58}
.status{font-weight:bold;margin-bottom:10px}
.row{margin:7px 0;color:#405554}
.notice{padding:14px;border-radius:10px;background:#fff3f0;color:#6a4a4a}
footer{text-align:center;color:#8a9692;font-size:13px;padding:20px}
@media(max-width:650px){form{flex-direction:column}.meta{grid-template-columns:1fr}}
</style>
</head>
<body>
<header><div class="wrap">
<div class="brand">UNIVERSIDAD AUTÓNOMA TOMÁS FRÍAS · FACULTAD DE MEDICINA</div>
<h1>IV CONGRESO NACIONAL DE ANATOMÍA</h1>
<p class="sub">ANAT-2026 · Anatomía Humana Deportiva · Potosí, Bolivia</p>
</div></header>
<main><section class="card">
<span class="pill">SISTEMA DE VERIFICACIÓN</span>
<h2>Autenticidad de certificados</h2>
<p>Introduce el código de verificación o accede mediante el código QR del certificado.</p>
<form id="lookup">
<input id="codigo" name="codigo" placeholder="Código de verificación" maxlength="100" required autocomplete="off">
<button id="submit" type="submit">Consultar</button>
</form>
<div id="results" aria-live="polite">
{% if initial_result %}
<div class="notice">Consulta del certificado QR:</div>
{% endif %}
</div>
<div class="meta">
<div><b>22–24 de octubre de 2026</b>Fecha del congreso</div>
<div><b>35 horas académicas</b>Carga horaria</div>
<div><b>UATF · Potosí</b>Institución organizadora</div>
</div>
</section></main>
<footer>ANAT-2026 · Universidad Autónoma Tomás Frías · Portal de verificación</footer>
<script>
const results = document.getElementById('results');
function safeText(value){return value == null ? '' : String(value);}
function showMessage(title, detail, kind='invalid'){
  results.replaceChildren();
  const box=document.createElement('div');
  box.className='result '+kind;
  const heading=document.createElement('div');
  heading.className='status'; heading.textContent=title;
  const body=document.createElement('div');
  body.className='row'; body.textContent=detail;
  box.append(heading,body); results.append(box);
}
function showCertificates(data){
  results.replaceChildren();
  const items=data.certificados || (data.certificado ? [data.certificado] : []);
  if(!items.length){
    const map={
      CODIGO_NO_ENCONTRADO:['CÓDIGO NO ENCONTRADO','No existe un certificado registrado con ese código.'],
      CERTIFICADO_PENDIENTE_DE_EMISION:['CERTIFICADO PENDIENTE DE EMISIÓN','El registro todavía no acredita una emisión válida.'],
      CERTIFICADO_ANULADO:['CERTIFICADO ANULADO','Este certificado no es válido.']
    };
    const m=map[data.resultado] || ['NO SE PUDO VERIFICAR','No fue posible confirmar la autenticidad.'];
    showMessage(m[0],m[1],data.resultado==='CERTIFICADO_PENDIENTE_DE_EMISION'?'pending':'invalid');
    return;
  }
  items.forEach(item=>{
    const box=document.createElement('div');
    box.className='result valid';
    const heading=document.createElement('div');
    heading.className='status'; heading.textContent='CERTIFICADO VÁLIDO';
    box.append(heading);
    [['Titular',item.nombre],['Categoría',item.categoria],['Código',item.codigo],['Estado',item.estado],['Fecha',item.fecha],['Carga horaria',item.carga_horaria]].forEach(pair=>{
      const line=document.createElement('div'); line.className='row';
      const strong=document.createElement('strong'); strong.textContent=pair[0]+': ';
      line.append(strong,document.createTextNode(safeText(pair[1]))); box.append(line);
    });
    results.append(box);
  });
}
document.getElementById('lookup').addEventListener('submit',async event=>{
  event.preventDefault();
  const code=document.getElementById('codigo').value.trim();
  const button=document.getElementById('submit');
  if(!code){showMessage('CÓDIGO NO ENCONTRADO','Introduce un código para consultar.');return;}
  button.disabled=true; button.textContent='Consultando…';
  try{
    const response=await fetch('/api/verificar?codigo='+encodeURIComponent(code),{headers:{'Accept':'application/json'}});
    const data=await response.json();
    showCertificates(data);
  }catch(error){
    showMessage('ERROR DE CONEXIÓN','No se pudo consultar el servidor. Inténtalo nuevamente.');
  }finally{button.disabled=false;button.textContent='Consultar';}
});
{% if initial_result %}
showCertificates({{ initial_result|tojson }});
{% endif %}
</script>
</body></html>"""

def load_registry():
    try:
        with open(DATA_PATH, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return data
        if isinstance(data, dict) and isinstance(data.get("certificates"), list):
            return data["certificates"]
        app.logger.error("El registro JSON tiene una estructura no reconocida.")
        return []
    except FileNotFoundError:
        app.logger.warning("No se encontró el registro privado: %s", DATA_PATH)
        return []
    except (json.JSONDecodeError, OSError) as exc:
        app.logger.exception("No se pudo leer el registro privado: %s", exc)
        return []

def public_view(record):
    return {
        "nombre": record.get("full_name", ""),
        "categoria": record.get("category", ""),
        "codigo": record.get("participant_code", ""),
        "estado": record.get("status", ""),
        "fecha": "22 al 24 de octubre de 2026",
        "carga_horaria": "35 horas académicas"
    }

def result_for_record(record):
    status = record.get("status")
    if status in ("ANULADO", "EMITIDO CON ERROR"):
        return {"resultado": "CERTIFICADO_ANULADO"}
    if status != "EMITIDO CORRECTAMENTE":
        return {"resultado": "CERTIFICADO_PENDIENTE_DE_EMISION"}
    return {"resultado": "CERTIFICADO_VALIDO", "certificado": public_view(record)}

@app.get("/")
def home():
    return render_template_string(PAGE, initial_result=None)

@app.get("/health")
def health():
    records = load_registry()
    return jsonify(
        status="ok",
        service="ANAT-2026",
        registry_loaded=bool(records),
        registry_records=len(records)
    )

@app.get("/api/verificar")
def verify_code():
    code = (request.args.get("codigo") or "").strip()
    if not code or len(code) > 100:
        return jsonify(resultado="CODIGO_NO_ENCONTRADO"), 400

    matches = [
        record for record in load_registry()
        if record.get("participant_code") == code
    ]
    if not matches:
        return jsonify(resultado="CODIGO_NO_ENCONTRADO"), 404

    # Solo se devuelven los certificados asociados al código consultado.
    # Los registros NO CORRESPONDE no deben incluirse en el registro verificable.
    output = []
    for record in matches:
        status = record.get("status")
        if status == "EMITIDO CORRECTAMENTE":
            output.append(public_view(record))
        elif status in ("PENDIENTE", "ANULADO", "EMITIDO CON ERROR"):
            output.append({
                "resultado": (
                    "CERTIFICADO_ANULADO"
                    if status in ("ANULADO", "EMITIDO CON ERROR")
                    else "CERTIFICADO_PENDIENTE_DE_EMISION"
                )
            })

    if not output:
        return jsonify(resultado="CODIGO_NO_ENCONTRADO"), 404

    if len(output) == 1 and "resultado" in output[0]:
        return jsonify(output[0]), 200

    valid = [item for item in output if "nombre" in item]
    if valid:
        return jsonify(resultado="CONSULTA_CON_RESULTADOS", certificados=valid), 200
    return jsonify(resultado="CERTIFICADO_PENDIENTE_DE_EMISION"), 200

@app.get("/verificar/<token>")
def verify_token(token):
    record = next(
        (item for item in load_registry() if item.get("token") == token),
        None
    )
    if record is None:
        result = {"resultado": "CODIGO_NO_ENCONTRADO"}
    else:
        result = result_for_record(record)
    return render_template_string(PAGE, initial_result=result)
