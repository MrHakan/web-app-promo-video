---
name: web-app-promo-video
description: Films a web app or browser game into 4K promo, demo and feature videos, with smooth zooms, captions, sound, a YouTube thumbnail and texts. Use when asked for a promo video, product demo, trailer, feature tour or YouTube video of something that runs in a browser, or when a screen recording of one stutters, trembles in a zoom or looks soft.
license: MIT
compatibility: macOS, Linux or Windows with Python 3.9+, Node.js 20+ and network access for the first setup (about 600 MB). A GPU is needed for heavy WebGL.
metadata:
  author: MrHakan
  version: "1.0.0"
---

# Web app promo videos

The app is filmed frame by frame on a virtual clock, not recorded live: every frame is exactly 1/30 s of the app's own
time, however long it takes to draw. Then the clips are cut, captioned, mixed and checked.

`promo.py` below is `scripts/promo.py` in this skill's folder. Call it by its full path, from the series folder.

## Start

```bash
python3 <skill>/scripts/promo.py setup                       # once per machine
python3 <skill>/scripts/promo.py new <folder>                # a working example, with a small demo app
python3 <skill>/scripts/promo.py new <folder> --app <dir|url>  # the same files, pointed at your app
```

Never run it for the first time on the real app: make the example, `shoot` and `render` it with `--draft`, and only
then write shots. That tells a broken setup apart from a broken shot.

A series is a folder with `series.json` (the app, its name, colours) and one folder per video:

| File | What | Fields |
|---|---|---|
| `shots.json` | what to film | [references/filming.md](references/filming.md) |
| `edl.json` | the cut: order, captions, title, sounds, music | [references/editing.md](references/editing.md) |
| `youtube.json` (series) | thumbnails, titles, descriptions | [references/youtube.md](references/youtube.md) |

## Steps

1. **Plan.** List what the app does that is worth seeing, group related things into one video, and show the user one
   table: title, scenes, length. 45-90 s a video, 5-10 s a scene. Wait for a yes before filming a series.
2. **Read the app's source** for how to reach each state (URL parameters, storage, global objects, selectors). Set the
   state with code in `setup`; click only what the viewer should see clicked.
3. **Stills:** `promo.py still v01`. Open `v01-*/stills.jpg` and look at every picture: is the subject in the frame,
   is a panel cut in half, does the caption cover the thing it talks about, is it true? Fix and repeat. Stills take
   seconds, so do the thinking here.
4. **Film:** `promo.py shoot v01` (or only some shots: `promo.py shoot v01 wide,panel`). It must end in `all N shots ok`.
5. **Render:** `promo.py render v01`. It must end in `no problems found`.
6. **Look at the result yourself:** `contact.jpg`, and the frames around anything `check` names. Do not call a video
   done from the exit code alone.
7. **YouTube:** `promo.py youtube`. Look at each thumbnail.

Uploading, posting and spending money are the user's to do or to order.

After a change: `still`, `shoot` for only the changed shots, `render`, `youtube`. The last one copies the video, so
without it the folder keeps the old one.

## Rules that cost a re-shoot when broken

- **Zoom with `crop` and `cropTo` only.** A moving screenshot clip snaps to whole pixels and a slow zoom trembles. The
  kit films one box that stays still, at a high pixel ratio, and makes the move afterwards in fractions of a pixel.
- **Sharpness comes from the pixel ratio at filming**, never from upscaling. The kit picks 3840 / the tightest crop, up
  to 6. When `shoot` says `soft`, use a smaller page (`size`) or a wider crop.
- **Lift the app's own limit on the ratio.** Many canvas apps have `Math.min(devicePixelRatio, 2)`: replace it with
  `patches` in `series.json`, or the canvas is soft beside sharp text.
- **The camera follows what is drawn.** An app that moves things in coarse steps and smooths them when drawing makes a
  camera tied to the raw position jump. See "Coarse steps" in filming.md.
- **Fix defects in the app, not in the edit.** Tell the user what you found; don't hide it under a caption or a cut.
- **Show the thing being done**, not a tour of panels.
- **Captions:** six words or fewer, one idea, only what that frame shows.
- **Only claim what you measured.** `promo.py jitter clip.mp4@start,x,y` for smoothness; say so if nobody has listened
  to the sound.
- **Music and fonts need a licence** that allows it. Write the credit in `edl.json`; never guess an artist.

## When something is wrong

| You see | Do |
|---|---|
| `not ready after 120 s` | `ready` in `series.json` never came true: test it in the app's console |
| A black or empty canvas | more `warmup`; the app may draw only when something changes |
| A panel without its background | `"maxRatio": 4` on that shot |
| `flickers in N frames` | look at them: blinking lamps are fine. A canvas that is black for one frame is resized by the app: see the end of filming.md |
| `looks like a still picture` | a slow push-in: `cropTo` a little smaller than `crop` |
| An animation that doesn't run | it uses a Worker's clock or a video element: see "What the clock reaches" in filming.md |
| Filming is slow or crashes | `--lanes 1` |
