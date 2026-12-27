- Mainmast, first part: a web page engine written in Capstan (`lib/mainmast`) reads HTML and CSS, lays
  a page out and draws it, with no way to run a script or keep a cookie. It works as a browser window in the Schooner
  pilot, on pages kept inside it or picked by the person. It starts with a list of 172 trusted sites and
  opens no others until the person turns that off; with it off or on, an address is https or nothing. There is no network yet, and pictures and
  forms are not shown (`lib/mainmast/README.md`).
