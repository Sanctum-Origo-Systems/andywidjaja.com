# /// script
# requires-python = ">=3.11"
# dependencies = ["fonttools>=4.50"]
# ///
"""Build public/og-image.png, the 1200x630 link-preview image.

Text is drawn as vector outlines from the site's own fonts (node_modules/@fontsource), so
the result doesn't depend on fonts installed on the machine. sharp turns the SVG into a PNG.

    uv run scripts/og-image.py
"""

import subprocess
import tempfile
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "node_modules/@fontsource"
PNG_OUT = ROOT / "public/og-image.png"

WIDTH, HEIGHT = 1200, 630
# Matches the LinkedIn title and the hero in src/pages/index.astro word for word.
ROLE = "AI Architect, Applied AI | Forward Deployed Engineering"
# Dark theme tokens from src/styles/global.css
BG = "#0d1117"
SURFACE = "#161b22"
BORDER = "#30363d"
TEXT = "#e6edf3"
MUTED = "#8b949e"
ACCENT = "#58a6ff"
SUCCESS = "#3fb950"


def font(name: str) -> TTFont:
    return TTFont(FONTS / name)


INTER_600 = font("inter/files/inter-latin-600-normal.woff")
INTER_400 = font("inter/files/inter-latin-400-normal.woff")
MONO = font("jetbrains-mono/files/jetbrains-mono-latin-400-normal.woff")


def text_path(tt: TTFont, text: str, x: float, y: float, size: float) -> tuple[str, float]:
    """SVG path data for text with its baseline at (x, y), and the advance width."""
    glyphs = tt.getGlyphSet()
    cmap = tt.getBestCmap()
    scale = size / tt["head"].unitsPerEm
    pen = SVGPathPen(glyphs)
    cursor = 0.0
    for char in text:
        name = cmap[ord(char)]
        glyphs[name].draw(TransformPen(pen, (scale, 0, 0, -scale, x + cursor, y)))
        cursor += tt["hmtx"][name][0] * scale
    return pen.getCommands(), cursor


def text(tt: TTFont, value: str, x: float, y: float, size: float, fill: str) -> str:
    d, _ = text_path(tt, value, x, y, size)
    return f'<path fill="{fill}" d="{d}"/>'


def width(tt: TTFont, value: str, size: float) -> float:
    return text_path(tt, value, 0, 0, size)[1]


def build_svg() -> str:
    left = 96
    url = "andywidjaja.com"
    url_size = 30
    prompt = [("andy", SUCCESS), ("@widjaja ~ $", MUTED)]
    prompt_x = left
    prompt_parts = []
    for part, fill in prompt:
        prompt_parts.append(text(MONO, part, prompt_x, 532, url_size, fill))
        prompt_x += width(MONO, part, url_size)
    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
            f'viewBox="0 0 {WIDTH} {HEIGHT}">',
            f'<rect width="{WIDTH}" height="{HEIGHT}" fill="{BG}"/>',
            f'<rect x="48" y="48" width="{WIDTH - 96}" height="{HEIGHT - 96}" rx="16" '
            f'fill="{SURFACE}" stroke="{BORDER}" stroke-width="2"/>',
            f'<rect x="48" y="48" width="8" height="{HEIGHT - 96}" rx="4" fill="{ACCENT}"/>',
            text(INTER_600, "Andy Widjaja", left, 190, 84, TEXT),
            text(INTER_400, ROLE, left, 246, 32, ACCENT),
            text(INTER_400, "I build AI systems that improve", left, 350, 44, TEXT),
            text(INTER_400, "themselves under human oversight.", left, 410, 44, TEXT),
            *prompt_parts,
            text(MONO, url, WIDTH - 96 - width(MONO, url, url_size), 532, url_size, ACCENT),
            "</svg>",
        ]
    )


def main() -> None:
    with tempfile.NamedTemporaryFile("w", suffix=".svg") as svg:
        svg.write(build_svg())
        svg.flush()
        render(Path(svg.name))


def render(svg: Path) -> None:
    subprocess.run(
        [
            "node",
            "-e",
            "require('sharp')(process.argv[1]).png({compressionLevel: 9})"
            ".toFile(process.argv[2]).then(i => console.log(i.width + 'x' + i.height))",
            str(svg),
            str(PNG_OUT),
        ],
        cwd=ROOT,
        check=True,
    )


if __name__ == "__main__":
    main()
