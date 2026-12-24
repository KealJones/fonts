"""Draws the favicons, from the fonts themselves. Run after building them: python3 icons.py, then node preview.cjs for the PNGs."""

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

for folder, file, glyph, size, ink, paper in (
    ('.', 'spiffy/Spiffy.ttf', 'F', 0.62, '#fff', '#111'),
    ('skate', 'skate/Skate.ttf', 'S', 0.7, '#fff', '#d9482b'),
    ('spiffy', 'spiffy/Spiffy.ttf', 'wink', 0.8, '#35312d', '#ece0c8'),
):
    glyphs = TTFont(file).getGlyphSet()
    pen, box = SVGPathPen(glyphs), BoundsPen(glyphs)
    glyphs[glyph].draw(pen)
    glyphs[glyph].draw(box)
    x0, y0, x1, y1 = box.bounds
    k = 100 * size / max(x1 - x0, y1 - y0)
    with open(f'{folder}/favicon.svg', 'w') as f:
        f.write(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect width="100" height="100" rx="18" fill="{paper}"/>'
            f'<path fill="{ink}" transform="translate({50 - k * (x0 + x1) / 2:.2f} {50 + k * (y0 + y1) / 2:.2f}) scale({k:.5f} {-k:.5f})" d="{pen.getCommands()}"/></svg>\n'
        )
