import os, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image

S = Path(sys.argv[1] if len(sys.argv) > 1 else '_site').resolve()
OUT = S / 'assets' / 'email'
OUT.mkdir(parents=True, exist_ok=True)
CHROME = os.environ.get('CHROME', 'google-chrome')


def save(im, name):
    im.save(OUT / name, optimize=True)


def fit(im, h):
    im = im.crop(im.getbbox())
    return im.resize((round(im.width * h / im.height), h), Image.LANCZOS)


# show logos, color and white
for k in ['if', 'og', 'tws', 'golf', 'ipwt', 'sfh']:
    for src, dst in [(k, k), ('w-' + k, 'w-' + k)]:
        save(fit(Image.open(S / 'assets' / 'logos' / (src + '.webp')).convert('RGBA'), 84), dst + '.png')

# app icon
save(Image.open(S / 'favicon-512.png').convert('RGBA').resize((192, 192), Image.LANCZOS), 'icon.png')

# lockups and the chrome wordmark, drawn by Chrome
fonts = (S / 'assets' / 'fonts').as_uri()
base = ('<style>@font-face{font-family:O8;src:url(%s/orbitron-800.woff2)}'
        '@font-face{font-family:O7;src:url(%s/orbitron-700.woff2)}'
        'html,body{margin:0;background:transparent}body{padding:24px}</style>') % (fonts, fonts)


def shot(body, name, w=900, h=220):
    with tempfile.TemporaryDirectory() as d:
        f, o = Path(d) / 'a.html', Path(d) / 'o.png'
        f.write_text(base + body)
        subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--no-sandbox', '--hide-scrollbars',
                        '--force-device-scale-factor=3', '--default-background-color=00000000',
                        '--virtual-time-budget=4000', '--window-size=%d,%d' % (w, h),
                        '--screenshot=' + str(o), f.as_uri()], check=True, capture_output=True)
        im = Image.open(o).convert('RGBA')
        save(im.crop(im.getbbox()), name)


for name, c1, c2 in [('lockup-light', '#FFFFFF', '#19E3FF'), ('lockup-dark', '#0A0F1F', '#FF2E88')]:
    shot("<div style='font:800 40px/1 O8;letter-spacing:.05em;color:%s'>GRIDIRON</div>"
         "<div style='font:700 12.6px/1 O7;letter-spacing:.47em;color:%s;margin-top:9px'>INNOVATIONS, INC.</div>" % (c1, c2), name + '.png')
shot("<img src='%s' style='height:64px;display:block'>" % (S / 'assets' / 'img' / 'logo-line.svg').as_uri(), 'wordmark.png')

# G logo variants from the app icon
ico = (S / 'assets' / 'img' / 'app-icon.svg').read_text()
cut = lambda t, a, b: t[:t.index(a)] + t[t.index(b, t.index(a)) + len(b):] if a in t else t
bare = ico.replace('<rect x="0" y="0" width="200" height="200" fill="#050A18"/>', '')
bare = cut(bare, '<g fill="#FFFFFF">', '</g>')
bare = cut(bare, '<ellipse cx="100" cy="144"', '/>')
bare = cut(bare, '<g mask="url(#gMI)">', '</g>\n</g>')
bare = cut(bare, '<rect x="0" y="145" width="200" height="2"', '/>')
variants = {'g-mark': bare, 'g-circle': ico.replace('rx="44"', 'rx="100"'), 'g-tile': ico}
with tempfile.TemporaryDirectory() as d:
    for name, svg in variants.items():
        f = Path(d) / (name + '.svg')
        f.write_text(svg)
        shot("<img src='%s' style='width:120px;height:120px;display:block'>" % f.as_uri(), name + '.png', 400, 300)

for p in sorted(OUT.iterdir()):
    im = Image.open(p)
    print(p.name, im.size, p.stat().st_size)
