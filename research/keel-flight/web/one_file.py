#!/usr/bin/env python3
"""Makes the built page into a single file that can be sent or put anywhere.   one_file.py PAGE_FOLDER OUTPUT.html"""
import base64, json, pathlib, sys
page = pathlib.Path(sys.argv[1]); html = (page / 'index.html').read_text()
inside = {n: base64.b64encode((page / n).read_bytes()).decode() for n in ('flight.wasm', 'shapes.bin', 'far.jpg', 'field.jpg', 'runway.jpg')}
for n in ('draw.js', 'play.js'):
    tag = f'<script src="{n}"></script>'; assert html.count(tag) == 1; first = f'window.INSIDE = {json.dumps(inside)};\n' if n == 'draw.js' else ''
    html = html.replace(tag, '<script>\n' + first + (page / n).read_text().replace('</script', '<\\/script') + '</script>')
pathlib.Path(sys.argv[2]).write_text(html)
