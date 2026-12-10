"""Outline the Song type on the visited-region tickets (Tickets.astro).

Writes src/data/ticket-outlines.ts: every region name and issuing station in
BEENTO_TICKETS (names and stations), plus the circled 售, as SVG path data
from Source Han Serif (SIL OFL; glyph outlines used as artwork), so every
visitor sees the same face, nothing is downloaded, and the 售 can be centered
on its ink. Re-run after changing any region name or station:

    python3 -m pip install fonttools
    python3 scripts/outline-tickets.py [path/to/SourceHanSerif.ttc]

Needs Node 22.18+ / 23.6+ (reads src/data/index.ts with Node's built-in
TypeScript type stripping, so that file may only import types, or modules
by their full file name) and Source Han Serif as the OTC (SourceHanSerif.ttc,
Adobe's release), default ~/Library/Fonts. The output is run through the
project's Prettier, so a re-run with unchanged data leaves no diff.
"""

import json
import os
import subprocess
import sys

from fontTools.pens.basePen import BasePen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTCollection

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'src', 'data', 'ticket-outlines.ts')
TTC = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser(
    '~/Library/Fonts/SourceHanSerif.ttc')

# Region names: Heavy at 23px with 0.025em tracking (Tailwind tracking-wide);
# stations: SemiBold at 12px; 售: SemiBold at 10.5px.
STYLES = {
    'name': ('Heavy', 23, 0.025),
    'station': ('SemiBold', 12, 0),
}
SHOU_SIZE = 10.5


def num(v):
    s = '%.1f' % v
    s = s.rstrip('0').rstrip('.')
    if s in ('-0', ''):
        return '0'
    # "0.5" -> ".5": SVG path syntax allows it and it adds up.
    return s.replace('0.', '.', 1) if s.startswith(('0.', '-0.')) else s


class RelPathPen(BasePen):
    """Like SVGPathPen, but relative commands on a 0.1px grid: much shorter
    for small glyphs, and rounding never drifts because each step is taken
    from the previous *rounded* point."""

    def __init__(self, glyphSet=None):
        super().__init__(glyphSet)
        self.out = []
        self.cur = (0, 0)  # rounded current point, in tenths
        self.start = (0, 0)

    def _q(self, p):
        return (round(p[0] * 10), round(p[1] * 10))

    def _rel(self, cmd, *pts):
        parts = []
        cur = self.cur
        for p in pts:
            q = self._q(p)
            parts += [num((q[0] - cur[0]) / 10), num((q[1] - cur[1]) / 10)]
        self.cur = self._q(pts[-1])
        s = cmd
        for i, t in enumerate(parts):
            s += ('' if i == 0 or t.startswith('-') else ' ') + t
        self.out.append(s)

    def _moveTo(self, p):
        self._rel('m', p)
        self.start = self.cur

    def _lineTo(self, p):
        self._rel('l', p)

    def _curveToOne(self, p1, p2, p3):
        cur = self.cur
        q1, q2, q3 = self._q(p1), self._q(p2), self._q(p3)
        parts = []
        for q in (q1, q2, q3):
            parts += [num((q[0] - cur[0]) / 10), num((q[1] - cur[1]) / 10)]
        s = 'c'
        for i, t in enumerate(parts):
            s += ('' if i == 0 or t.startswith('-') else ' ') + t
        self.out.append(s)
        self.cur = q3

    def _closePath(self):
        self.out.append('z')
        self.cur = self.start

    _endPath = _closePath

    def getCommands(self):
        return ''.join(self.out)


def faces():
    if not os.path.exists(TTC):
        sys.exit('No font at %s: pass the path to SourceHanSerif.ttc' % TTC)
    coll = TTCollection(TTC)
    out = {}
    for f in coll.fonts:
        full = f['name'].getDebugName(4) or ''  # "Source Han Serif SC SemiBold"
        for script in ('SC', 'TC'):
            prefix = 'Source Han Serif %s' % script
            if full.startswith(prefix):
                weight = full[len(prefix):].strip() or 'Regular'
                out[(script, weight)] = f
    return out


def outline(font, text, size, tracking):
    """Path for `text` set left to right, baseline at y=0; returns (d, width)."""
    gs = font.getGlyphSet()
    cmap = font.getBestCmap()
    upm = font['head'].unitsPerEm
    s = size / upm
    pen = RelPathPen(gs)
    x = 0.0
    for i, ch in enumerate(text):
        g = cmap.get(ord(ch))
        if g is None:
            sys.exit('%s has no glyph for %r (in %r)' % (
                font['name'].getDebugName(4), ch, text))
        gs[g].draw(TransformPen(pen, (s, 0, 0, -s, x, 0)))
        x += gs[g].width * s
        if i < len(text) - 1:
            x += tracking * size
    return pen.getCommands(), round(x, 2)


def centered(font, ch, size):
    """Path for one glyph with its ink box centered on (0, 0)."""
    gs = font.getGlyphSet()
    g = font.getBestCmap()[ord(ch)]
    s = size / font['head'].unitsPerEm
    bp = BoundsPen(gs)
    gs[g].draw(bp)
    x0, y0, x1, y1 = bp.bounds
    pen = RelPathPen(gs)
    gs[g].draw(TransformPen(
        pen, (s, 0, 0, -s, -(x0 + x1) / 2 * s, (y0 + y1) / 2 * s)))
    return pen.getCommands()


def strings():
    js = (
        "import('./src/data/index.ts').then(({ BEENTO_TICKETS: t }) =>"
        " console.log(JSON.stringify({"
        " SC: { name: t.map((r) => r.name['zh-CN']),"
        "       station: t.map((r) => r.station) },"
        " TC: { name: t.map((r) => r.name['zh-TW']),"
        "       station: t.map((r) => r.hant ?? r.station) } })))"
    )
    return json.loads(subprocess.check_output(['node', '-e', js], cwd=ROOT))


def main():
    fs = faces()
    data = strings()
    entries = []
    for script in ('SC', 'TC'):
        for kind, (weight, size, tracking) in STYLES.items():
            font = fs.get((script, weight))
            if font is None:
                sys.exit('%s has no Source Han Serif %s %s face' % (
                    TTC, script, weight))
            for text in sorted(set(data[script][kind])):
                d, w = outline(font, text, size, tracking)
                entries.append(('%s:%s:%s' % (kind, script, text), w, d))
    shou = centered(fs[('SC', 'SemiBold')], '售', SHOU_SIZE)

    lines = [
        '// Generated by scripts/outline-tickets.py from Source Han Serif',
        '// (SIL OFL). Do not edit; re-run the script after changing any',
        '// region name or ticket station.',
        '',
        '/** `kind:script:text` -> path (baseline at y=0) and advance width, px. */',
        'export const TICKET_OUTLINES: Record<string, { w: number; d: string }> = {',
    ]
    for key, w, d in entries:
        lines.append('  %s: { w: %s, d: %s },' % (
            json.dumps(key, ensure_ascii=False), w, json.dumps(d)))
    lines += [
        '};',
        '',
        '/** The circled 售, ink box centered on (0, 0), px. */',
        'export const SHOU = %s;' % json.dumps(shou),
        '',
    ]
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    subprocess.check_call(['npx', 'prettier', '--write', '--log-level=warn',
                           OUT], cwd=ROOT)
    print('wrote %s: %d strings, %d bytes' % (
        os.path.relpath(OUT, ROOT), len(entries), os.path.getsize(OUT)))


if __name__ == '__main__':
    main()
