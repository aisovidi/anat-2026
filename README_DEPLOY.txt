ANAT-2026 BACKEND

Render: Python 3, Root Directory vacío si app.py está en raíz; Build: pip install -r requirements.txt; Start: gunicorn app:app

IMPORTANTE: la base de datos personal está en PRIVADO_NO_SUBIR_A_GITHUB/registry.json. NO subirla a un repositorio público. El servidor requiere un almacenamiento privado persistente o una base PostgreSQL privada y autorización institucional antes de cargarla.

La app permite /health, /verificar/<token> y /api/verificar?codigo=... Una vez conectada la registry privada, las rutas muestran únicamente certificados autorizados.
