#!/usr/bin/env python3
"""Joins the strips programs/endeavour_decks.cap draws of a deck, and writes the names of the rooms round it.

  python3 name_decks.py DIR OUT      DIR holds D-0.png to D-3.png: deck D (0 to 4), four strips from the top. Writes OUT/deck-D.jpg.

Needs Pillow. The places are the plans' own points, turned into millimetres as tallships/endeavour_inside.cap turns them.
"""
import math
import random
import sys

from PIL import Image, ImageDraw, ImageFont

FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf'
SANS = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'


def lower(px, py):
    return 2482 - (px - 578) * 35.15, (682 - py) * 35.1


def fall(px, py):
    return 2482 + (613 - px) * 24.34, (287 - py) * 24.34


def hold(px, py):
    return 2482 - (px - 578) * 35.15, (915 - py) * 35.1


# deck: title, note, then rooms: name, (along, across), height, 1 above the picture or -1 below it
DECKS = {
    0: ('Quarterdeck, main deck and forecastle', 'Masts, sails and ropes left off. Boats and guns are our reading; the rest stands where the 1768 plan has it.', [
        ('Tiller', (13000, 0), 5800, 1), ('Wheel', (8720, 300), 5200, 1), ('Companion', (7000, 200), 5400, 1), ('Capstan', (5455, 200), 5200, 1), ('Ladderway', (4300, 0), 4200, -1), ('Main mast and pumps', (2482, 0), 4900, 1),
        ('Main hatch, under the boats', (-1370, 0), 4700, 1), ('Fore hatch', (-5620, 0), 3300, -1), ('Galley chimney', (-7300, 0), 5400, 1), ('Windlass', (-8260, -900), 3900, -1), ('Forecastle', (-12300, 900), 3650, 1)]),
    1: ('The after fall and the foremost fall', 'Walls, doors and ladder from the 1768 plan. Beds, tables, shelves and hammocks are our guess.', [
        ('Great cabin', (13400, 500), 3700, 1), ('Captain Cook’s bed place', fall(300, 165), 3700, 1), ('Draughtsmen', fall(432, 160), 3300, 1), ('Banks’ assistants', fall(530, 160), 3300, 1), ('Pantry', fall(615, 180), 3000, 1),
        ('Lobby', fall(285, 262), 2700, -1), ('Mr Banks’ bed place', fall(312, 330), 3300, -1), ('Mr Green, astronomer', fall(390, 400), 3000, -1), ('Draughtsmen ', fall(497, 400), 3000, -1), ('Ladder', fall(537, 287), 2300, -1),
        ('Lower deck, seen through the waist', (-2000, 1800), 800, 1), ('Foremost fall', (-11500, 900), 2300, 1)]),
    2: ('The lower deck', 'Rooms, hatches and hearth from the 1768 plan. Mess tables, chests, bunks and stores are our guess.', [
        ('First lieutenant', lower(296, 600), 1500, 1), ('Surgeon', lower(361, 600), 1500, 1), ('Gunner', lower(415, 600), 1500, 1), ('Mess tables', (1500, 2900), 1400, 1), ('Sail room', lower(815, 590), 1300, 1), ('Boatswain', lower(870, 590), 1500, 1), ('Boatswain’s stores', lower(950, 590), 1000, 1),
        ('Way to the magazine', lower(985, 633), 1000, 1), ('Master', lower(296, 770), 1500, -1), ('Second lieutenant', lower(361, 770), 1500, -1), ('Captain’s clerk', lower(415, 770), 1500, -1), ('After hatch', lower(514, 682), 800, -1), ('Main hatch', lower(677, 682), 800, -1), ('Fore hatch', lower(802, 682), 800, -1),
        ('Galley hearth', lower(876, 690), 1500, -1), ('Carpenter', lower(858, 772), 1500, -1), ('Carpenter’s stores', lower(945, 770), 1100, -1), ('Sails', lower(985, 700), 1100, -1)]),
    3: ('The hold', 'Platforms, their rooms and the well from the 1768 plan. Casks and ballast are our guess.', [
        ('Space under the stern', (12300, 400), -900, 1), ('Steward’s room', hold(425, 840), 200, 1), ('Slops', hold(473, 840), 200, 1), ('Fish room scuttle', hold(450, 915), -950, -1), ('Captain’s stores', hold(436, 980), -100, -1),
        ('Pump well', (1400, 0), -800, 1), ('Casks', (-4500, 600), -1700, 1), ('Magazine', hold(975, 925), -300, -1), ('Light room', hold(966, 875), -100, 1), ('Gunner’s stores', hold(1012, 915), -900, 1)]),
    4: ('Cut down the middle', 'Port half, seen from starboard, her bow to the right.', [
        ('Great cabin', (13800, 0), 4200, 1), ('Quarterdeck', (4000, 0), 4100, 1), ('After fall', (7000, 0), 3500, 1), ('Main deck', (-2600, 0), 3080, 1), ('Forecastle', (-11500, 0), 3700, 1),
        ('Officers', (11500, 0), 1500, -1), ('Aft platform', (7300, 0), -300, -1), ('Pump well', (1900, 0), -1500, -1), ('Lower deck', (-1500, 0), 1500, -1), ('Hold', (-4500, 0), -1700, -1), ('Magazine', (-11800, 0), -300, -1)]),
}


WIDE, HIGH, FAR = 3000, 1080, 231000
FOCAL = WIDE / 2 / math.tan(math.pi * 100 / 4096)


def seen(deck, along, across, up):
    """Where a place on her falls in the picture: the lens of looking_in() in programs/endeavour_decks.cap."""
    if deck == 4:
        deep = FAR + across
        return WIDE / 2 - (along - 900) * FOCAL / deep, HIGH / 2 - (up - 2300) * FOCAL / deep
    y, z = up - (1500 if deck < 3 else -1500), across
    size = math.hypot(.84, .54)
    high, near = .84 / size, .54 / size
    deep = FAR * size - (y * high - z * near)
    return WIDE / 2 - (along - 900) * FOCAL / deep, HIGH / 2 - (y * near + z * high) * FOCAL / deep


def placed(row, d, font):
    """Three lines of names over or under the picture, so that no name lies on another or on another's pointer."""
    row = sorted(row)
    wide = [d.textlength(r[2], font=font) for r in row]
    dice = random.Random(1)

    def left_of(i, side):
        return min(max(row[i][0] - wide[i] * side, 30), WIDE - 30 - wide[i])

    def cost(state):
        s = 0
        for i, (a, side) in enumerate(state):
            left = left_of(i, side)
            s += a * 2 + abs(side - .5)
            for j, (b, other) in enumerate(state):
                if i == j:
                    continue
                if a == b and left < left_of(j, other) + wide[j] + 24 and left_of(j, other) < left + wide[i] + 24:
                    s += 100
                # Line 0 is the farthest from the picture, so a pointer from it passes every nearer line.
                if b < a and left - 12 < row[j][0] < left + wide[i] + 12:
                    s += 100
        return s

    best, least = None, 1e9
    for _ in range(60):
        state = [(dice.randrange(3), dice.choice((.08, .5, .92))) for _ in row]
        now = cost(state)
        for _ in range(1500):
            i = dice.randrange(len(row))
            trial = state[:]
            trial[i] = (dice.randrange(3), dice.choice((.08, .5, .92)))
            if (c := cost(trial)) <= now:
                state, now = trial, c
        if now < least:
            best, least = state, now
    return [(left_of(i, side), line, row[i][0], row[i][1], row[i][2], wide[i]) for i, (line, side) in enumerate(best)]


def main():
    source, out = sys.argv[1:3]
    for deck, (title, note, rooms) in DECKS.items():
        whole = Image.new('RGB', (WIDE, HIGH))
        for strip in range(4):
            whole.paste(Image.open(f'{source}/{deck}-{strip}.png').convert('RGB'), (0, strip * HIGH // 4))
        top, foot = 230, 170
        ground = whole.getpixel((20, 20))
        page = Image.new('RGB', (WIDE, HIGH + top + foot), ground)
        page.paste(whole, (0, top))
        # The picture's own ground fades into the page.
        for k in range(60):
            for y in (top + k, top + HIGH - 1 - k):
                line = page.crop((0, y, WIDE, y + 1))
                page.paste(Image.blend(Image.new('RGB', line.size, ground), line, k / 60), (0, y))
        d = ImageDraw.Draw(page)
        d.text((60, 36), title, font=ImageFont.truetype(FONT, 58), fill=(32, 34, 38))
        d.text((62, 118), note, font=ImageFont.truetype(SANS, 30), fill=(84, 82, 78))
        small = ImageFont.truetype(SANS, 32)
        for way in (1, -1):
            row = []
            for name, (along, across), up, w in rooms:
                if w != way:
                    continue
                x, y = seen(deck, along, across, up)
                row.append([x, top + y, name])
            for left, line, x, y, name, wide in placed(row, d, small):
                base = top + 14 + line * 46 if way > 0 else page.height - 60 - line * 46
                d.line([(x, base + 40 if way > 0 else base - 2), (x, y)], fill=(36, 38, 44), width=3)
                d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=(250, 250, 246), outline=(36, 38, 44), width=3)
                d.text((left, base), name, font=small, fill=(28, 30, 34), stroke_width=5, stroke_fill=ground)
        page.save(f'{out}/deck-{deck}.jpg', quality=90)


main()
