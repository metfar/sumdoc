# SumDoc 0.3.2.10

SumDoc is a collection of small document-conversion tools joined into one Unix-style multicall program.

A single executable can behave as `image2text`, `image2ansi`, `image2braille`, `text2image`, `png2webp`, `webp2png`, `pdf2png`, `pdf2txt`, `png2text`, `clipinfo`, `clipbesttype`, `clip2md`, `clip2png`, `clip2rtf`, `md2html`, `html2md`, `md2pdf`, or `tableconvert` / `tablequery`, depending on the name used to invoke it. The design follows the same practical idea used by multicall programs such as BusyBox: one maintained core, many simple command names.

No useful program should disappear on a beach of scattered grains. SumDoc ties those grains together so that the tools can be installed, documented, tested, shared, and improved as one project.

## Parallel document editing (0.3.2.10)

`sumweld` 0.1.0a1 is now part of SumDoc (`sumdoc.sumweld`). The optional interactive editor supports parallel reading, reference-based comparison, cell editing, difference transfer and explicit saves in SUM TUI/GUI. Install `sumdoc[weld]` or `sumdoc[weld-gui]` using the consolidated SUM dependencies.

```sh
sumdoc sumweld file-a.txt file-b.txt
sumweld --compare a.py b.py c.py
sumweld --gui file-a.txt file-b.txt
```

See [SUMWELD.md](SUMWELD.md) for migration, controls, dependencies and verification limits.

## Mathematical formulae (0.3.2.9)

`sumFormulae` is a reusable mathematical presentation engine in `sumdoc.sumFormulae`, also available as a multicall tool (`sumdoc sumFormulae`, `sumFormulae`, or `sumformulae`). Unicode is the default; ASCII and Braille are optional renderers. Convert between supported subsets of LaTeX, StarMath and Presentation MathML without symbolic simplification. Natural notation is supported as an input with limited conversion coverage.

```sh
sumFormulae 'e^(iπ)+1=0'
sumdoc sumFormulae --input starmath '{sin x} over x'
sumFormulae --convert latex --input starmath '{sin x} over x'
```

See [SUMFORMULAE.md](SUMFORMULAE.md) for installation, API, pipelines and limitations.

## Clipboard behaviour in 0.2.9

Clipboard MIME discovery now has a bounded timeout and **Paste Special** builds its menu from advertised formats without reading rich payloads first.  This keeps right-click menus responsive on X11 while preserving Markdown/HTML/RTF/image conversion when the user actually selects an operation.

## Role inside SUM

SumDoc is the document/content layer that sits above the individual SUM applications.  Its job is to understand content, convert it between useful representations, build searchable help material, and provide one reusable document model to the rest of the ecosystem.

The operating-system transport and the visual presentation remain separate concerns: `sumGUI` owns native clipboard/session integration, while `sumTUI` and `sumGUI` provide viewers such as the reusable `HelpBrowser`.  SumDoc owns what the content *means* and how it can be transformed.

```text
                         sumDOC
                document/content layer
                           │
        ┌──────────────────┼──────────────────┐
        │                  │                  │
      import            transform          explore
        │                  │                  │
 Markdown / HTML      HTML / PDF / DOCX    HelpBrowser
 RTF / images         Markdown / helpdb     search/index
 clipboard content         │                  │
        │                  └────────┬─────────┘
        └───────────────────────────┘
                           │
                    SUM applications
```

Markdown is the preferred editable interchange format for textual documentation.  Rich clipboard formats such as HTML or RTF can be normalized to Markdown; Markdown can then be published as styled HTML, exported to other document formats, or compiled to `.helpdb` for fast runtime help.  Images remain binary assets and can be referenced from Markdown when a document-oriented application pastes them.

This keeps application code small.  A terminal, editor, IDE, BASIC environment, or future SUM application should not need its own RTF parser, Markdown converter, clipboard-type policy, or help compiler.

## SUMTAB native table format

SUMTAB is the native SUM tabular interchange/cache format. It is UTF-8, preserves a portable schema and index definitions, and remains simple enough to implement directly in sumBASIC. Type and schema authority lives above individual language runtimes in `sumCore`; SumDoc owns the document codec, conversion tool, and lightweight query console.

SUMTAB uses **pipe (`|`) fields and LF records by default** so tables remain easy to inspect in a terminal. A fixed bootstrap line such as `SUMTAB1 FS=7C RS=0A` declares both bytes before parsing begins. `--fs`/`--field-separator` and `--rs`/`--record-separator` accept named ASCII aliases such as `pipe`, `us`, `lf`, `rs`, and `nul`, or hexadecimal `0xNN`. Readers also accept the earlier `SUMTAB|1` framing.

`tableconvert` converts supported formats through the common SUM table model:

```sh
sumdoc tableconvert data.csv data.sumtab
sumdoc tableconvert data.csv data-tabs.sumtab --fs tab
sumdoc tableconvert data.csv data-raw.sumtab --fs us --rs rs
sumdoc tableconvert data.sqlite data.sumtab --table customers
sumdoc tableconvert data.sumtab data.sqlite --table customers
sumdoc tableconvert legacy.dbf legacy.sumtab
sumdoc tableconvert data.sumtab export.dbf --profile auto
```

When the output is omitted, a non-SUMTAB input is converted to a sibling `.sumtab` file. `--profile` defaults to `auto`; the DBF writer currently selects the broadly compatible dBASE III record profile when the schema is representable. SQLite index definitions are stored as portable SUMTAB metadata and regenerated on export; native database/index files themselves are not embedded in SUMTAB.

Conversions are cached under the XDG cache directory (normally `~/.cache/sumdoc/tableconvert`). If the source and conversion options have not changed, SumDoc reuses the existing result. If the source changes but the target still matches the previous cached product, the target is refreshed automatically. A target modified outside SumDoc is never silently overwritten; use `--force` deliberately.

A directory can also be used as a SUMTAB catalog. First-level directories are schemas, so `HR/DEPARTMENTS.sumtab` is queried as `HR.DEPARTMENTS`:

```bash
sumdoc tablequery catalog
# then: list / show HR / describe HR.LOCATIONS / select ...
sumdoc tablequery catalog -e "select * from HR.DEPARTMENTS where MANAGER_ID > 200"
```

The query console is read-only and uses Python's standard-library SQLite engine in memory; SUMTAB remains the persistent storage format.

CSV/TSV, gzip-compressed CSV/TSV, SQLite and core DBF conversion use the Python standard library. Parquet is an optional backend loaded only when requested. FST input uses the optional native `fstio` backend; RDS remains reserved for a future native backend. Neither format is routed through Rscript.

## Help database model

SumDoc owns the editable Markdown ↔ `.helpdb` conversion used by SUM help systems.  Version 0.2.7 preserves punctuation inside individual Notes bullets while continuing to split comma-separated `See also` and `Aliases` entries.  Runtime UIs may consume compiled `.helpdb` files without depending on SumDoc itself.

## PDF conversion backends

`pdf2png` uses **pypdfium2** (PDFium) for page rendering, while `pdf2txt`
uses **pdfminer.six** for text and structured extraction. Install the PDF
extras with `python -m pip install "sumdoc[pdf]"`. The PDFium binary
distribution carries separate third-party license notices, which must be
respected when redistributing bundled executables. OCR uses separate optional
dependencies (`sumdoc[ocr]`).

## License

SumDoc is free software released under the GNU General Public License, version 2 or, at your option, any later version. See [LICENSE](LICENSE).

## Tools

| Tool | Purpose | Aliases |
|---|---|---|
| `help` | Explore Markdown, `.helpdb`, or a Markdown directory with the SUM HelpBrowser. | — |
| `image2text` | Render raster images as ASCII or DOS/Spectrum-style Unicode blocks. | `image2ascii` |
| `image2ansi` | Render raster images as true-color, 256-color, or 16-color ANSI half blocks. | — |
| `image2braille` | Render raster images as Unicode Braille, optionally with ANSI color. | — |
| `png2webp` | Convert PNG images to WebP, individually or in batches. | `image2webp` |
| `webp2png` | Convert WebP images to PNG, individually or in batches. | `image2png` |
| `pdf2png` | Render PDF pages as 300 or 600 DPI PNG files. | — |
| `pdf2txt` | Extract text, HTML, XML, or tagged data from PDF files. | `pdf2text` |
| `png2text` | Extract Markdown text, code, or tables from images using OCR. | `png2md`, `image2md` |
| `lessans` | Browse ANSI/true-color text with scrolling and searching. | — |
| `md2rich` | Render Markdown with Rich, including interactive scrolling on a terminal. | `lessrich`, `markdown2rich` |
| `markdown2helpdb` | Compile editable Markdown into a versioned SUM help database. | `md2helpdb` |
| `helpdb2markdown` | Reconstruct editable Markdown from a SUM help database. | `helpdb2md` |
| `clipinfo` | Show the active clipboard backend and advertised MIME/TARGET formats. | `clipboard-info` |
| `clipbesttype` | Select the richest compatible clipboard representation. | `clipboard-best` |
| `clip2md` | Convert Markdown, HTML, RTF, or plain clipboard text to Markdown. | `clipboard2md` |
| `clip2png` | Save clipboard image data as PNG. | `clipboard2png` |
| `clip2rtf` | Compatibility saver for RTF/HTML/Markdown/plain clipboard content. | `clipboard-save` |
| `text2image` | Render text as PNG; stdin/clipboard input is recommended for secrets. | `writeOnImage`, `writeonimage` |
| `md2html` | Convert Markdown or preformatted terminal text to HTML. | `markdown2html` |
| `html2md` | Convert HTML to Markdown. | `html2markdown` |
| `md2pdf` | Convert Markdown or preformatted terminal text to PDF. | `md2pdfpipe`, `markdown2pdf` |
| `tableconvert` | Convert SUMTAB, CSV/TSV, SQLite, DBF, and optional Parquet tables while preserving portable schema/index definitions. | `tableconv` |
| `tablequery` | Query SUMTAB catalogs with read-only SQL plus `list`, `show`, and `describe`. | `sumtabquery`, `stq` |

## Interactive terminal viewers (0.3.2.8)

Two terminal viewers now share the ANSI SGR-aware scrolling engine:

- `lessans` displays ANSI-colored text, including RGB foreground/background and colored trailing spaces from `png2text --visual --color`. It understands SGR formatting, not arbitrary terminal-control operations.
- `lessrich` (`md2rich`, `markdown2rich`) renders Markdown with Rich and enters the same interactive pager when stdin and stdout are terminals. Markdown headings and tables are rendered before paging.

```bash
png2text screenshot.png --visual --color --width 120 -o screenshot.ans
lessans screenshot.ans
lessrich README.md
lessrich README.md --width 120
lessrich README.md --no-pager
lessans screenshot.ans --plain > screenshot.txt
```

The conventional SUM document footer `<p align=center><b>- oOo -</b></p>` is presented by `lessrich` as a centered `*- oOo -*` line, without rewriting the source Markdown. Inside fenced code blocks it is treated as ordinary code.

Inside either pager use `j/k` or arrows to scroll vertically, PageUp/PageDown or `b`/space to change pages, `h/l` or left/right arrows to scroll horizontally, `g/G` to jump to beginning/end, `/` to search, `n/N` for subsequent/previous matches and `q` to exit. The terminal alternate screen is restored upon exit.

For ordinary pipes or redirection, `lessrich` retains its previous non-interactive output; `lessans` streams the original ANSI data unless `--plain` or `--no-color` is given. `lessans --pager` requests an interactive TTY explicitly; `--no-pager` disables automatic paging. A terminal is required for interactive mode.

The initial Rich Markdown layout is sized when opening the document; terminal resize changes the visible viewport but does not reflow already-rendered Markdown. The viewer deliberately ignores terminal control sequences other than safe SGR formatting.

## Installation

Install the complete suite from the project directory:

```sh
python3 -m pip install --user '.[all]'
```

Install only the feature groups that are needed:

```sh
python3 -m pip install --user '.[image]'
python3 -m pip install --user '.[pdf]'
python3 -m pip install --user '.[markdown]'
python3 -m pip install --user '.[ocr]'
python3 -m pip install --user '.[table]'
```

The OCR tools also require a working Tesseract executable and the desired language data on the operating system.

## Multicall symbolic links

After installation, create the command links in a directory included in `PATH`:

```sh
sumdoc --install-links "$HOME/.local/bin"
```

This creates links such as:

```text
image2text    -> sumdoc
image2ascii   -> sumdoc
image2ansi    -> sumdoc
image2braille -> sumdoc
png2webp      -> sumdoc
webp2png      -> sumdoc
pdf2png   -> sumdoc
pdf2txt   -> sumdoc
png2text  -> sumdoc
md2html         -> sumdoc
html2md         -> sumdoc
md2pdf          -> sumdoc
tableconvert    -> sumdoc
tablequery      -> sumdoc
tableconv       -> sumdoc
markdown2helpdb -> sumdoc
md2helpdb       -> sumdoc
helpdb2markdown -> sumdoc
helpdb2md       -> sumdoc
```

Remove links created by the same executable:

```sh
sumdoc --remove-links "$HOME/.local/bin"
```

Use `--force` when an existing non-matching link should be replaced:

```sh
sumdoc --force --install-links "$HOME/.local/bin"
```

## Equivalent invocation forms

All three forms select the same tool:

```sh
pdf2png document.pdf --dpi 600
sumdoc --tool pdf2png document.pdf --dpi 600
sumdoc pdf2png document.pdf --dpi 600
```

The explicit tool selector can appear anywhere outside `--`:

```sh
sumdoc document.pdf --dpi 600 --tool pdf2png
```

Selection priority is:

1. `-t` or `--tool`;
2. the name used to invoke the executable through a symbolic link;
3. the first command argument when it names a registered tool.

## Common output options

Every linked tool accepts the same output convention:

```text
-o, --output FILE       Use one exact output filename.
-d, --output-dir DIR    Generate output filenames inside a directory.
```

The two options are mutually exclusive.

For a single-output conversion:

```sh
md2html README.md -o README.html
html2md page.html --output-dir markdown
```

For a multi-output conversion:

```sh
pdf2png book.pdf --dpi 600 -d pages
```

`pdf2png` accepts `--output` only when exactly one page is selected:

```sh
pdf2png book.pdf --pages 4 -o page-4.png
```

When a text conversion has neither `--output` nor `--output-dir`, its result is written to standard output. Diagnostics are written to standard error, keeping pipelines clean:

```sh
html2md page.html | md2pdf -o page.pdf
pdf2txt report.pdf | md2html -o report.html
```

When standard input is combined with `--output-dir`, provide a generated base name:

```sh
cat page.html | html2md -d output --name page
```

## Examples

Render a portable ASCII approximation:

```sh
image2text picture.png --width 80
```

`image2ascii` is an alias of `image2text`. Five text styles are available:

```sh
image2text picture.png --style ascii
image2text picture.png --style dos
image2text picture.png --style blocks
image2text picture.png --style mosaic
image2text picture.png --style semigraphics
```

The `mosaic` style treats each terminal cell as a 2x2 bitmap and selects Unicode quadrant characters such as `▖`, `▗`, `▘`, `▙`, `▚`, `▛`, `▜`, `▝`, `▞`, and `▟`. It produces a deliberately DOS/Spectrum-like result while retaining more geometry than a simple luminance ramp. The `dos` and `blocks` styles use density ramps such as `░▒▓█` and `▏▎▍▌▋▊▉▇█`. A custom ramp can be supplied with `--chars`.

The `semigraphics` style examines a 5x5 source patch for each terminal cell. It first recognizes arrowheads, then infers north/east/south/west line connectivity, and finally falls back to quadrant blocks or `░▒▓█` shading. This allows diagrams to preserve horizontal and vertical strokes, corners, tees, intersections, and arrows instead of treating every shape as an unrelated gray value:

```sh
image2text diagram.png --style semigraphics --line-style light
image2text diagram.png --style semigraphics --line-style heavy
image2text diagram.png --style semigraphics --line-style mixed
image2text diagram.png --style semigraphics --line-style ascii --arrow-style ascii
```

Light lines use glyphs such as `│─┌┐└┘├┤┬┴┼`; heavy lines use `┃━┏┓┗┛┣┫┳┻╋`. The `mixed` family estimates the thickness of each connected direction and can select combinations such as `┥`, `┨`, `┝`, `┠`, `┷`, `┸`, `┯`, `┰`, `╂`, and `┿`. Arrow output can use either `< > ^ v` or `⯇ ⯈ ⯅ ⯆`. These glyphs form a structural alphabet rather than a luminance ramp: the selected character describes how a stroke crosses the cell.

Render a chart after removing its original margins, then add deterministic text labels. The left label is written one character per terminal row:

```sh
image2text plot.png --style mosaic --chart --crop 66,18,17,44 \
  --left-label num_items_sold --bottom-label log_pop --width 80
```

`--chart` measures color distance from the two dominant flat backgrounds. This helps suppress both a plot panel and an outer page margin while retaining markers, axes, and dark text. `--crop` uses source-pixel margins in the order left, top, right, bottom.

Render the image with ANSI true color and half-block cells:

```sh
image2ansi picture.png --width 100 > picture.ansi
```

ANSI output can also use the same topology-aware structural glyphs while retaining their sampled colors:

```sh
image2ansi diagram.png --style semigraphics --line-style light --width 100
image2ansi diagram.png --style semigraphics --line-style heavy --colors 256
image2ansi diagram.png --style semigraphics --line-style mixed --colors truecolor
```

The ANSI stream is ordinary text and can continue through a SumDoc pipeline into HTML:

```sh
image2ansi picture.png --width 100 | md2html --ansi -o picture.html
image2ansi diagram.png --style semigraphics | md2html --ansi -o diagram.html
```

Render a high-resolution monochrome Braille approximation:

```sh
image2braille plot.png --chart --width 100
```

Add ANSI color to the active Braille cells:

```sh
image2braille plot.png --chart --color --width 100 | md2html --ansi -o plot.html
```

The image-to-text tools accept PNG, WebP, JPEG, GIF, BMP, and TIFF input through Pillow. `image2text` is visual rendering; `png2text` remains the separate OCR tool for extracting words, code, tables, or Markdown.

Convert one PNG image to WebP:

```sh
png2webp picture.png -o picture.webp
```

Convert every PNG image in a directory:

```sh
png2webp images -d webp --quality 85
```

Create lossless WebP images:

```sh
png2webp icons -d webp --lossless
```

Convert WebP images back to PNG:

```sh
webp2png webp -d png
```

Render selected PDF pages:

```sh
pdf2png document.pdf --dpi 300 --pages 1,3-5 -d pages
```

Extract text from a PDF:

```sh
pdf2txt document.pdf -o document.txt
```

Extract several PDFs into one directory:

```sh
pdf2txt one.pdf two.pdf --output-dir text
```

Run image OCR and produce Markdown:

```sh
png2text terminal.png -o terminal.md
```

Convert Markdown and HTML in either direction:

```sh
md2html notes.md -o notes.html
html2md notes.html -o notes.md
```

`md2html` uses the historical SUM dark presentation by default: a near-black background, light monospaced text, cyan headings, and dark tables. This is the presentation used by the older standalone `md2html` script and is particularly useful for browser/LMS posting. Use `--style light` when a neutral light page is preferred, or `--css FILE` for a custom stylesheet. Generated tables also keep a classic `border="1"` fallback so borders remain visible in restrictive HTML editors that remove embedded CSS; disable it with `--no-table-border-fallback`.

### University / LMS workflow

A practical reason for keeping the historical dark HTML profile is academic posting.  A paper can stay in Markdown while it is being written and reviewed, then be rendered to a complete HTML document for browser inspection or copying into an LMS/editor:

```sh
md2html discussion-assignment.md -o discussion-assignment.html
```

The same conversion works in a pipeline:

```sh
cat discussion-assignment.md | md2html > discussion-assignment.html
```

Use the light profile when the destination expects a conventional printable page:

```sh
md2html discussion-assignment.md --style light -o discussion-assignment-light.html
```

The important workflow is that Markdown remains the maintained source.  HTML is a publication artifact and can be regenerated whenever the Markdown changes.

#
### Render text as an image

The historical `writeOnImage` helper is now the `text2image` tool. The original command name remains an alias. For passwords and other secrets, prefer stdin or the clipboard so the text is not stored in shell history or exposed as a process argument:

```bash
printf '%s' "$PASSWORD" | text2image -o password.png
text2image --clipboard -o password.png
writeOnImage --clipboard --out=password.png
```

By default, file output is created with mode `0600`. Use `--public` when normal umask-controlled permissions are desired. The historical blue background and yellow text remain the defaults, while `--font`, `--size`, `--foreground`, `--background`, and `--padding` make the renderer reusable.

## Clipboard integration

SumDoc now owns the reusable Linux clipboard discovery used by the old standalone `clipinfo`, `clipbesttype`, `clip2png`, and `clip2rtf` scripts. Backend selection follows the active graphical session instead of blindly probing Wayland: a valid `WAYLAND_DISPLAY` socket selects `wl-paste`; otherwise a defined `DISPLAY` selects X11 through `xclip` (with `xsel` as a plain-text fallback). This avoids noisy Wayland connection failures on X11 desktops.

Inspect the current clipboard and choose the richest representation:

```sh
clipinfo
clipbesttype --kind text
```

Convert rich clipboard content to Markdown. Native Markdown is retained, HTML is converted with SumDoc's HTML importer, and RTF uses `pandoc` or `unrtf` when available to preserve formatting such as emphasis and lists, with a plain-text fallback when neither converter exists:

```sh
clip2md -o pasted.md
```

Clipboard images can be saved as PNG, while the historical RTF-oriented saver remains available during script migration:

```sh
clip2png screenshot.png
clip2rtf clipboard.rtf
clip2rtf clipboard.html
clip2rtf clipboard.md
```

These compatibility names are multicall SumDoc tools, so the old standalone scripts can be retired after the SumDoc links are installed.

### Line breaks and terminal output

Markdown treats a single newline inside a paragraph as a soft line break. Browsers normally display that break as ordinary whitespace. Preserve each source newline while retaining Markdown parsing with:

```sh
printf 'one\ntwo\n' | md2html --line-breaks > lines.html
```

For command output, logs, source listings, or other text whose exact whitespace matters, use terminal mode:

```sh
ls --color=always | md2html --terminal > listing.html
```

Terminal mode preserves newlines, spaces, and tabs inside a `<pre>` block. ANSI escape sequences are removed unless color conversion is requested:

```sh
ls --color=always | md2html --ansi > colored-listing.html
```

`--ansi` converts ANSI SGR foreground colors, background colors, bold, faint, italic, underline, inverse, hidden, strike-through, overline, 256-color values, and true-color values into safe HTML. It implies `--terminal`. Other terminal-control sequences are removed; SumDoc does not attempt to emulate cursor movement or an interactive terminal.

The same options are available in `md2pdf`:

```sh
dmesg --color=always | md2pdf --ansi -o dmesg.pdf
```

Convert Markdown from standard input to PDF on standard output:

```sh
cat notes.md | md2pdf > notes.pdf
```

## Development

Run the test suite:

```sh
python3 -m pytest
```

Build source and wheel distributions:

```sh
python3 -m build
```

## Project principle

SumDoc is intentionally made from small operations that can be understood, combined, and reused. A child, student, teacher, administrator, or programmer should be able to take one command, solve one real problem, and then join it with another command when the problem grows.

A tool becomes more valuable when other people can study it, modify it, and pass it on.

## Sum help documents

SumDoc owns the conversion format used by SUM help.  The editable source is Markdown; `.helpdb` is a versioned UTF-8 JSON cache/interchange representation that can always be regenerated.  The distinction is deliberate: **Markdown is the source; `.helpdb` is a compiled artifact.**

Compile help for distribution or fast runtime loading:

```sh
markdown2helpdb help.md
helpdb2markdown help.helpdb
```

The same operations are available through the multicall command and aliases:

```sh
sumdoc markdown2helpdb help.md
sumdoc md2helpdb help.md
sumdoc helpdb2markdown help.helpdb
sumdoc helpdb2md help.helpdb
```

An explicit output file can be positional or selected with the standard SumDoc output option:

```sh
markdown2helpdb help.md build/language.helpdb
markdown2helpdb help.md -o build/language.helpdb
```

The parser/serializer is also available as `sumdoc.helpdb.HelpCorpus` for documentation/build tooling. Runtime UIs do not need SumDoc merely to display an already compiled help database.

### Markdown as live help

SumDoc 0.2.7 can expose ordinary Markdown directly through the reusable SUM `HelpBrowser`; no `.helpdb` compilation step is required while writing or reviewing documentation.  A Markdown file, a documentation directory, and a compiled `.helpdb` are accepted as different representations of navigable help content.

Open one Markdown document:

```sh
sumdoc help README.md
```

Open a documentation tree recursively:

```sh
sumdoc help docs/
sumdoc help .
```

Open a compiled help database:

```sh
sumdoc help build/language.helpdb
```

Select an initial section, filter, theme, or frontend when useful:

```sh
sumdoc help README.md --topic Installation
sumdoc help README.md --query clipboard
sumdoc help README.md --theme DOS
sumdoc help README.md --backend tui
```

For ordinary Markdown, level-two and deeper headings become navigable topics.  In a directory, files form categories while their headings become topics.  The original Markdown body is displayed rather than being rewritten into the specialized `Syntax`/`Notes`/`Functional example` help schema.

For a directory, a project such as:

```text
docs/
├── architecture.md
├── filesystem.md
├── terminal.md
└── languages/
    ├── basic.md
    └── x.md
```

can naturally become:

```text
Documentation
├── Architecture
├── Filesystem
├── Terminal
└── Languages
    ├── BASIC
    └── X
```

This makes development help immediate: edit a Markdown file and reopen the help view to see the current source.  Distribution builds can still compile specialized help Markdown to `.helpdb` for predictable startup, compact packaging, indexing, and search.

Markdown-link activation (`other.md`, `#anchor`) and direct application F1 wiring are natural follow-on integrations; 0.2.7 focuses on browsing/searching Markdown sections and directories through the existing HelpBrowser.

```text
                    Markdown source
                          │
             ┌────────────┴────────────┐
             │                         │
       live exploration             compile
             │                         │
             │                      .helpdb
             │                         │
             └────────────┬────────────┘
                          │
                     HelpBrowser
                    sumTUI / sumGUI
```

### Application help / F1

Applications should be able to provide either editable documentation or a compiled corpus:

```text
application docs/*.md ─┐
                       ├─> SumDoc help model ─> HelpBrowser
application help.helpdb ┘
```

The `sumdoc help` command now proves the live-Markdown side of this model.  Application-level F1 wiring is the next integration step: during development an application can point F1 at its Markdown documentation tree, while a packaged release can point F1 at a compiled `.helpdb` when desired.  This avoids maintaining a README, a separate help file, and a third copy of the same explanation.

The long-term principle is simple: documentation should be written once and then **read, searched, published, converted, or explored as help** through SumDoc.


## Paste Special representations

SumDoc also acts as the representation layer behind SUM editors. Ordinary Paste remains plain text; **Paste Special** can deliberately reinterpret richer clipboard content. Depending on the MIME types actually advertised, editors can request Markdown converted from HTML/RTF, raw HTML or RTF source, a real image URL, a saved Markdown image asset, OCR text, ASCII art (optionally with OCR overlaid), or a textual image placeholder.

The distinction is intentional: a browser selection can be pasted normally as text, as HTML source, or converted to Markdown without changing what `Ctrl+V` means. Bitmap-only images never receive an invented URL.

For **Paste Special → ASCII art**, SumDoc uses ordinary printable ASCII (` .:-=+*#%@`) and measures contrast relative to the image's dominant background. The result therefore survives copying into plain-text files and terminals without relying on foreground/background colors or Unicode block cells. **ASCII art + OCR** overlays recognized words on the same color-independent representation.



### Native FST input

`tableconvert` can read R `fst` files without R through the optional `fstio` backend (`pip install sumdoc[fst]`). FST output remains read-only in this revision.

## Integración experimental con sumX

`tableconvert` admite la extensión `.sumx` como SQLite nativo de sumX con metadatos de columnas. Ejemplo: `sumdoc tableconvert datos.sumtab datos.sumx --table datos`. Para exportar: `sumdoc tableconvert datos.sumx datos.sumtab --table datos`. Requiere sumX instalado para crear/importar tablas nativas. Consultar `README_INTEGRACION.md` del paquete de integración para limitaciones.

### OCR terminal reconstruction (`png2text` / `png2md`)

The existing OCR/Markdown mode is unchanged. For screenshot-to-terminal reconstruction:

```bash
clip2png screenshot
png2text screenshot.png --visual --color --width 120
png2text screenshot.png --visual --width 120
png2text screenshot.png --color --width 120
png2text screenshot.png -o screenshot.ans --visual --color --width 120
less -R screenshot.ans
```

`--visual` combines OCR words (real selectable characters) with Unicode Braille graphics.
`--color` outputs 24-bit ANSI foreground and background colors; with `--width` it
paints the entire line including trailing background cells. `--width` defaults to 120.
`--aspect`, `--threshold`, `--confidence`, and `--psm` allow tuning.
The reconstructed layout is approximate; OCR may still miss or misidentify text.
When saving use `.ans` for ANSI output and `.txt` for monochrome output.
The `png2md` alias uses the same tool and options.

<p align=center><b>- oOo -</b></p>
