- **Halyard opens PNG pictures.** `lib/halyard/png_read.cap` reads every colour type and depth, interlaced or
  not, with its own unpacker (`lib/halyard/inflate.cap`), written from the published formats. It gives pixels
  and nothing else: names, places, text, profiles and anything after the end are left behind. What may be
  unpacked is worked out from the picture's size first, so a small file cannot become a large one.
- **Halyard opens JPEG photos**, plain and progressive, grey and colour, the right way up
  (`lib/halyard/jpeg_read.cap`). Place, time, maker and preview pictures in the file are left behind. A grey photo whose header asks for shared-out blocks is
  read as other programs read it. Four inks,
  twelve bits and arithmetic coding are refused. `lib/halyard/still.cap` opens any of the three kinds, and
  gives a picture's size from its header alone.
- **Halyard opens GIF pictures** (`lib/halyard/gif_read.cap`); an animation gives its first.
- **Halyard opens FLAC music** (`lib/halyard/flac_read.cap`), whole or a frame at a time, up to 24 bits and
  eight channels.
- **Halyard rebuilds a picture or music from outside as a clean file** (`lib/halyard/rebuild.cap`): one strict form
  of PNG, JPEG or FLAC, written anew from what the file showed, and opened again and compared before it is given out.
- **Halyard plays WebM film with VP9 or AV1 pictures** (`lib/halyard/film.cap`), in pieces as they arrive, with skipping. A busy clip made to test it, 1280 by 720
  at 30 pictures a second, keeps up in a browser. A caller hands
  over bytes and asks for the next picture. The film's Opus sound
  comes with its time, in order and without gaps (`lib/halyard/opus_read.cap`), whether it was
  written as music, as speech at low rates, or as both. The sound may be in a
  second file (`film_open_apart`), which then serves every size of the pictures. Pictures may have 8 or 10 bits a sample.
  When a machine cannot keep up, `lib/halyard/pace.cap` says when to change to a smaller size of the film or draw it at
  half its size, and `film_rest` leaves pictures out, so that the sound goes on.
- **No file can make the PNG, JPEG, GIF, FLAC, VP9, AV1, Opus or WebM decoder fail.** For every operation in it that could stop a program, and every
  loop, `tools/hol_halyard_check.py` writes down why it cannot, and `lib/hol/halyard.cap` proves it in the HOL
  kernel: 14,134 statements. `docs/media/SECURITY-PROOF.md` says exactly what is claimed, what is trusted and
  what is left out.
- **A build can leave out VP9, AV1 or Opus**, and nothing that calls Halyard changes: `scripts/media-codecs.py` puts a stand-in
  there that answers `left_out`. `docs/media/CODEC-COMPLIANCE.json` records each codec's specification, conformance,
  licences, notices and legal review, and `docs/media/PATENT-QUESTIONS.md` sets out what a lawyer has to answer. No
  codec has been reviewed.
