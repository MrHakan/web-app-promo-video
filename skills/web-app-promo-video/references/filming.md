# Filming

## series.json

| Field | Meaning |
|---|---|
| `name`, `line`, `address`, `credit` | for the end title: the app, one line, where to find it, credits (map data, fonts) |
| `app` | `{"root": "dist"}`: a folder to serve, relative to the series. Or `{"url": "http://localhost:5173/"}`: a server that is already running |
| `ready` | JS that is true once the app can be filmed, e.g. `window.game?.loaded` |
| `helpers` | a script put in the page before the app, for functions your shots share |
| `patches` | `[["regex", "text"], ...]` applied to the app's HTML and scripts as they load |
| `defaults` | fields for every shot |
| `theme` | `ink`, `text`, `accent`, `second`: colours of the captions, title and thumbnails |

Film a build that doesn't change under you: a finished build folder or a separate checkout, not a dev server somebody
is editing.

## shots.json

`{"defaults": {...}, "shots": [{...}]}`. A shot overrides the video's defaults, and these override the series'.

| Field | Default | Meaning |
|---|---|---|
| `name`, `seconds` | | the clip's name and length; film 0.5-1 s more than the cut needs |
| `path`, `query` | | added to the app's address: `"path": "editor"`, `"query": {"level": "3"}` |
| `size` | `[1920, 1080]` | the page in CSS px. `[1440, 810]` or `[1280, 720]` makes a small interface larger |
| `crop`, `cropTo` | whole page | `[x, y, width]` in CSS px, always 16:9; the picture eases from the first to the second |
| `linear` | false | no easing in that move |
| `maxRatio` | 6 | highest pixel ratio |
| `hide` | | selectors to leave out: tips, cookie bars |
| `only` | | one element, shown full frame |
| `css`, `storage` | | extra style; localStorage before the app starts |
| `context` | | Playwright context options, e.g. `{"colorScheme": "dark", "locale": "en-GB"}` |
| `ready`, `timeout` | 120 s | as in the series, for one shot |
| `preroll`, `warmup` | 1, 1 | seconds of the app's time before and after `setup` |
| `setup` | | JS run once, may `await`; what it returns is printed |
| `afterWarmup` | | JS run once, just before the first frame |
| `perFrame` | | JS on every frame, with `t` (seconds) and `p` (0 to 1) |
| `probe` | | JS whose value is printed after the warm-up: a check that the state is what you think |
| `date`, `seed` | now, none | the clock the app sees; a seed for `Math.random`, for the same scene in every take |
| `timers` | true | false leaves `setTimeout` and `setInterval` on the real clock |

A script can be a string or a list of lines.

## Helpers in the page

- `__promo.cursor(x, y, down)`: draws a pointer. The real one is never in the pictures.
- `__promo.mouse('click', x, y)`, `__promo.key('Escape')`: events for the app. These are not trusted events, so what
  needs a real user gesture (full screen, clipboard) doesn't open: set that state another way.
- `__promo.center('selector')`, `__promo.ease(p)`, `__promo.mix(a, b, p)`.
- `__promo.once('open', t > 1.2, () => ...)`: once, at that moment in `perFrame`.
- `__film.step(ms)`: moves the app's time. `for (let i = 0; i < 300; i++) __film.step(33)` in `setup` skips ahead 10 s.

The example's `helpers.js` has `goAndClick(t, from, to, at)`: the pointer glides somewhere and clicks.

## What the clock reaches

`performance.now`, `Date`, `requestAnimationFrame`, timers, CSS animations and transitions all follow the virtual
clock. These do not:

- a **Web Worker** has its own clock. If a simulation runs in one, look for a mode that runs it in the page;
- **video and audio elements** play in real time: seek them in `perFrame` (`video.currentTime = t`);
- the **network** answers in real time. Wait for it in `setup` (`await`), or have the data ready with `warmup`;
- `requestAnimationFrame` apps that measure `event.timeStamp`.

If the app hangs while loading, try `"timers": false`.

## Framing

- Look at the crop as a picture: the subject whole, nothing cut in half at the edge, no empty corner.
- One panel out of a busy page: hide its neighbours, or use `only`.
- Text has to be readable on a phone. If it isn't in `stills.jpg`, crop tighter or make the page smaller.
- A still panel needs a slow push-in (5-10 % over the shot), or it looks like a frozen video.
- When the picture has to prove the caption (a value changes, a lamp answers), stay on it for 2-3 s.
- Several shots of one event need the same state: same `seed`, `date`, speed, position.

## Coarse steps

Many simulations work out positions only a few times a second and draw them in between. The app looks smooth, but
`perFrame` code that reads the raw position jumps at every step. Give `helpers.js` a function that puts things at the
place where they are drawn, runs the shot's code, and puts them back:

```js
window.__promo.around = (fn) => {
  const a = game.accumulator / game.stepSeconds, kept = [];
  for (const s of game.ships) {
    kept.push([s, s.x, s.y]);
    s.x = s.previousX + (s.x - s.previousX) * a;
    s.y = s.previousY + (s.y - s.previousY) * a;
  }
  try { return fn(); } finally { for (const [s, x, y] of kept) { s.x = x; s.y = y; } }
};
```

Every `perFrame` then runs through it. Leave it out for a shot that steps the simulation itself.

## Measuring smoothness

`promo.py jitter clips/panel.mp4@1,60,300` takes 2 s from second 1 and a 512 px window with its corner at (60, 300) of
a 1920x1080 picture. It compares each step of the motion with the one before.

| px rms | |
|---|---|
| under 0.2 | smooth |
| 0.2 to 0.6 | slightly uneven |
| over 0.6 | people see it tremble |

Put the window on detail that stands still in the app and away from the middle of the zoom: in the middle, and over
things that move by themselves, the number means nothing. Measure two or three places before you believe a bad one.

## Why the pictures are taken this way

Three things in the browser look right and are not. `capture.mjs` deals with all of them; keep it that way.

- **A moving screenshot `clip`** is rounded to whole pixels. A zoom that should move 0.3 px a frame moves 0, 0, 1, 0, 0, 1.
- **`clip.scale` above 1** makes the page redraw at a new size for every picture, and panels that are not redrawn in
  time come out blank: 80 of 180 frames in the bundled example. The browser starts at the high ratio instead
  (`--force-device-scale-factor`): 0 of 180.
- **The memory for drawn layers** runs out at high ratios, and parts of a panel are left out: 75 of 150 frames in a
  page with many layers at 4x. With `--force-gpu-mem-available-mb` raised: 0 of 150.

`check` looks for parts of the picture that vanish for a frame or two. One cause is left that belongs to the app: a
canvas that is resized is cleared, and if the app draws it only on its next frame, one frame is black. People see that
flash too. Draw right after the resize, in the app.
