# Cut, captions, sound

## edl.json

```json
{
  "fps": 30,
  "credit": "Map data © OpenStreetMap contributors",
  "music": { "file": "sound/track.mp3", "title": "Song", "artist": "Name", "license": "CC0", "from": 12, "at": 0, "levels": [[0, 0.6], [6, 1], [40, 1], [44, 0.5]] },
  "cuts": [
    { "shot": "wide", "seconds": 4.5, "caption": "The whole harbour at once" },
    { "shot": "last", "seconds": 7, "in": 0.5, "blurAt": 3.2, "title": { "at": 3.2, "subject": "First look" } }
  ]
}
```

A cut starts where the one before ends, so changing `seconds` moves all that follows.

| Field of a cut | Meaning |
|---|---|
| `shot`, `seconds`, `in` | the clip, how much of it, from which second of the clip |
| `caption`, `captionTop` | the line at the bottom left, or at the top |
| `captionFrom`, `captionTo` | seconds in the cut, when it isn't there for all of it |
| `card` | `{"name": "Container ship", "rows": [["Length", "400 m"], ["Speed", "22 kn"]]}` |
| `dipIn`, `dipOut` | fade from or to black, in seconds |
| `eq` | ffmpeg's `eq`, for a dim shot: `"brightness=0.04:gamma=1.1"` |
| `blurAt` | from this second the picture blurs and darkens, for the title |
| `title` | the end title: `at`, and `subject`; `name`, `line` and `address` come from the series |
| `sounds` | see below |

End on the last shot blurred under the title, not on black.

## Captions: two checks before the render

- **What it covers.** `stills.jpg` has the caption drawn in. It must not sit on the value it talks about, on other
  text, or across a panel's edge. Move the crop or use `captionTop`.
- **What it says.** Only what this frame shows: one ferry is not "ferries". Check a claim about the app in its source.

## Sounds

`"sounds": [{"kind": "click", "at": 1.2, "gain": -4, "pan": 0.3}]`, with `at` in seconds from the start of the cut, so
a sound moves with its picture in a re-cut.

| Kind | |
|---|---|
| `click`, `tick` | a button; something smaller |
| `whoosh` | a move (`seconds`, 0.8) |
| `hit` | a low thump on a title or a hard cut |
| `chime` | done, found, correct (`note` in Hz, 880) |
| `hum` | a quiet bed under a scene (`seconds`, `hz`) |
| `file` | your own: `"file": "sound/horn.wav"`, with `from` and `seconds` |

A sound belongs to something on screen. Two or three a scene are plenty.

## Music

- Use tracks with a licence that allows it, and keep the page or tag that says so. CC0 needs no credit, but give one.
  CC BY needs title, artist and licence: they go into the end title and the YouTube text.
- `from` is the second of the track to start at, `at` the second of the video it enters, `levels` its loudness over
  the video as `[second, 0..1]`.
- Shift `from` until a strong beat falls on a cut, rather than turning the music down around it.
- With music the mix is brought to -14 LUFS, true peak under -1 dBTP. Without music the sound is left as quiet as it
  is, so set `gain` yourself.
- A measurement is not an ear. Tell the user when nobody has listened to it.

## Speed

A 70 s video takes 3-4 minutes to render in 4K on an Apple M5 Pro. Use `--draft` to judge the rhythm. Two things that are far too slow at 4K: rendering the
whole video in a browser instead of only the captions, and ffmpeg's `blend` with an expression.
