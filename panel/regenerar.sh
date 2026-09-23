#!/bin/bash
# Regenera el panel desde los datos vivos del bot: data/ → data.json → panel.html.
# Rutas por entorno (todas opcionales):
#   FITNESS_DIR   workspace del agente (por defecto, la carpeta padre de panel/)
#   PANEL_WWW     carpeta que sirve el panel por HTTP. Si no está, solo se genera panel/panel.html
#   PANEL_HA_WWW  segunda copia, p. ej. el www de Home Assistant para verlo desde la LAN
# Publicarlo (Tailscale Serve, un servidor estático, Home Assistant...) está en docs/integraciones.md.
set -euo pipefail
cd "$(dirname "$0")"
FITNESS_DIR="${FITNESS_DIR:-$(cd .. && pwd)}" python3 build_data.py > /dev/null
python3 ensamblar.py > /dev/null
WWW="${PANEL_WWW:-}"
HA="${PANEL_HA_WWW:-}"
if [ -n "$WWW" ]; then
  # atómico: quien lo esté abriendo nunca ve un fichero a medio escribir
  install -m 644 panel.html "$WWW/.index.html.tmp" && mv -f "$WWW/.index.html.tmp" "$WWW/index.html"
fi
if [ -n "$HA" ]; then
  install -m 644 panel.html "$HA/.index.html.tmp" && mv -f "$HA/.index.html.tmp" "$HA/index.html"
fi
echo "$(date '+%F %T') panel regenerado${WWW:+ → $WWW}" >> regen.log
tail -200 regen.log > regen.log.tmp && mv regen.log.tmp regen.log
