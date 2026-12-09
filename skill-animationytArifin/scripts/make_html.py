#!/usr/bin/env python3
"""Rakit file video HTML dari template skill + blok REEL buatan Claude.

Pakai:
  python3 -I make_html.py SKILL_DIR/assets/template.html reel.js judul-pendek.html "Judul Video"

reel.js berisi isi blok REEL saja: objek REEL, fungsi bantu, scene(...) dan sfx(...).
ENGINE dan MODUL KARAKTER diambil apa adanya dari template, jadi tidak perlu disalin manual.
"""
import sys

tpl, reel, out = sys.argv[1], sys.argv[2], sys.argv[3]
title = sys.argv[4] if len(sys.argv) > 4 else 'Video'
t = open(tpl, encoding='utf-8').read()
r = open(reel, encoding='utf-8').read()
marker = '// ===================== REEL — bagian'
a = t.index(marker)
b = t.index('</script>\n<script>const VO_B64')
if not r.lstrip().startswith(marker):
    r = marker + ' ini yang ditulis ulang untuk tiap video =====================\n' + r
s = r.count('{') - r.count('}'), r.count('(') - r.count(')'), r.count('[') - r.count(']')
if any(s):
    print(f'PERINGATAN: kurung tidak seimbang di reel.js (kurawal {s[0]}, biasa {s[1]}, siku {s[2]}). Cek ulang sebelum lanjut.')
h = t[:a] + r.rstrip() + '\n' + t[b:]
t0 = h.index('<title>') + 7
h = h[:t0] + title.replace('<', '').replace('>', '') + h[h.index('</title>'):]
open(out, 'w', encoding='utf-8').write(h)
print('OK', out)
