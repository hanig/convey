# Rendering probes on MBA-26.local

Measured November 28, 2026 on macOS (Darwin 25.6.0, arm64), with Python 3.12.14, Matplotlib 3.11.2, and PyMuPDF 2.2 from the Convey venv. This is a host observation, not a capability claim for other installations.

## Reproduce

Run this probe in the project venv. It uses the Agg backend, writes only to a temporary directory, and caps the Quick Look thumbnail attempt at 10 seconds.

```sh
/Users/hani/convey/.venvs/convey/bin/python -u - <<'PY'
from pathlib import Path
import platform, shutil, socket, subprocess, sys
from tempfile import TemporaryDirectory

import matplotlib as mpl
mpl.use("Agg")
from matplotlib import font_manager, pyplot as plt
from matplotlib.patches import Rectangle
import pymupdf as fitz

print(socket.gethostname(), platform.system(), platform.release(), platform.machine())
print(f"Python {platform.python_version()}, Matplotlib {mpl.__version__}, PyMuPDF {fitz.VersionBind}")
for family in ("Arial", "Helvetica", "DejaVu Sans"):
    try:
        path = font_manager.findfont(family, fallback_to_default=False)
    except ValueError:
        path = "not found"
    print(f"font {family}: {path}")

with TemporaryDirectory() as folder:
    root = Path(folder)
    for core in (False, True):
        with mpl.rc_context({"font.family": "DejaVu Sans", "pdf.fonttype": 42,
                             "pdf.use14corefonts": core}):
            fig = plt.figure()
            fig.text(.2, .5, "Font probe")
            pdf = root / f"core-{core}.pdf"
            fig.savefig(pdf)
            plt.close(fig)
        with fitz.open(pdf) as doc:
            for xref, _, kind, name, *_ in doc[0].get_fonts():
                font_bytes = doc.extract_font(xref)[-1]
                objects = (doc.xref_object(i) for i in range(1, doc.xref_length()))
                print(f"PDF corefonts={core}: {kind} {name}, "
                      f"embedded={bool(font_bytes)}, "
                      f"FontFile2={any('/FontFile2' in obj for obj in objects)}")

    for label, options in (("partial fill", {"facecolor": (1, 0, 0, .35), "edgecolor": "none"}),
                           ("unpainted edge", {"facecolor": "red", "edgecolor": "none"}),
                           ("unpainted fill", {"facecolor": "none", "edgecolor": "red"})):
        fig = plt.figure(figsize=(1, 1))
        rect = Rectangle((.2, .2), .6, .6, **options)
        fig.add_artist(rect)
        eps = root / (label.replace(" ", "-") + ".eps")
        print(f"EPS {label}: fill={rect.get_facecolor()}, edge={rect.get_edgecolor()}", flush=True)
        fig.savefig(eps, format="eps")
        plt.close(fig)
        text = eps.read_text()
        red_at = text.index("1 0 0 setrgbcolor")
        commands = text[red_at:].split("grestore")[0].splitlines()[1:]
        paint = [cmd.strip() for cmd in commands if cmd.strip() in ("fill", "stroke")]
        print("  header:", text.splitlines()[0], "; red paint:", paint)

    for renderer in ("pstopdf", "gs", "inkscape", "qlmanage"):
        print(f"renderer {renderer}: {shutil.which(renderer) or 'not found on PATH'}")
    if shutil.which("qlmanage"):
        before = set(root.iterdir())
        try:
            result = subprocess.run(["qlmanage", "-t", "-s", "300", "-o", folder, str(eps)],
                                    capture_output=True, text=True, timeout=10)
            print(f"qlmanage exit={result.returncode}, files={sorted(p.name for p in set(root.iterdir()) - before)}")
            for line in (result.stdout + result.stderr).splitlines():
                print(" ", line.replace(folder, "<temp>"))
        except subprocess.TimeoutExpired:
            print("qlmanage timed out after 10s")
    try:
        with fitz.open(eps) as doc:
            print("PyMuPDF EPS raster:", doc[0].get_pixmap().width)
    except Exception as exc:
        print(f"PyMuPDF EPS: {type(exc).__name__}: {str(exc).replace(folder, '<temp>')}")

    # marker Tip is at (90,20); test below the shaft, where only a head draws.
    svg = '''<svg xmlns="http://www.w3.org/2000/svg" width="120" height="80" viewBox="0 0 120 80">
    <defs><marker id="head" viewBox="0 0 12 12" markerWidth="12" markerHeight="12"
      markerUnits="userSpaceOnUse" refX="12" refY="6" orient="auto">
      <path d="M 0 0 L 12 6 L 0 12 Z" fill="#d55e00"/>
    </marker></defs>
    <style>.swatch { fill: #0072b2; }</style>
    <path d="M 10 20 L 90 20" fill="none" stroke="#231f20" stroke-width="2" marker-end="url(#head)"/>
    <path d="M 10 40 L 90 40" fill="none" stroke="#231f20" stroke-width="2"/>
    <path d="M 78 34 L 90 40 L 78 46 Z" fill="#d55e00"/>
    <rect class="swatch" x="10" y="55" width="20" height="15"/>
    <rect fill="#0072b2" x="42" y="55" width="20" height="15"/>
    </svg>'''
    expected = {"marker head": (80, 23), "explicit head": (80, 43),
                "CSS class fill": (20, 62), "explicit fill": (52, 62)}
    with fitz.open(stream=svg.encode(), filetype="svg") as doc:
        (root / "direct.png").write_bytes(doc[0].get_pixmap().tobytes("png"))
        direct = doc[0].get_pixmap()
        (root / "converted.pdf").write_bytes(doc.convert_to_pdf())
    with fitz.open(root / "converted.pdf") as pdf:
        converted = pdf[0].get_pixmap()
        converted.save(root / "converted.png")
        print(f"SVG converted PDF pages: {len(pdf)}")
    for route, pix in (("SVG → PNG", direct), ("SVG → PDF → PNG", converted)):
        print(f"{route} {pix.width}x{pix.height}:", {k: pix.pixel(*xy) for k, xy in expected.items()})
PY
```

## Observed outputs

```text
MBA-26.local Darwin 25.6.0 arm64
Python 3.12.14, Matplotlib 3.11.2, PyMuPDF 2.2
font Arial: /System/Library/Fonts/Supplemental/Arial.ttf
font Helvetica: /System/Library/Fonts/Helvetica.ttc
font DejaVu Sans: /Users/hani/convey/.venvs/convey/lib/python3.12/site-packages/matplotlib/mpl-data/fonts/ttf/DejaVuSans.ttf
PDF corefonts=False: Type0 FCEMMZ+DejaVuSans, embedded=True, FontFile2=True
findfont: Failed to find font weight normal for Symbol, now using medium.
findfont: Font family ['DejaVu Sans'] not found. Falling back to Helvetica.
findfont: Failed to find font weight normal for Helvetica, now using medium.
findfont: Failed to find font weight normal for Symbol, now using medium.
findfont: Font family 'DejaVu Sans' not found.
findfont: Failed to find font weight normal for Helvetica, now using medium.
PDF corefonts=True: Type1 Helvetica, embedded=False, FontFile2=False
EPS partial fill: fill=(1.0, 0.0, 0.0, 0.35), edge=(0.0, 0.0, 0.0, 0.0)
The PostScript backend does not support transparency; partially transparent artists will be rendered opaque.
  header: %!PS-Adobe-3.0 EPSF-3.0 ; red paint: ['fill']
EPS unpainted edge: fill=(1.0, 0.0, 0.0, 1.0), edge=(0.0, 0.0, 0.0, 0.0)
  header: %!PS-Adobe-3.0 EPSF-3.0 ; red paint: ['fill']
EPS unpainted fill: fill=(0.0, 0.0, 0.0, 0.0), edge=(1.0, 0.0, 0.0, 1.0)
  header: %!PS-Adobe-3.0 EPSF-3.0 ; red paint: ['stroke']
renderer pstopdf: not found on PATH
renderer gs: not found on PATH
renderer inkscape: not found on PATH
renderer qlmanage: /usr/bin/qlmanage
qlmanage timed out after 10s
PyMuPDF EPS: FileDataError: Failed to open file '<temp>/unpainted-fill.eps' as type eps.
SVG converted PDF pages: 1
SVG → PNG 120x80: {'marker head': (255, 255, 255), 'explicit head': (213, 94, 0), 'CSS class fill': (0, 0, 0), 'explicit fill': (0, 114, 178)}
SVG → PDF → PNG 120x80: {'marker head': (255, 255, 255), 'explicit head': (213, 94, 0), 'CSS class fill': (0, 0, 0), 'explicit fill': (0, 114, 178)}
```

## Decisions

- **Fonts:** Try Arial, then Helvetica, with an explicit warning when falling back to DejaVu Sans or another available sans-serif. A PDF font name alone is not proof of embedding. Use `pdf.fonttype=42`, leave `pdf.use14corefonts=False`, and check embedded font streams (e.g., font descriptor `/FontFile2` and nonempty `extract_font()` data for this TrueType case). The fallback log in the core-font test came from the restricted base-14 path, not a failure of normal system font lookup.
- **EPS:** The PostScript command for the partial red fill was identical to the opaque red fill, despite the intended alpha; the unpainted edge and fill left only the intended paint operation and emitted no transparency warning. Reject partial alpha by default, not `none`. Keep Figure-1-style composite schematics in Matplotlib for native PDF and EPS export; an EPS header and source inspection are structural checks only. No working EPS renderer was demonstrated on this host, so EPS visual verification remains **untested**. A Quick Look executable alone does not prove EPS render support.
- **SVG:** The tested `marker-end` arrowhead is absent and a class-based `<style>` fill becomes default black on both PyMuPDF routes. The equivalent explicit path and presentation attribute produce the intended colors. Use explicit arrowhead geometry and per-element `fill`/`stroke` attributes if a PyMuPDF export must be faithful. Inspect the SVG in a browser and inspect the converted output separately; conversion success alone is not fidelity. In A/B evaluation render both candidates' SVGs in the same browser so this renderer limitation does not favor one authoring style.
