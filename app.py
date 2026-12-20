
import os
import json
import html
import unicodedata

from flask import Flask, jsonify, request, render_template_string
from werkzeug.middleware.proxy_fix import ProxyFix

app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)

DATA_PATH = os.environ.get(
    "ANAT_REGISTRY_PATH",
    "/etc/secrets/registry.json"
)

HOME = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ANAT-2026 | Verificación</title>

<style>
:root {
    --navy: #173b45;
    --green: #245a58;
    --pink: #ef7180;
    --cream: #fff8f5;
    --gold: #d7b56d;
}

* { box-sizing: border-box; }

body {
    margin: 0;
    background: var(--cream);
    font-family: Arial, sans-serif;
    color: #263c3c;
}

header {
    background: linear-gradient(125deg, var(--navy), var(--green));
    color: white;
    padding: 34px 20px;
    border-bottom: 6px solid var(--pink);
}

.wrap {
    max-width: 900px;
    margin: auto;
}

.brand {
    font-size: 12px;
    letter-spacing: 1.5px;
    color: #ffe2df;
    font-weight: bold;
}

h1 {
    font-size: clamp(28px, 5vw, 42px);
    margin: 16px 0 8px;
}

main {
    max-width: 850px;
    margin: 35px auto;
    padding: 0 18px;
}

.card {
    background: white;
    border: 1px solid #eadbd4;
    border-radius: 18px;
    padding: 25px;
    box-shadow: 0 12px 35px #4c25300d;
}

p {
    line-height: 1.6;
    color: #657775;
}

form {
    display: flex;
    gap: 10px;
    margin-top: 22px;
}

input {
    flex: 1;
    min-width: 0;
    padding: 14px;
    border: 1px solid #ddc9c2;
    border-radius: 10px;
    font-size: 16px;
}

button {
    background: var(--pink);
    color: white;
    border: 0;
    border-radius: 10px;
    padding: 14px 22px;
    font-weight: bold;
    cursor: pointer;
}

button:hover {
    background: #dc5d70;
}

.result {
    margin-top: 22px;
    border: 1px solid #eadbd4;
    border-left: 5px solid #25845c;
    border-radius: 12px;
    padding: 20px;
    background: white;
}

.result h2 {
    font-size: 18px;
    margin: 0 0 15px;
}

.field {
    padding: 12px 0;
    border-bottom: 1px solid #eee;
}

.field:last-child {
    border: 0;
}

.label {
    display: block;
    font-size: 11px;
    letter-spacing: 1px;
    color: #78817f;
    font-weight: bold;
    margin-bottom: 6px;
}

.value {
    font-weight: 600;
}

.valid {
    color: #18734c;
    font-weight: bold;
}

.cats {
    margin: 8px 0 0;
    padding-left: 22px;
    line-height: 1.9;
}

.invalid {
    border-left-color: #c14b61;
}

.meta {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 12px;
    margin-top: 20px;
}

.meta div {
    background: #fff3f0;
    padding: 15px;
    border-radius: 12px;
    line-height: 1.6;
}

footer {
    text-align: center;
    color: #8a9290;
    font-size: 12px;
    padding: 24px;
}

@media(max-width:600px) {
    form {
        flex-direction: column;
    }

    .meta {
        grid-template-columns: 1fr;
    }
}
</style>
</head>

<body>

<header>
    <div class="wrap">
        <div class="brand">
            UNIVERSIDAD AUTÓNOMA TOMÁS FRÍAS · FACULTAD DE MEDICINA
        </div>

        <h1>IV CONGRESO NACIONAL DE ANATOMÍA</h1>

        ANAT-2026 · Anatomía Humana Deportiva · Potosí, Bolivia
    </div>
</header>

<main>
<section class="card">

    <div class="brand" style="color:#b64e65">
        SISTEMA DE VERIFICACIÓN
    </div>

    <h2>Autenticidad de certificados</h2>

    <p>
        Introduce el código único del participante
        o escanea el QR de su certificado.
    </p>

    <form action="/consulta" method="get">
        <input
            name="codigo"
            placeholder="ANAT-2026-0001"
            required
        >
        <button type="submit">Consultar</button>
    </form>

    {{ result|safe }}

    <div class="meta">
        <div>
            <b>22–24 de octubre de 2026</b><br>
            Fecha del congreso
        </div>

        <div>
            <b>35 horas académicas</b><br>
            Carga horaria
        </div>

        <div>
            <b>UATF · Potosí</b><br>
            Institución organizadora
        </div>
    </div>

</section>
</main>

<footer>
    ANAT-2026 · Universidad Autónoma Tomás Frías
    · Verificación de certificados
</footer>

</body>
</html>
"""


# -----------------------------------------
# CARGAR BASE DE DATOS
# -----------------------------------------

def load_registry():

    with open(DATA_PATH, encoding="utf-8") as f:
        data = json.load(f)

    if isinstance(data, dict):
        records = data.get(
            "records",
            data.get("certificates", [])
        )

    elif isinstance(data, list):
        records = data

    else:
        records = []

    if not isinstance(records, list):
        raise ValueError("Formato incorrecto de registry.json")

    return [
        r for r in records
        if isinstance(r, dict)
    ]


# -----------------------------------------
# NORMALIZAR CATEGORÍAS
# -----------------------------------------

def normalize_text(value):

    text = str(value or "").strip().casefold()

    text = unicodedata.normalize("NFD", text)

    text = "".join(
        c for c in text
        if unicodedata.category(c) != "Mn"
    )

    return " ".join(text.split())


def normalize_category(value):

    original = str(value or "").strip()
    category = normalize_text(original)

    if "asistencia" in category and "participacion" in category:
        return "Asistencia y participación"

    if "exposicion" in category and "oral" in category:
        return "Exposición oral"

    if "stand" in category:
        return "Stand"

    if "poster" in category or "póster" in original.casefold():
        return "Póster"

    return original


# -----------------------------------------
# ESTADOS VÁLIDOS
# -----------------------------------------

def is_valid(record):

    status = normalize_text(
        record.get("status", record.get("estado", ""))
    )

    # Los pendientes se incluyen porque la organización
    # confirmó que esos certificados ya fueron emitidos.

    return status in (
        "emitido correctamente",
        "emitido",
        "pendiente",
        "valido"
    )


# -----------------------------------------
# INFORMACIÓN ÚNICA DEL PARTICIPANTE
# -----------------------------------------

def participant_data(records, code):

    matches = [
        r for r in records
        if str(
            r.get("participant_code", r.get("codigo", ""))
        ).strip() == code
        and is_valid(r)
    ]

    if not matches:
        return None

    name = str(
        matches[0].get(
            "full_name",
            matches[0].get("nombre", "")
        )
    ).strip()

    categories = []
    seen = set()

    for record in matches:

        raw_category = record.get(
            "category",
            record.get("categoria", "")
        )

        category = normalize_category(raw_category)

        key = normalize_text(category)

        if category and key not in seen:
            categories.append(category)
            seen.add(key)

    return {
        "nombre": name,
        "codigo": code,
        "categorias": categories,
        "total": len(categories),
        "estado": "Certificado registrado en la base oficial."
    }


# -----------------------------------------
# GENERAR UNA SOLA TARJETA
# -----------------------------------------

def result_page(data=None, error=None, status=200):

    if error:

        body = (
            '<div class="result invalid">'
            f'<h2>{html.escape(error)}</h2>'
            '</div>'
        )

    elif data:

        categories_html = "".join(
            f'<li>{html.escape(category)}</li>'
            for category in data["categorias"]
        )

        body = (
            '<div class="result">'

            '<h2 class="valid">'
            'CERTIFICADO REGISTRADO EN LA BASE OFICIAL'
            '</h2>'

            '<div class="field">'
            '<span class="label">NOMBRE DEL TITULAR</span>'
            f'<div class="value">{html.escape(data["nombre"])}</div>'
            '</div>'

            '<div class="field">'
            '<span class="label">CATEGORÍA</span>'
            f'<ul class="cats">{categories_html}</ul>'
            '</div>'

            '<div class="field">'
            '<span class="label">CÓDIGO ÚNICO</span>'
            f'<div class="value">{html.escape(data["codigo"])}</div>'
            '</div>'

            '<div class="field">'
            '<span class="label">ESTADO DE AUTENTICIDAD</span>'
            f'<div class="valid">{html.escape(data["estado"])}</div>'
            '</div>'

            '<div class="field">'
            '<span class="label">PARTICIPACIÓN TOTAL</span>'
            f'<div class="value">{data["total"]} categorías</div>'
            '</div>'

            '</div>'
        )

    else:
        body = ""

    return render_template_string(
        HOME,
        result=body
    ), status


# -----------------------------------------
# PÁGINA PRINCIPAL
# -----------------------------------------

@app.get("/")
def home():

    return render_template_string(
        HOME,
        result=""
    )


# -----------------------------------------
# ESTADO DEL SERVIDOR
# -----------------------------------------

@app.get("/health")
def health():

    try:

        records = load_registry()

        return jsonify(
            status="ok",
            service="ANAT-2026",
            registry_loaded=bool(records),
            registry_records=len(records)
        )

    except Exception as e:

        return jsonify(
            status="error",
            service="ANAT-2026",
            registry_loaded=False,
            error=str(e)
        ), 500


# -----------------------------------------
# CONSULTA MANUAL
# -----------------------------------------

@app.get("/consulta")
def consulta():

    code = (
        request.args.get("codigo") or ""
    ).strip()

    if not code or len(code) > 100:

        return result_page(
            error="CÓDIGO NO ENCONTRADO",
            status=400
        )

    try:
        records = load_registry()

    except Exception:

        return result_page(
            error="BASE DE DATOS NO DISPONIBLE",
            status=503
        )

    data = participant_data(records, code)

    if not data:

        return result_page(
            error="CÓDIGO NO ENCONTRADO",
            status=404
        )

    return result_page(data=data)


# -----------------------------------------
# VERIFICACIÓN MEDIANTE QR
# -----------------------------------------

@app.get("/verificar/<token>")
def verificar_qr(token):

    try:
        records = load_registry()

    except Exception:

        return result_page(
            error="BASE DE DATOS NO DISPONIBLE",
            status=503
        )

    cert = next(
        (
            r for r in records
            if str(r.get("token", "")).strip() == token
        ),
        None
    )

    if not cert or not is_valid(cert):

        return result_page(
            error="CERTIFICADO NO VÁLIDO O NO ENCONTRADO",
            status=404
        )

    code = str(
        cert.get(
            "participant_code",
            cert.get("codigo", "")
        )
    ).strip()

    data = participant_data(records, code)

    if not data:

        return result_page(
            error="CÓDIGO NO ENCONTRADO",
            status=404
        )

    # El QR muestra la información completa del participante,
    # igual que la búsqueda manual.

    return result_page(data=data)


# -----------------------------------------
# API DE CONSULTA MANUAL
# -----------------------------------------

@app.get("/api/verificar")
def api_verificar():

    code = (
        request.args.get("codigo") or ""
    ).strip()

    try:
        records = load_registry()

    except Exception:

        return jsonify(
            resultado="BASE_DE_DATOS_NO_DISPONIBLE"
        ), 503

    data = participant_data(records, code)

    if not data:

        return jsonify(
            resultado="CODIGO_NO_ENCONTRADO"
        ), 404

    return jsonify(
        resultado="CERTIFICADO_REGISTRADO",
        nombre=data["nombre"],
        codigo=data["codigo"],
        categorias=data["categorias"],
        participacion_total=data["total"],
        estado=data["estado"]
    )


# -----------------------------------------
# API DE CONSULTA MEDIANTE QR
# -----------------------------------------

@app.get("/api/verificar/<token>")
def api_verificar_qr(token):

    try:
        records = load_registry()

    except Exception:

        return jsonify(
            resultado="BASE_DE_DATOS_NO_DISPONIBLE"
        ), 503

    cert = next(
        (
            r for r in records
            if str(r.get("token", "")).strip() == token
        ),
        None
    )

    if not cert or not is_valid(cert):

        return jsonify(
            resultado="CERTIFICADO_NO_VALIDO"
        ), 404

    code = str(
        cert.get(
            "participant_code",
            cert.get("codigo", "")
        )
    ).strip()

    data = participant_data(records, code)

    if not data:

        return jsonify(
            resultado="CODIGO_NO_ENCONTRADO"
        ), 404

    return jsonify(
        resultado="CERTIFICADO_REGISTRADO",
        nombre=data["nombre"],
        codigo=data["codigo"],
        categorias=data["categorias"],
        participacion_total=data["total"],
        estado=data["estado"]
    )


# -----------------------------------------
# INICIAR SERVIDOR
# -----------------------------------------

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000))
    )
