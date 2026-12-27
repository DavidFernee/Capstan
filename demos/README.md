# Capstan demos

[Browse the LinkedIn images](images/README.md)

Run these from the repository root on Linux. Start with the rig guide to check the compiler and Shroud without opening a window.

```sh
make build/capstanc
bash demos/run.sh windward
bash demos/run.sh windward open
```

The launcher builds each example separately with strict checking. It writes generated files under `build/demos/<name>/`. The default mode, `check`, runs without a display. Interactive windows require Wayland. For the first five demos, replace `open` with `web` to run the headless checks and generate a standalone HTML companion in that output directory. Open the generated HTML locally. The companions use native renders and JavaScript for interaction.

| Demo | Run | What to try |
| --- | --- | --- |
| [Windward](windward/) | `bash demos/run.sh windward open` | Switch between Enterprize and Alma Doepel, then explore each rig. The web edition includes Compare. |
| [Windward Horizon](horizon/) | `bash demos/run.sh horizon open` | Select a sail on a Keel-validated schooner and rotate through 16 bearings. Headless rendering writes 96 views and two sky tiles. Allow 400 MB. |
| [Last Light](last-light/) | `bash demos/run.sh last-light open` | Select a sail and trim with the arrows. Down releases selection. Steer through 12 of 16 gates. The browser game has its own simulation. |
| [Chartroom](chartroom/) | `bash demos/run.sh chartroom open` | Choose a sheet, jump to a detail, then drag to pan. Home resets. Compare two sheets in the browser. Historical study only, never navigation. |
| [Aldis](aldis/) | `bash demos/run.sh aldis open` | Explore six desktop sections and 16 fixture states. The browser storyboard uses the same click targets. No transport, cryptography, real identity checks or live calls. |
| [Purser](purser/) | `bash demos/run.sh purser open` | Count stores, request supplies and reconcile partial deliveries on a training ship. [Lookout design](purser/LOOKOUT.md) |
| [The Last Albatross](last-albatross/) | `bash demos/run.sh last-albatross film` | Render the 180-second film and ten-second opening with ambient sound. Omit `film` to emit just the 2,160 SVG drawings. |

## Dependencies and sources

- Use the repository's compiler build prerequisites and Bash. Browser packaging requires Python 3. Windward and Horizon use Pillow with WebP support. Last Light also needs Pillow. Last Light and Chartroom run companion checks using Node.js.
- Aldis uses ImageMagick 6 (`convert`) to read the [design artwork](../assets/branding/Aldis-Tableau.png). Its portraits and call still are sample imagery from that artwork.
- Chartroom uses Python 3, curl and ImageMagick 6. On first use it downloads about 49 MB from Wikimedia Commons, checking each scan against its SHA-256 before decoding. To run offline, prepopulate `build/demos/chartroom/` with the exact Cook.jpg, Flinders.jpg, Tasman.jpg and River.tiff scans listed in [prepare.py](chartroom/prepare.py). See [archival credits](chartroom/Sources.txt).
- The film requires Python 3, NumPy, SciPy, Cairo, librsvg, DejaVu Serif, FFmpeg with libx264 and AAC, and ffprobe. Allow 1 GB of scratch space. Capstan generates the vector animation. Cairo and librsvg rasterise it, Python synthesises ambience, and FFmpeg encodes it. The local Halyard check compiles the prototype modules together to access private decoders, tests one BMP per shot with Deadeye and checks all 18 WAV segments with Shanty. The final MP4s are decoded by FFmpeg.
- The ship diagrams are illustrative. No precise belaying plan or real-world sailing performance is implied.
## Sources and limits

- Enterprize replica, Jack Woods, https://seapainting.com/enterprize1/ and https://seapainting.com/enterprize-jib-boom/ . These descriptions identify the course, topgallant, flying jib, main gaff topsail and jib boom. The other headsail labels follow general terminology.
- Enterprize Trust, David Arblaster, https://tallships.org.au/wp-content/uploads/2019/03/2018-Conference-Report-David-Arblaster-Enterprize-Trust.pdf . Reference to shrouds.
- Alma Doepel, https://www.almadoepel.com.au/ and https://www.almadoepel.com.au/wp-content/uploads/2022/02/Alma-Doepel-Sponsorship-Prospectus.pdf . Fore course, upper and lower topsail yards, three gaffs, booms, shrouds and chainplates.
- Alma Doepel Chronicles, https://almadoepelchronicles.wordpress.com/about/ . Jib boom photographs and names of the three headsails.
- Thomas Fleming Day, On Yacht Sailing, https://www.gutenberg.org/files/45493/45493-h/45493-h.htm . General gaff rig terminology. No ship-specific belaying plan was available.
