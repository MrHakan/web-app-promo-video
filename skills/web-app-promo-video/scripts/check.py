"""Look at the result: checks of a finished video, contact sheets, and a measure of trembling."""
import re
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from kit import DRAFT, FULL, SKILL, edl, ffmpeg, load, probe
from zoom import framed

FONT = SKILL / 'assets' / 'fonts' / 'barlow-semi-condensed-600.woff2'


def font(size):
    try:
        return ImageFont.truetype(str(FONT), size)
    except OSError:  # a Pillow without woff2
        return ImageFont.load_default(size)


def grid(pictures, out, columns=3, width=640):
    """Pictures with a label each to one JPEG."""
    h = width * 9 // 16
    page = Image.new('RGB', (columns * width, -(-len(pictures) // columns) * h))
    for i, (label, im) in enumerate(pictures):
        im = im.resize((width, h), Image.LANCZOS)
        d = ImageDraw.Draw(im)
        d.rectangle(d.textbbox((8, 6), label, font=font(20)), fill='black')
        d.text((8, 6), label, font=font(20), fill='yellow')
        page.paste(im, (i % columns * width, i // columns * h))
    page.save(out, quality=88)
    print(out)


def stills(video):
    """The stills as the video will frame them, with the caption of the cut that uses the shot drawn in."""
    captions = {}
    for c in edl(video)['cuts']:
        if c.get('caption'):
            captions.setdefault(c['shot'], (c['caption'], c.get('captionTop')))
    pictures = []
    for s in load(video / 'shots.json')['shots']:
        boxes = video / 'stills' / f"{s['name']}.json"
        for i, box in enumerate(load(boxes) if boxes.exists() else []):
            im = framed(video / 'stills' / f"{s['name']}-{i}.jpg", box, (960, 540))
            if s['name'] in captions:
                text, top = captions[s['name']]
                d, f, y = ImageDraw.Draw(im, 'RGBA'), font(28), 48 if top else 436
                w = d.textlength(text, font=f)
                d.rectangle((45, y, 67 + w, y + 40), fill=(7, 17, 31, 210))
                d.text((56, y + 3), text, font=f, fill='white')
            pictures.append((f"{s['name']} {i}", im))
    if pictures:
        grid(pictures, video / 'stills.jpg')


def sheet(video, path):
    """A frame of the finished video every 2 s."""
    raw = subprocess.run([ffmpeg(), '-nostdin', '-loglevel', 'error', '-i', str(path), '-vf', "select='isnan(prev_selected_t)+gte(t-prev_selected_t,1.999)',scale=640:360", '-fps_mode', 'vfr', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    frames = np.frombuffer(raw, np.uint8).reshape(-1, 360, 640, 3)
    grid([(f'{2 * i // 60}:{2 * i % 60:02d}', Image.fromarray(f)) for i, f in enumerate(frames)], video / 'contact.jpg', columns=4, width=480)


def flicker(path):
    """Frames in which a part of the picture loses its detail and has it back one or two frames later: a panel that was not drawn in time."""
    w, h, b = 480, 270, 10
    p = subprocess.Popen([ffmpeg(), '-nostdin', '-loglevel', 'error', '-i', str(path), '-vf', f'scale={w}:{h}:flags=area,format=gray', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE)
    last, hits, i = [], [], 0
    while True:
        raw = p.stdout.read(w * h)
        if len(raw) < w * h:
            break
        q = np.frombuffer(raw, np.uint8).reshape(h // b, b, w // b, b).astype(np.float32)
        last = [*last[-3:], (q, q.std(axis=(1, 3)))]
        for gap in (2, 3):
            if len(last) > gap:
                (now, d1), (then, d0) = last[-1], last[-1 - gap]
                same = np.abs(now - then).mean(axis=(1, 3)) < 2
                for k in range(1, gap):
                    if (same & (np.minimum(d0, d1) > 4) & (last[-1 - k][1] < 0.4 * np.minimum(d0, d1))).sum() >= 4:
                        hits.append(i - k)
        i += 1
    p.wait()
    return sorted(set(hits))


def check(video, draft=False):
    """Size, length, loudness, black and frozen stretches. Returns the problems."""
    path = video / f"{video.name}{'-draft' if draft else ''}.mp4"
    if not path.exists():
        return [f'{path} is not there']
    e, got, bad = edl(video), probe(path), []
    err = subprocess.run([ffmpeg(), '-hide_banner', '-nostats', '-i', str(path), '-vf', 'blackdetect=d=0.25:pix_th=0.06,freezedetect=n=0.0005:d=1.5', '-af', 'ebur128=framelog=quiet:peak=true', '-f', 'null', '-'],
                         capture_output=True).stderr.decode(errors='replace')
    loud, peak = re.findall(r'I:\s+(-?[\d.]+|-inf) LUFS', err)[-1], re.findall(r'Peak:\s+(-?[\d.]+|-inf) dBFS', err)[-1]
    want = DRAFT if draft else FULL
    if got['size'] != want:
        bad.append(f"size {got['size']}, not {want}")
    if abs(got['seconds'] - e['length']) > 0.1:
        bad.append(f"length {got['seconds']:.2f} s, not {e['length']:.2f}")
    if e.get('music') and abs(float(loud) + 14) > 1.5:
        bad.append(f'loudness {loud} LUFS, not about -14')
    if float(peak) > -0.9:
        bad.append(f'peak {peak} dBTP, over -1')
    for a, b in re.findall(r'black_start:([\d.]+) black_end:([\d.]+)', err):
        if float(a) < e['length'] - 1.5:
            bad.append(f'black from {a} to {b} s')
    hits = [f"{x / got['fps']:.2f}" for x in flicker(path)]
    if hits:
        bad.append(f"flickers in {len(hits)} frames, first at {', '.join(hits[:5])} s: look at these frames")
    frozen = re.findall(r'freeze_start: ([\d.]+)', err)
    print(f"{video.name}: {got['size'][0]}x{got['size'][1]}, {got['fps']:g} fps, {got['seconds']:.2f} s, {loud} LUFS, {peak} dBTP, {path.stat().st_size / 1e6:.0f} MB")
    if frozen:
        print('  looks like a still picture from', ', '.join(frozen), 's: give the shot a slow push-in or something that moves')
    sheet(video, path)
    return bad


def steps(path, start, x, y, n=512, seconds=2):
    """Motion from frame to frame by phase correlation, in px of a 1920 frame."""
    raw = subprocess.run([ffmpeg(), '-nostdin', '-loglevel', 'quiet', '-ss', str(start), '-t', str(seconds), '-i', str(path), '-vf', f'scale=1920:1080:flags=area,crop={n}:{n}:{x}:{y},format=gray', '-f', 'rawvideo', '-'],
                         capture_output=True).stdout
    f = np.frombuffer(raw, np.uint8).reshape(-1, n, n).astype(float)
    w, out = np.outer(np.hanning(n), np.hanning(n)), []
    for a, b in zip(f, f[1:]):
        A, B = np.fft.fft2((a - a.mean()) * w), np.fft.fft2((b - b.mean()) * w)
        c = np.fft.ifft2(B * A.conj() / (np.abs(A * B) + 1e-3 * np.abs(A * B).max() + 1e-9)).real
        i, j = np.unravel_index(c.argmax(), c.shape)
        s = []
        for k, q in ((i, c[[(i - 1) % n, i, (i + 1) % n], j]), (j, c[i, [(j - 1) % n, j, (j + 1) % n]])):
            d = q[0] - 2 * q[1] + q[2]
            s.append((k - n if k > n // 2 else k) + (0.5 * (q[0] - q[2]) / d if d else 0))
        out.append(s)
    return np.array(out)


def jitter(arg):
    """`file.mp4@start,x,y`: does the move tremble? A smooth move has steps of the same size.
    The window (512 px, corner at x, y of 1920x1080) belongs on still detail away from the middle of the zoom."""
    path, _, w = arg.partition('@')
    w = [float(q) for q in w.split(',') if q] or [0.5]
    start, (x, y) = w[0], [int(v) for v in w[1:3]] or (1300, 484)
    o = steps(path, start, x, y)
    if len(o) < 10:
        sys.exit(f'{path}: no 2 s of video to measure from second {start}')
    rms = float(np.sqrt((np.diff(o, axis=0) ** 2).mean()))
    print(f"{arg}: mean step {np.abs(o).mean():.2f} px, change of step {rms:.3f} px rms: {'smooth' if rms < 0.2 else 'slightly uneven' if rms < 0.6 else 'TREMBLES'}")
    return rms
