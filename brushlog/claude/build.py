"""Put the stroke data into the player and write the pages to ../pages.

Optionally renders the finished canvas to build/<variant>.png with the Chrome that is already
installed (headless), which is how the paintings were checked while they were being made.

    python3 build.py              # both variants
    python3 build.py painterly    # one variant
    python3 build.py --png        # also export PNGs
"""
import base64, re, subprocess, sys
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
BUILD = HERE / 'build'
PAGES = HERE.parent / 'pages'
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'

VARIANTS = {
    'painterly': dict(data='real.json', title='向日葵 · 真实作画', variant='真实作画',
                      alt='按工序一笔一笔画成的《向日葵》数字油画',
                      lede='先定构图，再像画家一样分层铺色。参考图只用来定位置、取大色，每一笔落下后不再回头对照原作。'),
    'faithful': dict(data='fit.json', title='向日葵 · 高度还原', variant='高度还原',
                     alt='用笔触逐步逼近原作的《向日葵》数字油画',
                     lede='每一层都先找出和原作差得最多的地方，再在那里补一笔，笔越换越细。目标是尽量像原作，但仍然只用真实的笔触。'),
}


def build(key):
    v = VARIANTS[key]
    tpl = (HERE / 'player.html').read_text()
    data = (BUILD / v['data']).read_text()
    thumb = base64.b64encode((BUILD / 'ref_thumb.jpg').read_bytes()).decode()
    body = (tpl.replace('__TITLE__', v['title']).replace('__VARIANT__', v['variant']).replace('__ALT__', v['alt'])
            .replace('__LEDE__', v['lede']).replace('__THUMB__', thumb).replace('__DATA__', data.replace('</', '<\\/')))
    page = ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"></head><body>'
            + body + '</body></html>')
    out = PAGES / f'claude-sunflowers-{key}.html'
    out.write_text(page)
    print(out.name, f'{out.stat().st_size / 1e6:.2f} MB')
    return out


def export_png(page, png):
    """Open the page with #export, which paints every stroke and dumps the canvas as a data URL."""
    url = 'file://' + quote(str(page)) + '#export'
    r = subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--dump-dom', '--virtual-time-budget=120000', url],
                       check=True, capture_output=True, timeout=600, text=True)
    m = re.search(r'<pre id="png">data:image/png;base64,([A-Za-z0-9+/=]+)</pre>', r.stdout)
    Path(png).write_bytes(base64.b64decode(m.group(1)))
    print('exported', png)


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    for key in args or VARIANTS:
        page = build(key)
        if '--png' in sys.argv:
            export_png(page, BUILD / f'{key}.png')
