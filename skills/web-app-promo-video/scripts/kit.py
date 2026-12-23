"""Shared by the scripts: the tools, the series folder, a video's timeline."""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
SKILL = SCRIPTS.parent
# Python packages, Playwright and its Chromium live here, wherever the skill itself is installed.
HOME = Path(os.environ.get('PROMO_HOME') or Path.home() / '.cache' / 'web-app-promo-video')
FULL, DRAFT = (3840, 2160), (1280, 720)


def ffmpeg():
    """$FFMPEG, else the one on PATH, else the one `setup` installed."""
    found = os.environ.get('FFMPEG') or shutil.which('ffmpeg')
    if found:
        return found
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        sys.exit('no ffmpeg found: run `promo.py setup`, or set FFMPEG to its path')


def ff(*args, **kw):
    """Run ffmpeg quietly; stop with its own words when it fails."""
    r = subprocess.run([ffmpeg(), '-nostdin', '-hide_banner', '-loglevel', 'error', '-y', *map(str, args)],
                       stderr=subprocess.PIPE, **kw)
    if r.returncode:
        sys.exit('ffmpeg failed:\n' + r.stderr.decode(errors='replace')[-1500:])
    return r


def probe(path):
    """{'seconds', 'size', 'fps'} of a video (ffprobe is not always there)."""
    err = subprocess.run([ffmpeg(), '-hide_banner', '-i', str(path)], capture_output=True).stderr.decode(errors='replace')
    d = re.search(r'Duration: (\d+):(\d+):([\d.]+)', err)
    v = re.search(r'Video:.*?(\d{3,5})x(\d{3,5}).*?([\d.]+) fps', err, re.S)
    if not d or not v:
        sys.exit(f'cannot read {path}')
    return {'seconds': int(d[1]) * 3600 + int(d[2]) * 60 + float(d[3]), 'size': (int(v[1]), int(v[2])), 'fps': float(v[3])}


def load(path):
    try:
        return json.loads(Path(path).read_text(encoding='utf-8'))
    except FileNotFoundError:
        sys.exit(f'missing: {path}')
    except json.JSONDecodeError as e:
        sys.exit(f'{path}: {e}')


def series_dir():
    """The folder with series.json: here or above."""
    for d in [Path.cwd(), *Path.cwd().parents]:
        if (d / 'series.json').exists():
            return d
    sys.exit('no series.json here or above: `promo.py new <folder>` makes a series')


def video_dir(name):
    """A video's folder, by its name or the start of it (v01)."""
    root = series_dir()
    hits = [d for d in sorted(root.iterdir()) if (d / 'shots.json').exists() and (d.name == name or d.name.startswith(name + '-'))]
    if len(hits) != 1:
        sys.exit(f'{name}: ' + ('no such video' if not hits else 'more than one: ' + ', '.join(d.name for d in hits)))
    return hits[0]


def edl(video):
    """edl.json with `start` and `end` worked out for each cut, and the video's `length`."""
    e = load(video / 'edl.json')
    e.setdefault('fps', 30)
    t = 0
    for c in e['cuts']:
        c['start'], c['end'] = round(t, 3), round(t + c['seconds'], 3)
        t = c['end']
    e['length'] = t
    return e
