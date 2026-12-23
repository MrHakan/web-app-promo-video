"""The picture: cut the clips together (build/cut.mp4), and lay captions and sound over that for the finished video."""
import subprocess
import sys

from kit import DRAFT, FULL, edl, ff, ffmpeg, probe


def intermediate(draft):
    """The Mac's hardware encoder at a rate with nothing to see lost, else x264 at high quality."""
    if draft:
        return ['-c:v', 'libx264', '-crf', '24', '-preset', 'veryfast', '-pix_fmt', 'yuv420p']
    if sys.platform == 'darwin' and b'h264_videotoolbox' in subprocess.run([ffmpeg(), '-hide_banner', '-encoders'], capture_output=True).stdout:
        return ['-c:v', 'h264_videotoolbox', '-b:v', '220M', '-profile:v', 'high', '-pix_fmt', 'yuv420p']
    return ['-c:v', 'libx264', '-crf', '12', '-preset', 'veryfast', '-pix_fmt', 'yuv420p']


def cut(video, draft=False):
    e = edl(video)
    (w, h), build = DRAFT if draft else FULL, video / 'build'
    build.mkdir(exist_ok=True)
    inputs, graph, names = [], [], []
    for i, c in enumerate(e['cuts']):
        src = video / 'clips' / f"{c['shot']}{'-draft' if draft else ''}.mp4"
        if not src.exists():
            sys.exit(f"no clip for {c['shot']}: `promo.py shoot {video.name} {c['shot']}{' --draft' if draft else ''}`")
        t0, n = c.get('in', 0), c['seconds']
        have = probe(src)
        if have['seconds'] + 0.02 < t0 + n:
            sys.exit(f"{c['shot']}: the cut needs {t0 + n:.2f} s of the clip, it has {have['seconds']:.2f}")
        if have['size'] != (w, h):
            sys.exit(f"{c['shot']}: the clip is {have['size']}, not {(w, h)}: film it again")
        inputs += ['-i', src]
        f = [f"[{i}:v]trim=start={t0}:duration={n},setpts=PTS-STARTPTS,fps={e['fps']},scale={w}:{h}:flags=lanczos,setsar=1"]
        if 'eq' in c:
            f.append(f"eq={c['eq']}")
        if 'dipIn' in c or i == 0:
            f.append(f"fade=t=in:st=0:d={c.get('dipIn', 0.12)}")
        if 'dipOut' in c:
            f.append(f"fade=t=out:st={n - c['dipOut']:.3f}:d={c['dipOut']}")
        if 'blurAt' in c:
            # Into the title: blurred at a quarter of the size, where it looks the same, and faded in over the sharp
            # picture. (A `blend` worked out pixel by pixel takes ten minutes at 4K.)
            b = c['blurAt']
            graph += [','.join(f) + f'[p{i}]', f'[p{i}]split[a{i}][b{i}]',
                      f'[b{i}]trim=start={b},scale={w // 4}:{h // 4}:flags=area,gblur=sigma={w / 480:.1f},colorchannelmixer=rr=0.45:gg=0.45:bb=0.45,'
                      f'scale={w}:{h}:flags=bicubic,format=yuva420p,fade=t=in:st={b}:d=1.2:alpha=1[q{i}]',
                      f'[a{i}][q{i}]overlay=format=yuv420:eof_action=pass,setsar=1[c{i}]']
        else:
            graph.append(','.join(f) + f'[c{i}]')
        names.append(f'[c{i}]')
    graph.append(''.join(names) + f'concat=n={len(names)}:v=1:a=0,format=yuv420p[v]')
    ff(*inputs, '-filter_complex', ';'.join(graph), '-map', '[v]', *intermediate(draft), '-r', e['fps'], build / 'cut.mp4')
    print(f"cut: {len(names)} shots, {e['length']:.1f} s")


def lay(video, draft=False):
    e = edl(video)
    (w, h), build, end = DRAFT if draft else FULL, video / 'build', e['length']
    out = video / f"{video.name}{'-draft' if draft else ''}.mp4"
    ff('-i', build / 'cut.mp4', '-safe', '0', '-f', 'concat', '-i', build / 'overlay' / 'list.txt', '-i', build / 'mix.wav',
       '-filter_complex', f"[0:v]fade=t=out:st={end - 1.3:.2f}:d=1.2[b];[1:v]fps={e['fps']},scale={w}:{h}:out_color_matrix=bt709:out_range=tv,format=yuva420p[o];"
                          '[b][o]overlay=format=yuv420:eof_action=repeat,setsar=1,format=yuv420p[v]',
       '-map', '[v]', '-map', '2:a', '-t', end, '-c:v', 'libx264', *(['-crf', '24', '-preset', 'veryfast'] if draft else ['-crf', '17', '-preset', 'medium']),
       '-profile:v', 'high', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', out)
    print(f'video: {out} ({out.stat().st_size / 1e6:.0f} MB)')
    return out
