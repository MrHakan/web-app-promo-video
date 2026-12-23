"""youtube/<slug>/ for each video in youtube.json: the MP4, thumbnail.jpg and youtube.md with title, description and tags to paste."""
import html
import json
import re
import shutil
import subprocess

from kit import SCRIPTS, SKILL, edl, ff, load, video_dir


def clock(s):
    return f'{int(s) // 60}:{int(s) % 60:02d}'


def thumb_page(root, v, t):
    """1280x720 over a frame of the cut (no captions in it): a short headline, a pill, the name."""
    theme = {'ink': '#07111f', 'text': '#eef3f6', 'accent': '#f4b63f', **load(root / 'series.json').get('theme', {})}
    frame = v / 'build' / 'thumb.png'
    ff('-ss', t['at'], '-i', v / 'build' / 'cut.mp4', '-frames:v', '1', frame)
    x, y, w = t.get('box', [0, 0, 100])
    k, right = 100 / w, t.get('side') == 'right'
    face = (SKILL / 'assets' / 'fonts' / 'barlow-semi-condensed-600.woff2').as_uri()
    page = v / 'build' / 'thumb.html'
    page.write_text(f'''<!doctype html><meta charset="utf-8"><style>
@font-face {{ font-family: Barlow; font-weight: 600; src: url("{face}") format("woff2"); }}
* {{ margin: 0; box-sizing: border-box; }}
body {{ width: 1280px; height: 720px; overflow: hidden; background: #000; font: 600 40px Barlow, sans-serif; text-transform: uppercase; }}
.bg {{ position: absolute; width: {1280 * k:.0f}px; height: {720 * k:.0f}px; left: {-x * 12.8 * k:.0f}px; top: {-y * 7.2 * k:.0f}px; background: url("{frame.as_uri()}") 0 0 / 100% 100%; filter: {t.get('filter', 'none')}; }}
.shade {{ position: absolute; inset: 0; background: linear-gradient({260 if right else 100}deg, color-mix(in srgb, {theme['ink']} 78%, transparent), color-mix(in srgb, {theme['ink']} 36%, transparent) 38%, transparent 62%); }}
.txt {{ position: absolute; top: 40px; {'right: 46px; align-items: flex-end' if right else 'left: 46px; align-items: flex-start'}; display: flex; flex-direction: column; gap: 22px; }}
.head {{ color: #fff; font-size: {t.get('size', 150)}px; line-height: .9; white-space: nowrap; -webkit-text-stroke: 3px {theme['ink']}; paint-order: stroke fill; text-shadow: 0 6px 18px rgba(0,0,0,.6); }}
.pill {{ background: {theme['accent']}; color: {theme['ink']}; line-height: 1; padding: 12px 22px; border-radius: 6px; white-space: nowrap; }}
.brand {{ position: absolute; left: 50px; bottom: 30px; color: {theme['text']}; font-size: 32px; letter-spacing: 3px; text-shadow: 0 2px 8px #000; }}
</style><div class="bg"></div><div class="shade"></div>
<div class="txt"><div class="head">{'<br>'.join(map(html.escape, t['head'].split(chr(10))))}</div>{f'<div class="pill">{html.escape(t["pill"])}</div>' if t.get('pill') else ''}</div>
<div class="brand">{html.escape(load(root / 'series.json')['name'])}</div>''', encoding='utf-8')
    return page


def build(root, only=None):
    from promo import ENV, tool
    y, bad, rows, pages = load(root / 'youtube.json'), [], [], []
    for name, d in y['videos'].items():
        v = video_dir(name)
        e = edl(v)
        rows.append(f"| [{d['title'].split(' | ')[0]}]({d['slug']}/youtube.md) | {clock(e['length'])} |")
        if only and name not in only:
            continue
        mp4 = v / f'{v.name}.mp4'
        if not mp4.exists():
            bad.append(f'{name}: not rendered yet')
            continue
        m = e.get('music')
        credit = m and f'Music: "{m["title"]}"' + (f' by {m["artist"]}' if m.get('artist') else '') + (f' ({m["license"]})' if m.get('license') else '')
        starts = [c[0] for c in d.get('chapters', [])]
        desc = '\n\n'.join(filter(None, [d['text'], y.get('about'), '\n'.join(f'{clock(s)} {n}' for s, n in d.get('chapters', [])), y.get('links'), credit, d.get('hashtags')]))
        tags = ', '.join(filter(None, [d.get('tags'), y.get('tags')]))
        for what, n, limit in (('title', len(d['title']), 100), ('description', len(desc), 5000), ('tags', len(tags), 500)):
            if n > limit:
                bad.append(f'{name}: {what} has {n} characters, YouTube allows {limit}')
        if re.search('[<>]', desc + d['title']):
            bad.append(f'{name}: YouTube refuses < and >')
        if starts and (starts[0] != 0 or len(starts) < 3 or min(b - a for a, b in zip(starts, starts[1:] + [e['length']])) < 10):
            bad.append(f'{name}: chapters start at 0, are three or more, and 10 s or longer each')
        out = root / 'youtube' / d['slug']
        out.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(mp4, out / f"{d['slug']}.mp4")
        (out / 'youtube.md').write_text(f"# Title\n\n{d['title']}\n\n# Description\n\n```text\n{desc}\n```\n\n# Tags\n\n```text\n{tags}\n```\n", encoding='utf-8')
        if d.get('thumbnail'):
            pages.append([str(thumb_page(root, v, d['thumbnail'])), str(out / 'thumbnail.jpg')])
    if pages:
        r = subprocess.run([tool('node'), str(SCRIPTS / 'thumbs.mjs'), json.dumps(pages)], capture_output=True, text=True, env=ENV)
        if r.returncode:
            bad.append(f'thumbnails: {r.stderr[-600:]}')
        bad += r.stdout.split('\n')[:-1]
    if (root / 'youtube').exists():
        (root / 'youtube' / 'README.md').write_text('| Video | Length |\n|---|---|\n' + '\n'.join(rows) + '\n', encoding='utf-8')
        print(root / 'youtube')
    return bad
