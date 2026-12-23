"""Frames and the framing of each (boxes.json, fractions of the picture) to a clip: zoom.py <frames dir> <fps> <out.mp4> <width> <height>

Each frame is resampled from its own framing with a Lanczos filter, so a slow zoom moves by fractions of a pixel."""
import json
import os
import subprocess
import sys
from multiprocessing import Pool

from PIL import Image

from kit import ffmpeg

Image.MAX_IMAGE_PIXELS = None


def framed(path, box, size):
    im = Image.open(path).convert('RGB')
    box = (max(0, box[0] * im.width), max(0, box[1] * im.height), min(im.width, box[2] * im.width), min(im.height, box[3] * im.height))
    return im if im.size == size and box == (0, 0, *size) else im.resize(size, Image.LANCZOS, box=box)


def one(a):
    return framed(*a).tobytes()


if __name__ == '__main__':
    d, fps, out, w, h = sys.argv[1:6]
    size = (int(w), int(h))
    with open(os.path.join(d, 'boxes.json')) as f:
        jobs = [(os.path.join(d, f'{i:05d}.jpg'), box, size) for i, box in enumerate(json.load(f))]
    enc = subprocess.Popen([ffmpeg(), '-nostdin', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', fps, '-i', '-',
                            '-vf', 'scale=out_color_matrix=bt709:out_range=tv,setsar=1', '-c:v', 'libx264', '-crf', '13', '-preset', 'fast', '-pix_fmt', 'yuv420p',
                            '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', out], stdin=subprocess.PIPE)
    with Pool(min(5, os.cpu_count() or 2)) as p:
        for b in p.imap(one, jobs, chunksize=2):
            enc.stdin.write(b)
    enc.stdin.close()
    sys.exit(enc.wait())
