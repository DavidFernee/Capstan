// Keel racing, the page: the field. Every horse, jockey, owner and set of silks here is invented.
'use strict';
const FIELD = (() => {
  const RED = 0xc3182b, BLUE = 0x1b3fa0, NAVY = 0x101c42, GOLD = 0xf0b51c, GREEN = 0x116a3b, WHITE = 0xf3f1ea, BLACK = 0x15151a, PINK = 0xea6fa0, SKY = 0x79bfe6, ORANGE = 0xe8641b, PURPLE = 0x5a2a86, LIME = 0x9fc930, MAROON = 0x6b1428, CREAM = 0xf0e2bd, TEAL = 0x0f8c8c, GREY = 0x9aa0a6;
  // name, coat, silk, marking, sleeves, cap, pattern on the body, pattern on the cap
  const PLAIN = 0, HOOPS = 1, STRIPES = 2, CHEVRON = 3, SASH = 4, SPOTS = 5, STAR = 6, QUARTERS = 7, DIAMOND = 8, YOKE = 9, BARRED = 10;
  return [
    ['Second Kettle', 'bay', NAVY, WHITE, WHITE, RED, HOOPS, 0],
    ['Biscuit Weather', 'chestnut', CREAM, MAROON, MAROON, CREAM, CHEVRON, 1],
    ['Verandah Thunder', 'dark', GOLD, BLACK, GOLD, BLACK, STAR, 0],
    ['Quiet Cartographer', 'bay', GREEN, GOLD, GREEN, GOLD, SASH, 0],
    ['Mallee Telegraph', 'brown', ORANGE, WHITE, ORANGE, WHITE, DIAMOND, 2],
    ['Eleven Umbrellas', 'bay', SKY, BLACK, SKY, SKY, SPOTS, 1],
    ['Borrowed Binoculars', 'chestnut', PURPLE, GOLD, GOLD, PURPLE, YOKE, 0],
    ['Gumboot Waltz', 'bay', LIME, NAVY, NAVY, LIME, QUARTERS, 1],
    ["Captain's Thimble", 'brown', WHITE, BLUE, BLUE, WHITE, STAR, 0],
    ['Salt Over Shoulder', 'grey', RED, WHITE, RED, RED, PLAIN, 0],
    ['Half Past Magpie', 'dark', BLACK, WHITE, WHITE, BLACK, STRIPES, 1],
    ['Tin Roof Rain', 'bay', GREY, RED, RED, GREY, CHEVRON, 0],
    ["Lamplighter's Debt", 'bay', PINK, BLACK, BLACK, PINK, HOOPS, 2],
    ['Corduroy Crossing', 'chestnut', TEAL, CREAM, TEAL, CREAM, SASH, 1],
    ['Nine Mile Whistle', 'brown', BLUE, GOLD, BLUE, GOLD, SPOTS, 0],
    ['Pudding Lane Post', 'bay', MAROON, SKY, SKY, MAROON, DIAMOND, 0],
    ['Brass Monkey Morning', 'dark', WHITE, GREEN, GREEN, WHITE, HOOPS, 1],
    ['Cloud Over Yarram', 'grey', PURPLE, WHITE, PURPLE, WHITE, QUARTERS, 0],
    ['Saltbush Sonata', 'chestnut', GOLD, GREEN, GOLD, GREEN, STRIPES, 0],
    ['Postage Overdue', 'bay', RED, NAVY, NAVY, RED, YOKE, 2],
    ['Kitestring Theory', 'bay', SKY, PINK, PINK, SKY, STAR, 0],
    ['Windlass Willie', 'brown', NAVY, ORANGE, ORANGE, NAVY, CHEVRON, 1],
    ['Teaspoon Diplomacy', 'chestnut', GREEN, WHITE, WHITE, GREEN, SPOTS, 0],
    ['Last Tram Tuesday', 'bay', BLACK, LIME, BLACK, LIME, SASH, 0]
  ].map(([name, coat, silk, mark, sleeve, cap, pattern, capped], i) => ({ name, coat, silk, mark, sleeve, cap, pattern, capped, number: i + 1 }));
})();
const linear = h => [16, 8, 0].map(s => Math.pow((h >> s & 255) / 255, 2.2));
// Coats: the body, under it, and the points with the mane and tail. How much each horse differs from its kind is by its number.
const COATS = {
  bay: [[.132, .050, .021], [.190, .092, .044], [.012, .009, .008]],
  dark: [[.040, .020, .012], [.085, .045, .022], [.008, .007, .007]],
  brown: [[.078, .034, .016], [.140, .070, .034], [.010, .008, .007]],
  chestnut: [[.195, .074, .027], [.270, .132, .060], [.165, .066, .025]],
  grey: [[.400, .395, .385], [.520, .515, .500], [.130, .128, .128]]
};
const coatOf = i => { const k = .80 + .42 * (i * .618 % 1), w = 1 + .16 * ((i * .381 % 1) - .5); return COATS[FIELD[i].coat].map(c => [c[0] * k * w, c[1] * k, c[2] * k / w]); };
// White marks: on the face and on each of the four legs. The builds of horse carry a blaze and socks; each horse keeps only its own.
const whiteOf = i => [.5, .45, .4, .6, .55].map((often, k) => ((i + 1) * (k * 2 + 3) * .618034 + k * .27) % 1 < often ? 1 : 0);
