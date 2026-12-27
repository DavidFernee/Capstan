- Shared game renderer (research): one way of drawing for every Capstan game, on the graphics card. Light, shadow, people, cloth,
  water and sky are written in Capstan (`research/keel-draw`), which sends the card a list of numbered orders and never any text.
  Capstan's exact drawing of the same list is the reference, and `tests/check.sh` compares the two. Programs name it as `drawing`.
  First Solo's picture (`research/keel-flight`) is drawn through it too: country, trees, houses, cockpit and crashes. What moves by
  itself is steadied where it now is, so its thin parts no longer fade.
