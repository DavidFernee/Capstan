# Shroud: a GUI library written in Capstan

On a ship, the shrouds are the rigging that holds the mast up. Shroud is Capstan's library for
graphical user interfaces: one codebase for Windows, macOS and Linux (and later iOS, Android and
the web). It is written entirely in Capstan, so every guarantee the language gives applies to the
whole interface stack, including font parsing, text, layout, drawing and input.

The aim is to equal or better WinUI 3, SwiftUI, Qt and Flutter. Section 7 compares Shroud with
each of them honestly, including where it is still behind. Section 8 is the plan to close those
gaps.

## 1. The model

An interface is a value, rebuilt from the application's state whenever that state changes, as in
SwiftUI, Flutter and Elm. A program lists its own **actions**, everything a person can ask of it,
and gives each a name:

```java
data enum Act { Name, Delete, Create }

impl ActionName<Act> for Act {
    string name(Act self) {
        match (self) {
            case Name { return "name"; }
            case Delete { return "delete"; }
            case Create { return "create"; }
        }
    }
}
```

`Views<Act>` makes the program's views, which are refined with chained modifiers:

```java
View<Act> view_of(Model m) {
    Views<Act> make = views<Act>();
    return make.column().spacing(12).padding(24)
        .add(make.text("Create an account").font_size(24).bold())
        .add(make.text_field(Act.Name, m.name, "Display name").label("Display name"))
        .add(make.row().spacing(8)
            .add(make.spacer())
            .add(make.button("Delete account", Act.Delete).danger())
            .add(make.button("Create", Act.Create).accent()));
}
```

Widgets never call back into application code. An interaction produces a **message**: one of the
actions, plus an int or untrusted text. The application's `update` decides what each means:

```java
void update(Model m, Msg<Act> msg) {
    match (msg.action) {
        case Name { m.name = msg.text; }                       // Tainted: what the user typed
        case Create {
            if (let ok = validate_ident(m.name)) { ... }       // the only way to trust it
        }
        case Delete { ... }
    }
}
```

The compiler checks every action. A misspelled one, one of another program, or a text in its place
is refused where the view is made, and an `update` or a `name` that leaves one out is refused too.
An action may carry a number of the program's own, such as `Open(int row)`. Shroud compares names to
notice that a guarded control now does something else (section 5), so two actions must not share a
name, and an action's name should hold what it carries. A program with no controls uses
`views<NoAction>()`.

A list of thousands of rows is a `long_list`. It makes only the rows that show, and one on each
side, so it costs what a screenful does. Every row has the same height:

```java
fn(int) -> View<Act> row = |int i| -> View<Act> { return make.button(names[i], Act.Open(i)).key(ids[i]); };
form.add(make.long_list(names.len(), 36, row).key("people").grow(1));
```

A row that is scrolled out of view is forgotten, and the keyboard focus with it.

The application owns the loop. Each turn it renders a view, hands the pixels to the platform, and
feeds the platform's input events back:

```java
Ui<Act> ui = new_ui<Act>(font, bold, light_theme(), 800, 600, 256);   // 256 = 100% scale
ui.render(view_of(model), now_ms);
List<Msg<Act>> msgs = ui.handle(event);
```

## 2. Why Shroud draws every pixel itself

There are two ways to build a cross-platform toolkit. One wraps each platform's native controls,
as wxWidgets, SWT and early Xamarin did. The other draws everything itself and asks the platform
only for a window, input and a place to put pixels, as Flutter, Qt Quick and every game engine
do. Shroud takes the second approach, for three reasons:

1. **Identical behaviour everywhere.** The same layout, the same text breaking and the same
   pixels on every operating system. Rendering uses only integer arithmetic (Capstan has no
   floating point, and Shroud does not need it), so a frame renders to the same bytes on any
   processor and compiler. The test suite checks this with golden SHA-256 hashes of whole frames,
   on Linux with GCC and Clang and on macOS.
2. **The dangerous code stays in Capstan.** The parts of a GUI that handle untrusted data are font
   parsing, text decoding, image decoding and layout of untrusted text. In C and C++ toolkits
   these parts have a long record of exploited memory-corruption bugs: FreeType CVE-2020-15999
   (exploited in the wild through Chrome), Windows ATMFD CVE-2015-2426, Apple's font parser
   CVE-2015-1155, and the ImageIO and Skia image-decoder chains behind several zero-click
   attacks. In Shroud all of this is Capstan code, where those bugs become safe stops, or, as the
   font parser is built, are refused before they happen. Whole-file bounds checks do not yet
   enforce every table's declared span; see the font-parser residual risk below.
3. **Small platform layers.** Each operating system needs only an *embedder* that opens a window,
   presents a pixmap, delivers input events and publishes the accessibility tree. That is a few
   hundred lines per platform rather than a toolkit's worth of wrappers.

## 3. Architecture

```
   application: Model ── view_of() ──► View tree           update(Model, Msg)
                                          │                       ▲
   Shroud (Capstan)                   layout (flex, constraints)  │ messages
                                          │                       │
                       ┌──────────── Laid tree ────────────┐      │
                       ▼                                   ▼      │
                 paint: theme, widgets            accessibility tree, checks
                       │                                   │      │
                 rasteriser ◄── glyph masks ◄── TrueType   │   input: hit testing,
                       │                       parser      │   focus, keyboard, guards
                       ▼                                   │      ▲
                 Pixmap (premultiplied RGBA)                │      │
   ────────────────────┼───────────────────────────────────┼──────┼──── platform embedder
                       ▼                                   ▼      │
          Windows: DXGI swap chain     UI Automation      Win32 messages, TSF
          macOS:   CALayer / IOSurface NSAccessibility    NSEvent, NSTextInputClient
          Linux:   Wayland wl_shm      AT-SPI (D-Bus)     Wayland seat, text-input-v3
          today:   PNG files           JSON               scripted events (tests, examples)
```

## 4. What exists now (S0)

| File | What it does |
|---|---|
| `lib/shroud/geom.cap` | Fixed-point geometry: 1/256-pixel coordinates (`FX`), rectangles, insets, Flutter-style constraints, integer square root |
| `lib/shroud/color.cap` | 32-bit ARGB colours, premultiplied compositing with exact integer rounding, WCAG 2.2 relative luminance and contrast ratios |
| `lib/shroud/path.cap` | Vector paths (lines, quadratic and cubic Béziers), rounded rectangles, ellipses, rings, and flattening with a bounded number of segments |
| `lib/shroud/raster.cap` | Bounded frame display-list recorder and software executor; immutable-by-contract rectangle, flattened-path, glyph-mask and blend commands with clip/opacity snapshots and command/geometry/mask budgets; anti-aliased scanline rasteriser (16 sub-scanlines, exact horizontal coverage), nonzero and even-odd rules, solid and linear-gradient paints, rectangular clip stack, fast exact axis-aligned rectangles, runs of pixels that are covered alike laid down at once, shapes outside the clip skipped, and pre-allocation pixmap bounds of 16,384 pixels per side and 16,777,216 pixels total |
| `lib/shroud/png.cap` | PNG encoder (CRC-32, Adler-32, stored DEFLATE) for screenshots and golden tests; raw RGBA scanlines capped at 4 MiB, with output blocks streamed into the final PNG buffer |
| `lib/shroud/ttf.cap` | TrueType parser: `cmap` formats 4 and 12, `hmtx`, simple and composite `glyf` outlines with transforms, and a glyph cache. Resource bounds include a 32 MiB font, 4,096 points per glyph, composite depth 8 / 64 parts, aggregate 16,384 points / 256 components per root glyph, 4,096 cached glyphs, 262,144 pixels per glyph mask and 1,048,576 cached alpha pixels per font. The SFNT directory, `cmap` subtables, `loca` entries and `hmtx` reads are constrained to validated table spans. Composite glyph component arguments, transforms and instructions are checked against each glyph's own `loca`-delimited span. |
| `lib/shroud/text.cap` | Strict UTF-8 decoding (maximal-subpart replacement, as Unicode specifies), safe display of untrusted text, measuring, glyph drawing at quarter-pixel positions, and line wrapping |
| `lib/shroud/view.cap` | Views and modifiers: text, user text, button (standard, accent, subtle, danger), row, column, stack, spacer, checkbox, radio, switch, text field, password field, slider, progress bar, divider, box, scroll view, long list; made by `Views<M>` for a program whose actions are `M` |
| `lib/shroud/theme.cap` | Light and dark themes, one look on every system, each checked against WCAG 2.2 contrast |
| `lib/shroud/layout.cap` | One-pass constraint layout: flex rows and columns with grow factors, alignment, space-between, stacks, vertical scroll views, size limits, padding, high-DPI scaling, and pixel snapping |
| `lib/shroud/paint.cap` | Draws every widget in every state (hover, pressed, focused, disabled, checked), focus rings after keyboard use, and scroll bars |
| `lib/shroud/ui.cap` | The window: rendering, hit testing against the frame the user saw, pointer and wheel input, keyboard navigation (Tab and Shift+Tab, Enter, Space, arrows, Home, End, Page Up and Page Down), text editing on UTF-8 boundaries, and activation guards |
| `lib/shroud/a11y.cap` | The accessibility tree (roles, names, values, states, bounds) as JSON, and accessibility checks |
| `lib/shroud/wayland_client.cap` | The first platform embedder (S1, Linux/Wayland): registry, xdg-shell window, `wl_shm` buffers, pointer input, activation, resize and close, all in Capstan over the host-I/O builtins ([SHROUD-LINUX-HOST.md](SHROUD-LINUX-HOST.md)) |
| `lib/shroud/host_errors.cap` | Stable error codes of the host-I/O builtins |
| `lib/shroud/fonts/` | Figtree Medium and Figtree Bold, the lettering of Schooner's screens, subset to Latin (about 17 KB each) by `subset.py` there, under the SIL Open Font License 1.1 |

`examples/shroud/window.cap` opens a real window on Linux under Wayland and runs a small form in it.
`examples/shroud/gallery.cap` shows every control in a small form, driven by a script of input
events. It writes each frame as a PNG, in both themes, plus the accessibility tree.

## 5. Security: what Shroud does that other toolkits do not

| Threat | Shroud |
|---|---|
| Untrusted input used as trusted data (CWE-20) | Every text field yields `Tainted`. The compiler makes the application validate it (`validate_ident`, `validate_int`, ...) before it can become trusted text, a file name or a query. No other toolkit types user input. |
| Deceptive text (CWE-451; Trojan Source, CVE-2021-42574) | `user_text()` and text fields show bidirectional overrides and isolates, zero-width characters, controls, BOMs and tag characters as a visible mark, so `invoice‮fdp.exe` cannot pass for `invoiceexe.pdf`. This conservative fallback can replace valid joiner, emoji and line-break semantics; full Unicode bidi, segmentation and shaping are not implemented. The program's own text keeps these code points. |
| Accessibility text spoofing | The accessibility tree preserves the original `Tainted` names and non-secure values; JSON reports bidi formatting controls and malformed UTF-8 maximal subparts separately with scalar positions and byte spans. JSON escaping replaces malformed UTF-8 bytes with U+FFFD. Password values remain hidden. Annotations are not a complete Unicode security classifier, and the JSON field does not prove that a platform bridge exposes them to assistive technology. |
| Clickjacking and tap-jacking (CWE-1021) | A `guarded()` control, and every `danger()` button, has a 500 ms activation delay after it appears, moves, reappears, or changes its action or visible identity. The delay is measured only against the monotonic clock advanced by `render()`; an input event's timestamp cannot advance or satisfy it. The platform adapter must therefore supply a monotonic render clock from the trusted window system. Input is matched against the last rendered frame. This mitigates some deceptive repositioning/reappearance patterns and future-dated event attempts; it is not a complete defence against arbitrary overlays or synthetic events. The headless library cannot authenticate event provenance, prove that pixels were displayed, or establish that a human saw the control. |
| Password exposure (CWE-200, CWE-549) | `password_field()` draws dots and never lays out the text. The accessibility tree reports only its length, and the role `password` lets screen readers and remote-access tools treat it as protected. |
| Memory corruption in font parsing (CWE-125, CWE-787) | Every file read is bounded; SFNT directory and `cmap`, `loca`, `hmtx` accesses are constrained to validated table spans. Simple and composite glyph reads are constrained to each `loca`-delimited glyph record, including component arguments, transforms and instructions. Malformed-font corpus tests run under ASan+UBSan. |
| Resource exhaustion (CWE-400, CWE-674, CWE-789) | Pixmaps are rejected before allocation unless each side is at most 16,384 and total area is at most 16,777,216 pixels (division-based check avoids multiplication overflow). Fonts are limited to 32 MiB and the parser retains the original Tainted byte string without expanding it into a `List<int>`; each glyph to 4,096 points, depth 8 and 64 local components; each root composite traversal to 16,384 aggregate points and 256 aggregate components; each glyph mask to 262,144 pixels; and each font cache to 4,096 glyphs / 1,048,576 alpha pixels. Text inputs over 1 MiB are rejected rather than silently truncated; text-field values have a 64 KiB limit, and a 2 MiB aggregate budget across each view tree's text, value, action, key, label and hint strings is checked before per-view layout decoding/allocations. A second per-frame budget caps rendered lines at 131,072, enforced before line-index appends for explicit newlines and soft wraps; an explicit `max_lines()` limit truncates before generating excess entries. PNG export caps raw RGBA scanlines at 4 MiB and streams stored DEFLATE blocks into the final PNG buffer. The display-list recorder and executor additionally enforce a 67,108,864-byte logical retained-payload budget (including conservative command-record, flattened-segment and mask-pixel charges) and a 67,108,864-unit per-frame validation/raster-work budget before scratch allocation; work accounting includes two full-surface copy passes, clipped rectangle pixels, path row/sub-scanline/sort work and mask validation/replay passes. Rendering occurs on a private pixmap and commits only after all commands complete, so a failed frame cannot partially alter the destination. This requires up to one extra pixmap of temporary memory and is an admission-control estimate, not a wall-clock or process-wide CPU guarantee. These limits do not constitute a process-wide heap or cross-frame CPU budget; the host must budget surfaces, fonts, frames and accessibility snapshots together. |
| Smuggled line breaks | Text typed or pasted into a one-line field loses its control characters, so a paste cannot add a newline to a value written to a log or header. |
| Inconsistent rendering hiding content | Deterministic integer rendering: what a test sees is exactly what a user sees, on every platform. |
| Duplicate widget identities (hit-test confusion) | Duplicate explicit `View.key()` values are assigned distinct per-frame laid-out IDs, and the duplicate is reported by `a11y_problems()`. This prevents `hit_id()` and `find_laid()` from resolving the same hit to different widgets. Applications should still provide unique stable keys; the diagnostic does not make duplicate-key state retention meaningful. |

Planned (section 8): `SecureField` producing `Secret` values, screen-capture protection for
windows that show secrets, taint-aware clipboard (pasted text is `Tainted`, copying from password
fields is impossible), protective markings (PSPF classification banners) as a built-in widget,
and isolation of each platform embedder's vendor libraries (DESIGN-MAP v0.10).

## 6. Accessibility is checked, not optional

Toolkits that draw their own widgets must describe them to assistive technology themselves.
Flutter showed that this can be done well, and that it is easy to leave out. In Shroud:

- **Every frame has an accessibility tree** with roles, names, values, states and bounds. Bounds are clipped to the window, and descendants of a scroll view are clipped to that viewport; fully clipped controls are omitted so assistive technology does not navigate to off-screen content. The
  embedders translate it into UI Automation (Windows), NSAccessibility (macOS) and AT-SPI
  (Linux). Plain layout containers are flattened, as screen readers expect.
- **Logical text is retained.** Ordinary untrusted names and non-secure field values remain
  `Tainted` in the tree. The JSON serializer adds separate annotations for bidi formatting
  controls and malformed UTF-8 maximal subparts, including scalar positions and source byte
  spans; secure values are never included. This is not a complete Unicode security classifier
  or proof that platform bridges expose annotations to assistive technology.
- **Everything works from the keyboard.** Tab and Shift+Tab move through controls in reading
  order and skip disabled ones. Enter and Space activate. Arrow keys and Home, End, Page Up and
  Page Down adjust sliders. The focus ring appears after keyboard use and disappears after
  pointer use, as on every desktop platform.
- **Problems are reported.** `a11y_problems()` lists controls with no accessible name, targets
  smaller than 24 dp (WCAG 2.5.8), and any text drawn below 4.5:1 contrast (WCAG 1.4.3, measured
  against the actual background while painting). A text field's placeholder (`hint`) is not its
  accessible name: give every field a persistent `.label(...)`, because placeholders disappear as
  soon as the user types and are not a substitute for a programmatic label.
  `theme_problems()` checks every colour pair a theme uses, including control boundaries and
  focus indicators at 3:1 (WCAG 1.4.11). The tests
  require both built-in themes to pass, and a project can make an empty report a release
  condition.

## 7. How Shroud compares

| | WinUI 3 | SwiftUI | Qt 6 | Flutter | Shroud today |
|---|---|---|---|---|---|
| Platforms | Windows | Apple only | Windows, macOS, Linux, mobile, embedded | Windows, macOS, Linux, iOS, Android, web | Headless (PNG), and a first Linux/Wayland window (pointer only). Keyboard, then Windows and macOS, are next (S1) |
| Language memory safety | C# app; C++ framework | Swift app; Objective-C, C++ framework | C++ | Dart app; C++ engine (Skia/Impeller) | Capstan throughout, including fonts and rasterising |
| Untrusted input typed | No | No | No | No | Yes (`Tainted`) |
| Deceptive-text defence | No | No | No | No | Yes |
| Clickjacking guard | No | No | No | No | Yes |
| Declarative UI | XAML (markup) | Yes | QML | Yes | Yes |
| Deterministic, pixel-identical rendering on every platform | No | No | No | Close (Skia), not guaranteed | Yes, tested |
| Accessibility checks built in | Accessibility Insights (separate tool) | Xcode audits | No | Partial (guideline tests) | Yes, in the library and its tests |
| GPU rendering | Yes | Yes | Yes | Yes | Not yet (S3) |
| Complex scripts, bidi, shaping, IME | Yes | Yes | Yes | Yes | Not yet (S2); Latin text and UTF-8 today |
| Widget breadth | Very wide | Wide | Very wide | Very wide | 17 widgets (S4 to widen) |
| Animation | Yes | Yes | Yes | Yes | Not yet (S3) |
| Visual designer, hot reload | Yes | Previews | Qt Design Studio | Hot reload | Not yet (S6) |

Honestly stated: today Shroud is a strong foundation, not yet a replacement. Its correctness and
security are ahead of all four. Its reach (platforms, scripts, widgets, GPU, tools) is behind.
The roadmap closes that gap without giving up the first.

## 8. Roadmap

Each stage keeps the suite green, adds its own differential tests and fuzzing, and ships usable
on its own.

### S0: Foundations (done in this change)
Rasteriser, TrueType, text, layout, sixteen widgets, input, focus, accessibility tree and checks,
themes, headless driver, golden-frame tests.

### S1: Platform embedders (needs v0.6 capability I/O and the T6 system-call layer)
- **Linux, Wayland first.** The Wayland protocol is a documented wire format over a Unix socket,
  so the client can be written entirely in Capstan: `wl_shm` buffers, `xdg-shell` windows,
  `wl_seat` input, `fractional-scale`, `text-input-v3`, clipboard. X11 follows the same way
  (XCB wire protocol). AT-SPI is D-Bus, also a wire protocol.
- **Windows.** Win32 window and message loop, presentation through a DXGI swap chain (or GDI),
  UI Automation provider, Text Services Framework for input methods, per-monitor DPI. As the
  DESIGN-MAP notes, Windows programs must reach the kernel through system libraries. Their
  results are treated as untrusted, and the calls are confined to one small, audited module
  (later an isolated process, v0.10).
- **macOS.** NSWindow and NSView with a CALayer backed by an IOSurface, NSAccessibility,
  NSTextInputClient, Retina scaling. The same rule applies to Apple's system libraries.
- Damage tracking, so each frame redraws only what changed; vsync-paced frames; multiple
  windows; drag and drop; file dialogs through the platform's portal or picker, with `Tainted`
  paths.

### S2: World-class text
- OpenType shaping in Capstan (GSUB, GPOS, kerning, ligatures, marks): a HarfBuzz equivalent,
  differentially tested against HarfBuzz on large corpora.
- Unicode bidirectional algorithm (UAX #9), line breaking (UAX #14), grapheme clusters (UAX #29),
  tested with Unicode's own conformance files.
- CFF and CFF2 outlines (.otf), variable fonts, colour emoji (COLR v1), font fallback, and system
  fonts on each platform (`Tainted` files, so the hardened parser matters more).
- Input methods (composition, candidate windows) for Chinese, Japanese, Korean and Indic scripts.
- Multi-line text editing, selection, undo, and a rich-text editor.

### S3: Rendering and motion
- A GPU backend (Vulkan, Metal, Direct3D 12, or WebGPU) behind the same scene interface, with
  the software rasteriser kept as the reference that GPU output is compared against.
- Image decoders in Capstan (PNG, JPEG, WebP, AVIF), each fuzzed and differentially tested. These
  are among the most attacked components on every platform.
- SVG icons, shadows and blur, transforms, clips with rounded corners, opacity layers.
- Animation: implicit animations and springs, at 120 Hz, using integer time.

### S4: Widget breadth
Grids and lists with rows of different heights (`long_list` has rows of one height), data tables with sorting and editing, tree views, tabs, menus and
menu bars, context menus, dialogs, popovers and tooltips, combo boxes, date and time pickers,
navigation views, toolbars, split views, charts, and the platform-adaptive styles users expect
on each operating system (Fluent on Windows, Apple's look on macOS).

### S5: Application structure
Done: `View<M>` with the application's own actions, checked exhaustively by `match`. Next: async
effects (network, files) as messages through tasks and channels; state restoration; navigation and
routing; undo and redo.

### S6: Tooling (with IDE Phase B)
Live preview in the Capstan IDE, a view inspector with the accessibility tree and contrast
overlay, golden-image review tools, hot reload, and a visual designer that writes ordinary
Capstan.

### S7: Assurance and government use
- Conformance with WCAG 2.2 AA, EN 301 549 and Section 508, checked with real screen readers
  (Narrator, NVDA, JAWS, VoiceOver, Orca).
- Internationalisation and localisation: plural rules, number and date formats, right-to-left
  layout mirroring.
- For government and defence (DESIGN-MAP section 9): protective-marking banners (PSPF) as a
  built-in widget, windows that refuse screen capture when they show secrets, a `SecureField`
  that yields `Secret`, session-lock integration, and an audit log of security-relevant UI
  actions.

### S8: Mobile and web
iOS and Android embedders (touch, gestures, safe areas, platform accessibility), and the web
through the WebAssembly backend (T10) drawing to a canvas, with a DOM accessibility mirror.

## 9. Testing

`tests/shroud/check.py` runs in every suite run (`tests/run.sh`, section "shroud"), with warnings
as errors and again under AddressSanitizer and UndefinedBehaviorSanitizer:
`tests/shroud/check_frame_budget.py` also runs in the normal and sanitizer paths to verify
the exact 2 MiB aggregate view-tree text boundary, fail-closed one-byte overflow, cycles,
nesting depth and view-count limits.
`tests/shroud/check_frame_line_budget.py` verifies the exact 131,072-line boundary,
one-line-over rejection across multiple views, soft wrapping, explicit line truncation
and peak GC heap under normal and ASan+UBSan runs.
`tests/shroud/check.py` also runs the 29-assertion resource-budget fixture: it checks exact pixmap-area boundaries, per-glyph and per-font cache limits, and a recursive composite glyph whose 325 aggregate component visits exceed the 256-component root budget. A separate executable confirms a 16,781,312-pixel request exits before allocation. These checks run in both normal and ASan+UBSan paths.

- **behaviour**: over 14,000 assertions on layout, buttons, guards, keyboard and focus, text editing,
  untrusted text, accessibility, themes, scrolling, compositing and high-DPI scaling
  (`tests/shroud/behaviour.cap`);
- **rasteriser**: 200 random polygons compared pixel by pixel with their exact area coverage,
  computed independently by polygon clipping (worst error 8/255, mean 0.03/255);
- **raster scenes**: 1,500 made-up scenes (solid and gradient fills, both fill rules, clips, opacity,
  masks, shapes partly out of view) whose pixels must be those that the rasteriser gave when it
  worked out each pixel by itself (`tests/shroud/raster_scenes.cap`);
- **actions**: five mistakes in a program's actions, each of which the compiler must refuse;
- **fonts**: glyph index, advance and outline bounds of every character in both fonts compared
  with fontTools (recorded in `tests/shroud/fonts.expected`, and recomputed when fontTools is
  installed);
- **UTF-8**: 3,000 random and edge-case byte strings decoded as Python decodes them;
- **PNG**: chunks, CRCs and every pixel checked with zlib;
- **font fuzzing**: 300 damaged fonts (random bytes, truncation, hostile table offsets, damaged
  glyphs, cmap, loca and headers, self-referencing composites). Each must be refused or drawn
  without a stop;
- **golden frames**: the gallery's six frames and two accessibility trees must have the
  recorded SHA-256 hashes, on every platform and compiler.

## 10. Known limitations of S0

- One platform embedder so far, Linux/Wayland, without keyboard, text input, clipboard, accessibility bridge or fractional scaling ([SHROUD-LINUX-HOST.md](SHROUD-LINUX-HOST.md)). Elsewhere interfaces render to PNG and are driven by scripted events.
- Latin text only in practice: no shaping, kerning, bidi or input-method composition. Other
  scripts display only if the font has the glyphs, without shaping.
- One font family, bundled. TrueType outlines only; no hinting.
- Rectangular clips only; no images, shadows, transforms or animation.
- Identity across rebuilds is by position unless a view is given a `key()`. Give keys to
  controls in lists that change.
- Function and type names share Capstan's single namespace until v0.5 brings module
  visibility, so a program using Shroud cannot also define its own `Rect`, `View` or `text()`.
