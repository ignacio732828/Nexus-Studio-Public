#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m unittest discover -s tests -q
python3 -m compileall -q core providers web tests
if command -v node >/dev/null 2>&1; then
    python3 - <<'PY'
from pathlib import Path
import subprocess
for path in Path("web/static").glob("*.js"):
    subprocess.run(["node", "--input-type=module", "--check"],
                   input=path.read_bytes(), check=True)
print("Sintaxis JavaScript correcta.")
PY
else
    printf '%s\n' 'Sintaxis JavaScript omitida. Node.js no está disponible y solo se usa en desarrollo.'
fi
git diff --check
if [[ -n "${NEXUS_CHROMIUM:-}" ]]; then
    if [[ ! -f "$NEXUS_CHROMIUM" || ! -x "$NEXUS_CHROMIUM" ]]; then
        printf '%s\n' "Pruebas de navegador no disponibles. NEXUS_CHROMIUM debe apuntar a un ejecutable." >&2
        exit 1
    fi
    if ! python3 -c 'import playwright.sync_api' 2>/dev/null; then
        printf '%s\n' "Pruebas de navegador no disponibles. Falta Playwright para Python." >&2
        exit 1
    fi
    python3 -m tests.browser_phase05
    printf '%s\n' "Pruebas de navegador correctas."
else
    printf '%s\n' "Pruebas de navegador omitidas. Define NEXUS_CHROMIUM=/ruta/a/chromium para ejecutarlas."
fi
