"""The sound: effects placed on the cuts, music under them (build/mix.wav, 48 kHz stereo).

Effects are on the cut they belong to, with times counted from its start, so they move with it in a re-cut:
  "sounds": [{"kind": "click", "at": 1.2, "gain": -4, "pan": 0.3}, {"kind": "file", "file": "sound/horn.wav", "at": 0}]
Kinds made here: click, tick, whoosh, hit, chime (note, Hz), hum (a bed; seconds). With music the mix goes to -14 LUFS."""
import re
import subprocess
import sys

import numpy as np

from kit import edl, ff, ffmpeg

SR = 48000


def noise(n, lo, hi, seed):
    """Noise between two frequencies, peak 1."""
    spec = np.fft.rfft(np.random.default_rng(seed).standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    x = np.fft.irfft(spec * np.exp(-(np.maximum(0, lo - f) / (0.3 * lo + 1)) ** 2 - (np.maximum(0, f - hi) / (0.3 * hi)) ** 2), n)
    return x / np.abs(x).max()


def make(s, cut):
    kind, seed = s['kind'], s.get('seed', 1)
    span = lambda sec: np.arange(int(sec * SR)) / SR
    if kind in ('click', 'tick'):
        t = span(0.06)
        x = noise(len(t), 1500, 6000 if kind == 'click' else 3500, seed) * np.exp(-t * 160) + 0.5 * np.sin(2 * np.pi * (1900 if kind == 'click' else 1200) * t) * np.exp(-t * 120)
        return x * (0.5 if kind == 'click' else 0.25)
    if kind == 'whoosh':
        t = span(s.get('seconds', 0.8))
        p, bands = t / t[-1], [(150, 500), (400, 1200), (1000, 3000), (2500, 7000)]
        x = sum(noise(len(t), lo, hi, seed + i) * np.exp(-((p - 0.25 - 0.17 * i) / 0.16) ** 2) for i, (lo, hi) in enumerate(bands))
        return 0.35 * x * np.sin(np.pi * p) ** 2
    if kind == 'hit':
        t = span(1.2)
        return 0.6 * np.sin(2 * np.pi * (45 * t + 75 / 18 * (1 - np.exp(-18 * t)))) * np.exp(-t * 4.5) + 0.12 * noise(len(t), 200, 2500, seed) * np.exp(-t * 45)
    if kind == 'chime':
        t, f = span(1.8), s.get('note', 880)
        return 0.22 * sum(a * np.sin(2 * np.pi * f * k * t) * np.exp(-t * d) for k, a, d in ((1, 1, 3), (2.01, 0.4, 5), (3.02, 0.2, 8))) * np.minimum(1, t / 0.004)
    if kind == 'hum':
        t = span(s.get('seconds', cut['seconds'] - s.get('at', 0)))
        return 0.06 * noise(len(t), 40, s.get('hz', 320), seed) * np.clip(np.minimum(t, t[-1] - t) / 0.6, 0, 1)
    if kind == 'file':
        raw = subprocess.run([ffmpeg(), '-nostdin', '-loglevel', 'error', '-ss', str(s.get('from', 0)), *(['-t', str(s['seconds'])] if 'seconds' in s else []),
                              '-i', str(s['path']), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True).stdout
        if not raw:
            sys.exit(f"cannot read the sound {s['path']}")
        return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(float)
    sys.exit(f'unknown sound "{kind}": click, tick, whoosh, hit, chime, hum or file')


def lufs(path):
    err = subprocess.run([ffmpeg(), '-hide_banner', '-nostats', '-i', str(path), '-af', 'ebur128=framelog=quiet', '-f', 'null', '-'], capture_output=True).stderr.decode()
    return float(re.findall(r'I:\s+(-?[\d.]+|-inf) LUFS', err)[-1])


def level(points):
    """Music level over the video from [[second, gain], ...], straight lines between the points, as an ffmpeg expression."""
    e = str(points[-1][1])
    for (t0, g0), (t1, g1) in reversed(list(zip(points, points[1:]))):
        e = f'if(lt(t,{t1}),{g0}+({g1 - g0:.4f})*clip((t-{t0})/{max(0.01, t1 - t0):.3f},0,1),{e})'
    return e


def mix(video):
    e = edl(video)
    end, out = e['length'], video / 'build' / 'mix.wav'
    x, n = np.zeros((int(end * SR), 2)), 0
    for c in e['cuts']:
        for s in c.get('sounds', []):
            y = make({**s, 'path': video / s['file']} if 'file' in s else s, c) * 10 ** (s.get('gain', 0) / 20)
            if y.ndim == 1:
                a = (s.get('pan', 0) + 1) * np.pi / 4
                y = np.stack([y * np.cos(a), y * np.sin(a)], axis=1) * 2 ** 0.5
            i = int((c['start'] + s.get('at', 0)) * SR)
            m = min(len(y), len(x) - i)
            x[i:i + m] += y[:m]
            n += 1
    peak = np.abs(x).max()
    if peak > 0.8:
        x *= 0.8 / peak
    raw = ['-f', 'f32le', '-ar', SR, '-ac', '2', '-i', 'pipe:0']
    data = x.astype(np.float32).tobytes()
    m = e.get('music')
    if not m:
        r = subprocess.run([ffmpeg(), '-hide_banner', '-loglevel', 'error', '-y', *map(str, raw), '-c:a', 'pcm_s24le', str(out)], input=data)
        if r.returncode:
            sys.exit('the sound could not be written')
        print(f'sound: {n} effects, no music')
        return
    track = video / m['file']
    if not track.exists():
        sys.exit(f'no music file: {track}')
    fx, at = video / 'build' / 'effects.wav', m.get('at', 0)
    subprocess.run([ffmpeg(), '-hide_banner', '-loglevel', 'error', '-y', *map(str, raw), '-c:a', 'pcm_s24le', str(fx)], input=data, check=True)
    ff('-ss', m.get('from', 0), '-i', track, '-i', fx, '-filter_complex',
       f'[0:a]aresample={SR},aformat=channel_layouts=stereo,volume={-18.5 - lufs(track):.2f}dB,adelay={int(at * 1000)}:all=1,afade=t=in:st={at}:d=1.5,afade=t=out:st={end - 2.2}:d=2.2,'
       f"volume='{level(m.get('levels') or [[0, 1]])}':eval=frame,apad,atrim=0:{end}[m];"
       f'[m][1:a]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-2:LRA=14,aresample={SR},atrim=0:{end}[o]', '-map', '[o]', '-c:a', 'pcm_s24le', out)
    print(f'sound: {n} effects, music "{m["title"]}", {lufs(out):.1f} LUFS')
