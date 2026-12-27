"""Cuts each game's own picture to the shape of a cover and lays them on one sheet, covers.webp.
   covers.py PROJECT-FILES EXTRA covers.webp      (EXTRA holds flotsam.png and bushfire.png, taken from their pages)"""
import pathlib, sys
from PIL import Image
files, extra, out = map(pathlib.Path, sys.argv[1:4])
W, H, ACROSS = 480, 300, 4
# In the order of games() in library.cap: the picture, then left, top and width of the piece used, in thousandths.
PICK = [('trains/flinders-street-platform.jpg', 0, 0, 1000), ('shared-renderer/big-wet-newest-hands.png', 0, 0, 1000), ('flight/first-solo-outside.jpg', 180, 90, 780),
        ('ships/enterprize-on-the-yarra-1920.png', 60, 0, 880), ('carnival/pictures/scenic-railway-27-dec-2pm.jpg', 0, 0, 1000), ('soccer/save-at-hindmarsh.jpg', 90, 0, 880),
        ('+flotsam.png', 180, 175, 770), ('buildings/aeroplane-into-timber-house.jpg', 505, 3, 490),
        ('melbourne-cup/past-the-club-stand.jpg', 180, 80, 760), ('netball/shot-under-defence.png', 80, 0, 890), ('stadiums/contested-mark.jpg', 80, 0, 880),
        ('rowing/pictures/eight-from-behind.jpg', 0, 0, 1000), ('swimming/pictures/freestyle-under-water.png', 0, 0, 1000), ('ships/tall-ships/endeavour.jpg', 60, 60, 940),
        ('ships/tall-ships/polly-woodside.jpg', 40, 60, 960), ('ships/britain/cutty-sark.jpg', 40, 60, 960), ('+bushfire.png', 15, 170, 575),
        ('live-dancer/27-dec-open-arms/live-20s.png', 80, 0, 880), ('ballet-studio/stills-26-dec-evening/whole-class.jpg', 60, 80, 880)]
sheet = Image.new('RGB', (W * ACROSS, H * ((len(PICK) + ACROSS - 1) // ACROSS)))
for i, (name, x, y, w) in enumerate(PICK):
    a = Image.open(extra / name[1:] if name[0] == '+' else files / name).convert('RGB')
    x0, y0, wide = a.width * x // 1000, a.height * y // 1000, min(a.width * w // 1000, a.height * W // H)
    high = wide * H // W
    x0 = min(x0, a.width - wide)
    y0 = max(0, min(y0, a.height - high))
    sheet.paste(a.crop((x0, y0, x0 + wide, y0 + high)).resize((W, H), Image.LANCZOS), (i % ACROSS * W, i // ACROSS * H))
sheet.save(out, quality=84, method=6)
