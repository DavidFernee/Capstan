"""Stage checked public-domain facsimiles under build/demos/chartroom."""
import hashlib
import subprocess
import sys
from pathlib import Path

charts = {
    "Cook": (
        "https://upload.wikimedia.org/wikipedia/commons/2/22/Cook_chart_of_New_Zealand.jpg",
        "4d70fd7c0456b2416022ab9b070aa144e2725773af23107d94549bd5486535de",
    ),
    "Flinders": (
        "https://upload.wikimedia.org/wikipedia/commons/9/9f/Matthew_Flinders_-_General_chart_of_Terra_Australis_or_Australia.jpg",
        "2ecdb07f9d9c8265aab2591ec78b44f0a2cd82192a4978abed4ba8d4e3b9e55d",
    ),
    "Tasman": (
        "https://upload.wikimedia.org/wikipedia/commons/e/ee/TasmanMap.jpg",
        "3b61e095bdff741324e255ed2338af6ce21c55183224b8d6309c35c923b31b16",
    ),
    "River": (
        "https://upload.wikimedia.org/wikipedia/commons/a/a3/Entrance_of_Endeavour_River_in_New_South_Wales._RMG_D3471.tiff",
        "5a7006fd13fc337a5f68f139a85aa6bb1840058a8d6c061c15cd0f9a7ccb9a65",
    ),
}
if __name__ == "__main__":
    out = Path(sys.argv[1])
    for name, (url, expected) in charts.items():
        image = out / (name + (".tiff" if name == "River" else ".jpg"))
        if not image.exists():
            temp = image.with_suffix(".download")
            subprocess.run(["curl", "--fail", "--retry", "2", "--max-time", "120",
                            "--max-filesize", "50000000", "-o", str(temp), url], check=True)
            if hashlib.sha256(temp.read_bytes()).hexdigest() != expected:
                raise SystemExit(f"Download differs from the recorded scan for {name}")
            temp.replace(image)
        if hashlib.sha256(image.read_bytes()).hexdigest() != expected:
            raise SystemExit(f"Check the local copy of {image} before continuing")
        subprocess.run(["convert", str(image), "-thumbnail", "2400x2400>", "-colorspace",
                        "sRGB", "-depth", "8", "rgb:" + str(out / (name + ".rgb"))], check=True)
        if name == "River":
            subprocess.run(["convert", str(image), "-quality", "92", str(out / "RiverView.jpg")], check=True)
