- **Shroud checks a program's actions.** `View`, `Msg` and `Ui` now carry the program's own enum of
  actions (`View<Act>`), and `views<Act>()` makes the views. A misspelled, forgotten or foreign action
  no longer compiles. Programs that used strings change `button("Save", "save")` to
  `make.button("Save", Act.Save)`; docs/SHROUD.md section 1 shows how.
- **Shroud draws faster, with the same pixels.** Runs of pixels that are covered alike are laid down
  at once, what lies outside the clip is skipped, and a finished frame takes the old one's place
  instead of being copied over it.
- **Shroud has a `long_list`**, which makes only the rows that show, and Tab now scrolls the focused
  control into view. An ordinary scroll view taller than 32,768 pixels no longer stops the program.
- **Shroud has a new look on every system.** The built-in light and dark themes have white or dark
  gray controls with 7 dp corners, one blue accent and 13 dp text, and Figtree Medium and Bold, the
  lettering of Schooner's screens, replace DejaVu Sans. Programs load
  `lib/shroud/fonts/Figtree-Medium-Latin.ttf` and `Figtree-Bold-Latin.ttf`; the DejaVu files are gone.
  Figtree has no check mark (U+2713), which now shows as an empty box. The field being typed in has an
  accent outline instead of a line below it.
- **Shroud has no password field.** `password_field()` is gone, with its dots and its accessibility
  role, because nobody signs in to a Capstan program with a password. A program that asks for one
  does not compile. The gallery's form offers a fingerprint, a face or a security key instead.
