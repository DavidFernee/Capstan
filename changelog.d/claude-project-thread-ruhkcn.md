- **Shroud checks a program's actions.** `View`, `Msg` and `Ui` now carry the program's own enum of
  actions (`View<Act>`), and `views<Act>()` makes the views. A misspelled, forgotten or foreign action
  no longer compiles. Programs that used strings change `button("Save", "save")` to
  `make.button("Save", Act.Save)`; docs/SHROUD.md section 1 shows how.
- **Shroud draws faster, with the same pixels.** Runs of pixels that are covered alike are laid down
  at once, what lies outside the clip is skipped, and a finished frame takes the old one's place
  instead of being copied over it.
- **Shroud has a `long_list`**, which makes only the rows that show, and Tab now scrolls the focused
  control into view. An ordinary scroll view taller than 32,768 pixels no longer stops the program.
