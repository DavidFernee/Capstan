#!/usr/bin/env python3
"""Makes the built page into a single file that can be sent or put anywhere.   one_file.py PAGE_FOLDER OUTPUT.html [beside]
beside: leave the close pictures of the ground, g_*.jpg, out of it, to be put next to it and fetched as they are needed."""
import base64, json, pathlib, re, sys
page = pathlib.Path(sys.argv[1]); html = (page / 'index.html').read_text()
inside = {f.name: base64.b64encode(f.read_bytes()).decode() for f in sorted(page.iterdir()) if f.suffix in ('.wasm', '.bin', '.jpg', '.png', '.wav') and not f.stem.endswith('_s') and not ('beside' in sys.argv[3:] and f.name.startswith('g_'))}
scripts = re.findall(r'<script src="([a-z_]+\.js)"></script>', html); assert scripts and scripts[-1] == 'play.js'
for n in scripts:
    first = f'window.INSIDE = {json.dumps(inside)};\n' if n == scripts[0] else ''
    html = html.replace(f'<script src="{n}"></script>', '<script>\n' + first + (page / n).read_text().replace('</script', '<\\/script') + '</script>')
pathlib.Path(sys.argv[2]).write_text(html)
