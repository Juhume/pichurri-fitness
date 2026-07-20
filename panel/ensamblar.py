#!/usr/bin/env python3
"""Inyecta fuentes, título y data.json en panel_template.html → panel.html

Las fuentes (Barlow y Barlow Condensed, SIL OFL) van en base64 en fonts_b64.json, que no está en
el repo: es un blob de 120 KB. Sin él se quitan los @font-face y el panel usa la fuente de
sistema; funciona igual.
"""
import html, json, os, re
BASE = os.path.dirname(os.path.abspath(__file__))
tpl = open(os.path.join(BASE, 'panel_template.html'), encoding='utf-8').read()
_ff = os.path.join(BASE, 'fonts_b64.json')
if os.path.exists(_ff):
    fonts = json.load(open(_ff))
    tpl = tpl.replace('__F_B400__', fonts['Barlow|400']).replace('__F_B600__', fonts['Barlow|600'])
    tpl = tpl.replace('__F_BC600__', fonts['Barlow Condensed|600']).replace('__F_BC800__', fonts['Barlow Condensed|800'])
else:
    tpl = re.sub(r"@font-face\{[^}]*__F_[A-Z0-9]+__[^}]*\}\n?", "", tpl)
raw = open(os.path.join(BASE, 'data.json'), encoding='utf-8').read()
# título y subtítulo del panel: config.json → panel (build_data.py los copia en data.json)
_panel = (json.loads(raw).get('config') or {}).get('panel') or {}
_titulo = _panel.get('titulo') or 'Cuaderno de entreno'
for marca, valor in (('__TITULO__', _titulo), ('__TITULO_CORTO__', _panel.get('titulo_corto') or _titulo),
                     ('__SUBTITULO__', _panel.get('subtitulo') or '')):
    tpl = tpl.replace(marca, html.escape(valor))
# los datos van al final, para que ningún texto suyo se tome por una marca
tpl = tpl.replace('__DATA__', raw.replace('</', '<\\/'))
open(os.path.join(BASE, 'panel.html'), 'w', encoding='utf-8').write(tpl)
print('panel.html OK')
