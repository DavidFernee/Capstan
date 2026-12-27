- `research/keel-twin`: the nine Royal Australian Navy ship classes are drawn again after comparing each with published
  photographs. A new library file, `yard/upperworks`, makes masts, funnels, bridges and hangars from eight-cornered blocks with
  sloping sides and puts windows, louvres, panels and platforms on any side of them; it also has pole and lattice masts,
  replenishment posts, flight-deck nets, openings in the ship's side and stern doors. Decks may step. The reference renderer has
  a broken bow wave, a pale green wake and flatter paint, `photo` cleans its pictures, and rough surfaces no longer shine too
  white at a slant. A second new
  file, `yard/trappings`, adds the small things: doors, ladders, pipes, wires, boat cranes, rafts, anchors and their cables, tug
  and draught marks. A ship's side may fold, openings in it have depth, and painted steel shows plate lines, fine rust and salt. `photo` stands
  farther off and higher with a longer lens, as published photographs are taken; the renderer can keep waves standing to 14 km, choose
  wave faces by how squarely they are seen, harden its tones and make the horizon bluer, all off unless a program asks.
  Rough weather is new: `long_swell()` in `water/sea` gives long waves, `yard/heavy` lays a ship on them and throws
  spray off her bows, crests break, and rain hides the horizon and wets her decks; `photo` views 5 to 7 show it. Crew tables up to 48 MB are read.
  Their crews are the people every Keel program shares, from `people/on_feet`, `people/on_deck` and `people/company.sh`: each stands,
  walks or looks out by the shared rules. They wear today's working dress in grey camouflage of our own, or a flight deck team's
  coloured jerseys, vests and helmets on Canberra, all cut from the shared clothes, with no badges or lettering.
  Gun housings have their real outlines, moulded and rounded on the Anzac class (`round_turret`) and of flat plates on the Hobart class,
  and lettering on a casing has joined corners and a shadow.
