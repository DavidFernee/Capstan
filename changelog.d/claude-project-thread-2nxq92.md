- Mainmast, first part: a web page engine written in Capstan (`lib/mainmast`) reads HTML and CSS, lays
  a page out and draws it, with no way to run a script or keep a cookie. It works as a browser window in the Schooner
  pilot, on pages kept inside it or picked by the person. Its window opens 172 trusted sites and no
  others, marked by a green shield. Any other needs an administrator's approval (stood in for by a button) and opens alone in a separate untrusted window
  that forgets everything when closed. In both, an address is https or nothing. It shows a
  page's own PNG, JPEG and GIF pictures, opened by Halyard. There is no network yet, and forms can't be filled in (`lib/mainmast/README.md`).
