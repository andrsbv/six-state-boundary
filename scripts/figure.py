"""Regenerate the README's fixed-mean slice using the core model."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from sixstate import channel, envelope

mean = .28
cutoff = envelope(mean)["zero_at_max_error"]
a = channel([mean]*3)["margin"]
b = channel([.23, .28, .33])["margin"]
assert abs(a+.008) < 1e-12 and abs(b-.019) < 1e-12
# The displayed window magnifies the central triangle. For a shift from X
# to Z of 0.05, the pointer travels 212 px to the left of the centroid.
h = (cutoff-mean) * 212 / .05 * 3**.5
cx, cy = 345, 222
px = h * 3**.5 / 2
def clipped_lines(poly, angles, step):
    from math import cos, radians, sin
    paths = []
    for angle in angles:
        u, v = cos(radians(angle)), sin(radians(angle))
        for k in range(-40, 41):
            pts = []
            for (x,y), (X,Y) in zip(poly, poly[1:]+poly[:1]):
                f = (x-cx)*u+(y-cy)*v - k*step
                g = (X-cx)*u+(Y-cy)*v - k*step
                if (f<0) != (g<0):
                    pts.append((x+(X-x)*f/(f-g), y+(Y-y)*f/(f-g)))
            if len(pts)==2:
                paths.append('M%.2f %.2fL%.2f %.2f' % (*pts[0], *pts[1]))
    return ''.join(paths)


grid = clipped_lines([(0,0),(634,0),(634,424),(0,424)], [30,90,150], 55.4256)
hatching = clipped_lines([(cx,cy-h),(cx-px,cy+h/2),(cx+px,cy+h/2)], [32], 8)
out = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="424" viewBox="0 0 1200 424" role="img">
<title>Opposite signs at 28% mean error and 0.58 reference Bell fidelity</title>
<desc>The blue region permits positive asymptotic rate in the model. The hatched region excludes it. A lies in the center. B is five percentage points away along the horizontal axis.</desc>
<rect width="1200" height="424" fill="#faf9f3"/>
<rect width="634" height="424" fill="#d5e4fa"/>
<path d="{grid}" stroke="#b4cdec" stroke-width="1" fill="none"/>
<path d="M{cx} {cy-h:.4f} L{cx-px:.4f} {cy+h/2:.4f} L{cx+px:.4f} {cy+h/2:.4f}Z" fill="#ffddbc" stroke="#aa3719" stroke-width="2.6"/>
<path d="{hatching}" stroke="#eda283" stroke-width="1.1" fill="none"/>
<g font-family="monospace" font-size="17" fill="#172937">
<text x="26" y="35">QBER = 28%</text>
<text x="612" y="35" text-anchor="end">F = 0.58</text>
<text x="345" y="78" text-anchor="middle">D = 0</text>
<path stroke="#172937" d="M133 222H345" stroke-width="2.5" stroke-dasharray="6 5"/>
<path d="M133 230v17M345 230v17" stroke="#172937"/>
<text x="239" y="266" text-anchor="middle">5 pp</text>
<g stroke="#fff" stroke-width="3"><circle cx="133" cy="222" r="10" fill="#244f9a"/><circle cx="345" cy="222" r="10" fill="#aa3719"/></g>
<g font-size="27" font-weight="bold"><text x="126" y="195" fill="#244f9a">B</text><text x="338" y="195" fill="#952c14">A</text></g>
<text x="26" y="396">Fixed mean / center detail</text>
<text x="686" y="57" font-weight="bold" letter-spacing="2" fill="#244f9a">SIX-STATE BOUNDARY</text>
<g font-family="Georgia,serif" font-size="51"><text x="682" y="128">What does 28% hide?</text></g>
<path d="M686 171H1151M686 246H1151M686 312H1151" stroke="#c0c8c4" stroke-width="1.2"/>
<text x="686" y="195">Case</text><text x="806" y="195">X / Y / Z (%)</text><text x="1151" y="195" text-anchor="end">Margin D</text>
<g font-size="22" font-weight="bold" fill="#a63718"><text x="686" y="230">A</text><text x="806" y="230">28 / 28 / 28</text><text x="1151" y="230" text-anchor="end">{a:+.3f}</text></g>
<g font-size="22" font-weight="bold" fill="#244f9a"><text x="686" y="288">B</text><text x="806" y="288">23 / 28 / 33</text><text x="1151" y="288" text-anchor="end">{b:+.3f}</text></g>
<g font-family="Arial,sans-serif" font-size="19"><text x="686" y="358">At this mean the sign changes when the</text><text x="686" y="385">largest basis error crosses {100*cutoff:.4f}%.</text></g>
</g></svg>
'''
path = ROOT / "docs" / "slice.svg"
if "--check" in sys.argv:
    if out != path.read_text(encoding="utf-8"):
        raise SystemExit("Run python scripts/figure.py")
else:
    path.write_text(out, encoding="utf-8")
