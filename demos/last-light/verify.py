from PIL import Image
from pathlib import Path
import subprocess
for f in Path('raw').glob('boat*.png'):
 f.with_suffix('.rgba').write_bytes(Image.open(f).convert('RGBA').tobytes())
subprocess.run(['node','verify.js'],check=True)
