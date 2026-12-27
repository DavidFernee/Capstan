from pathlib import Path
import base64,json
from PIL import Image
import io
def url(name):
 a=Image.open('raw/'+name+'.png')
 buf=io.BytesIO()
 a.save(buf,format='PNG',optimize=True)
 return 'data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode()
Path('Last-Light-Albatross.html').write_text(Path('web.txt').read_text().replace('ASSETS',json.dumps([url('sea')]+[url('boat'+str(i)) for i in range(39)])))
