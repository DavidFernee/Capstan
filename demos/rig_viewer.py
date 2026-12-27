"""Assemble offline rig viewers from Shroud's headless output."""
import base64
import io
import json
import sys
from pathlib import Path
from PIL import Image

out = Path(sys.argv[1])
orbit = out.name == "horizon"
images = []
for i in range(96 if orbit else 12):
    name = f"view-{i // 6}-{i % 6}" if orbit else f"plate-{i}"
    with Image.open(out / "raw" / (name + ".png")) as frame:
        buf = io.BytesIO()
        if orbit:
            # Match the 720 by 500 viewport in Horizon.cap.
            frame.crop((30, 156, 750, 656)).save(buf, "WEBP", quality=88)
            mime = "webp"
        else:
            frame.save(buf, "PNG")
            mime = "png"
        images.append(f"data:image/{mime};base64," + base64.b64encode(buf.getvalue()).decode())
source = (out / "viewer.template").read_text(encoding="utf-8")
(out / ("Horizon.html" if orbit else "Windward.html")).write_text(
    source.replace("SHEET_DATA", json.dumps(images)), encoding="utf-8")
