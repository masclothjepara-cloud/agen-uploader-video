#!/usr/bin/env python3
"""Tanam suara narasi (MP3/WAV/M4A dari ElevenLabs) ke file HTML video.
Pakai: python3 -I embed.py VIDEO.html vo=suara.mp3"""
import base64, sys
html = sys.argv[1]
h = open(html, encoding='utf-8').read()
vo = None
for arg in sys.argv[2:]:
    k, p = arg.split('=', 1)
    if k == 'vo':
        vo = base64.b64encode(open(p, 'rb').read()).decode()
assert vo, 'berikan suara dengan vo=/path/ke/suara.mp3'
assert h.count("const VO_B64 = '';") == 1, 'penanda VO_B64 tidak ditemukan (sudah ditanam?)'
h = h.replace("const VO_B64 = '';", "const VO_B64 = '" + vo + "';")
open(html, 'w', encoding='utf-8').write(h)
print('OK suara ditanam')
