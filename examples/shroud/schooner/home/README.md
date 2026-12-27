# Schooner for the home

A working mock-up of the screens of a house that Schooner runs, one for the wall and one for a phone. No house, shop, device or model
is connected. The people, prices and readings are invented. The design is [docs/schooner/HOME.md](../../../../docs/schooner/HOME.md).

`sh web/build.sh` makes `build/schooner-home.html`, one page. `sh build.sh OUT` draws stills. `sh check.sh` does 48,000 random things,
including ones no screen offers, and checks after each that no door was unlocked, order placed, camera watched, routine
started, or guest or device let in without Yes and the right finger. All need `make build/capstanc`; the page needs `pip install ziglang`, and the stills need Pillow.
The rules' own tests are in the test suite; this mock-up is not.

- `lib/home/house.cap` holds who may do what. Nothing here can go round it.
- `stock.cap` is the invented house. `home.cap` is what each touch does, and Mate.
- `house.cap` draws the house, and `screens.cap` everything else. The panel is the same on the wall and on a phone.
- The harbour, pens, fonts and the browser stand-in for the runtime are the desktop pilot's (`../pilot`, `../kit.cap`). The stand-in
  carries none of Capstan's assurance.

**Mate's understanding is a stand-in.** Capstan AI can't follow requests yet, so `home.cap` looks for words from a short list. Whatever it
makes of them, it holds a `MateEnd` and nothing more.

**The gold button** has a fingerprint reader in it. On the page, you choose whose finger it is.
