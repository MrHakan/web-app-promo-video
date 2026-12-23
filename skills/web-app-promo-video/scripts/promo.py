#!/usr/bin/env python3
"""Films a web app into 4K feature videos. Run it in a series folder (the one with series.json).

  promo.py setup                              install Python packages, Playwright and Chromium (once; about 600 MB)
  promo.py new <folder> [--app <folder|url>]  a new series, filled with a working example
  promo.py still <video> [shot,shot] [--at 1,3.5]     three pictures per shot, and stills.jpg with the captions drawn in
  promo.py shoot <video> [shot,shot] [--draft] [--lanes 3]   film the shots to clips/
  promo.py render <video>... [--draft]        cut, captions, sound, finished MP4, check
  promo.py check <video>... [--draft]         check a finished video again, write contact.jpg
  promo.py jitter <file.mp4>[@start,x,y]...   measure whether a slow move trembles
  promo.py youtube [video,video]              thumbnails and texts into youtube/

--draft films at 720p and 15 fps, for a quick look. A video is named by its folder or the start of it (v01)."""
import argparse
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from kit import DRAFT, FULL, HOME, SCRIPTS, SKILL, edl, load, series_dir, video_dir

WIN = os.name == 'nt'
PYTHON = HOME / '.venv' / ('Scripts/python.exe' if WIN else 'bin/python')
PLAYWRIGHT = '1.66.1'
# What the programs started here get to see. Not the whole environment: an agent's holds API keys, which are no business
# of npm packages or of the page that is filmed, and a PYTHONPATH meant for another Python.
PASS_ON = ('PATH', 'HOME', 'USER', 'LANG', 'LC_ALL', 'TMPDIR', 'TEMP', 'TMP', 'DISPLAY', 'WAYLAND_DISPLAY', 'XDG_RUNTIME_DIR', 'XDG_CACHE_HOME',
           'SYSTEMROOT', 'SYSTEMDRIVE', 'COMSPEC', 'PATHEXT', 'WINDIR', 'USERPROFILE', 'APPDATA', 'LOCALAPPDATA', 'PROGRAMFILES', 'PROGRAMDATA',
           'HTTP_PROXY', 'HTTPS_PROXY', 'NO_PROXY', 'http_proxy', 'https_proxy', 'no_proxy', 'NODE_EXTRA_CA_CERTS', 'SSL_CERT_FILE',
           'PLAYWRIGHT_BROWSERS_PATH', 'BROWSER_EXECUTABLE_PATH', 'FFMPEG')
ENV = {**{k: os.environ.get(k) for k in PASS_ON if os.environ.get(k)}, 'PROMO_HOME': str(HOME)}


def tool(name):
    return shutil.which(name) or sys.exit(f'{name} is not installed or not on PATH')


def setup():
    node, npm = tool('node'), tool('npm')
    major = int(subprocess.run([node, '-v'], capture_output=True, text=True).stdout.lstrip('v').split('.')[0])
    if major < 20:
        sys.exit(f'node {major} is too old: 20 or newer')
    HOME.mkdir(parents=True, exist_ok=True)
    if not PYTHON.exists():
        subprocess.run([sys.executable, '-m', 'venv', str(HOME / '.venv')], check=True, env=ENV)
    subprocess.run([str(PYTHON), '-m', 'pip', 'install', '-q', '--disable-pip-version-check', '-r', str(SKILL / 'requirements.txt')], check=True, env=ENV)
    (HOME / 'package.json').write_text(json.dumps({'private': True, 'dependencies': {'playwright': PLAYWRIGHT}}))
    subprocess.run([npm, 'install', '--no-audit', '--no-fund', '--loglevel', 'error'], cwd=HOME, check=True, env=ENV)
    subprocess.run([node, str(HOME / 'node_modules' / 'playwright' / 'cli.js'), 'install', 'chromium', '--no-shell'], check=True, env=ENV)
    print(f'ready: {HOME}')


def new(folder, app):
    to = Path(folder).resolve()
    if to.exists() and any(to.iterdir()):
        sys.exit(f'{to} is not empty')
    shutil.copytree(SKILL / 'assets' / 'template', to, dirs_exist_ok=True)
    if app:
        s = load(to / 'series.json')
        s['app'] = {'url': app} if '://' in app else {'root': os.path.relpath(Path(app).resolve(), to)}
        s.pop('ready'), s.pop('patches')
        s.update(name=to.name, line='', address='', defaults={})
        page = {'shots': [{'name': 'page', 'seconds': 5, 'crop': [0, 0, 1920], 'cropTo': [96, 54, 1728]}]}
        cuts = {'fps': 30, 'cuts': [{'shot': 'page', 'seconds': 4.5, 'caption': 'What this shows'}]}
        for name, data in (('series.json', s), ('v01-first-look/shots.json', page), ('v01-first-look/edl.json', cuts), ('youtube.json', {'videos': {}})):
            (to / name).write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        shutil.rmtree(to / 'app')
    print(f'{to}\nNext: cd there, then `promo.py still v01`')


def film(video, names, flags, lanes):
    """Film the shots side by side, each in a browser of its own."""
    v, root = video_dir(video), series_dir()
    have = [s['name'] for s in load(v / 'shots.json')['shots']]
    names = names.split(',') if names else have
    if set(names) - set(have):
        sys.exit(f"no such shot: {', '.join(sorted(set(names) - set(have)))} (there are: {', '.join(have)})")
    draft = '--draft' in flags

    def one(n):
        r = subprocess.run([tool('node'), str(SCRIPTS / 'capture.mjs'), str(root), str(v), n, *flags], capture_output=True, text=True, env=ENV)
        if not r.returncode and '--still' not in flags:
            frames, (w, h) = v / 'frames' / n, DRAFT if draft else FULL
            (v / 'clips').mkdir(exist_ok=True)
            fps = 15 if draft else {**load(root / 'series.json').get('defaults', {}), **load(v / 'shots.json').get('defaults', {})}.get('fps', 30)
            z = subprocess.run([sys.executable, str(SCRIPTS / 'zoom.py'), str(frames), str(fps), str(v / 'clips' / f"{n}{'-draft' if draft else ''}.mp4"), str(w), str(h)], capture_output=True, text=True, env=ENV)
            r.returncode, r.stderr = z.returncode, r.stderr + z.stderr
            shutil.rmtree(frames, ignore_errors=True)
        print((r.stdout + r.stderr[-1500:]).strip(), flush=True)
        return n, r.returncode

    with ThreadPoolExecutor(lanes) as ex:
        bad = [n for n, code in ex.map(one, names) if code]
    if bad:
        sys.exit(f"FAILED: {', '.join(bad)}")
    print(f'all {len(names)} shots ok')
    return v


def render(video, draft):
    from check import check
    from cut import cut, lay
    from sound import mix
    v = video_dir(video)
    cut(v, draft)
    line = v / 'build' / 'timeline.json'
    line.write_text(json.dumps(edl(v)), encoding='utf-8')
    subprocess.run([tool('node'), str(SCRIPTS / 'captions.mjs'), str(series_dir()), str(v), str(line), *(['--draft'] if draft else [])], check=True, env=ENV)
    mix(v)
    lay(v, draft)
    return check(v, draft)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('command', choices=['setup', 'new', 'still', 'shoot', 'render', 'check', 'jitter', 'youtube'])
    p.add_argument('args', nargs='*')
    p.add_argument('--app')
    p.add_argument('--at')
    p.add_argument('--draft', action='store_true')
    p.add_argument('--lanes', type=int, default=3)
    a = p.parse_intermixed_args()
    if a.command == 'setup':
        return setup()
    if a.command == 'new':
        return new(a.args[0] if a.args else p.error('new: which folder?'), a.app)
    if not PYTHON.exists():
        sys.exit(f'not set up yet: python3 {Path(__file__).resolve()} setup')
    if Path(sys.prefix).resolve() != (HOME / '.venv').resolve():
        sys.exit(subprocess.call([str(PYTHON), str(Path(__file__).resolve()), *sys.argv[1:]], env=ENV))
    if a.command != 'youtube' and not a.args:
        p.error(f'{a.command}: which {"file" if a.command == "jitter" else "video"}?')
    if sys.platform == 'darwin' and a.command in ('shoot', 'render'):
        subprocess.Popen(['caffeinate', '-i', '-w', str(os.getpid())])  # awake until this command ends
    if a.command in ('still', 'shoot'):
        flags = (['--still'] if a.command == 'still' else []) + (['--draft'] if a.draft else []) + (['--at', a.at] if a.at else [])
        v = film(a.args[0], a.args[1] if len(a.args) > 1 else None, flags, a.lanes)
        if a.command == 'still':
            from check import stills
            stills(v)
        return
    if a.command == 'jitter':
        from check import jitter
        sys.exit(max(jitter(x) for x in a.args) >= 0.6)
    if a.command == 'youtube':
        from youtube import build
        bad = build(series_dir(), a.args[0].split(',') if a.args else None)
    else:
        from check import check
        bad = [f'{v}: {b}' for v in a.args for b in (render(v, a.draft) if a.command == 'render' else check(video_dir(v), a.draft))]
    print('\n'.join(['PROBLEMS:', *bad]) if bad else 'no problems found')
    sys.exit(bool(bad))


if __name__ == '__main__':
    main()
