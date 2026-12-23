# Web app promo video

A skill for coding agents that films a web app or browser game into 4K promo and feature videos: smooth zooms,
captions, sound, a thumbnail and the texts for YouTube. It works in **Claude Code**, **Codex** and **Hermes Agent**,
and the scripts also run by hand.

![The bundled example: a small orrery app, filmed by the skill](docs/example.gif)

You ask for a video; the agent plans the scenes, shows you stills, films, cuts, checks the result and hands you an MP4.
You upload it.

## Why not a screen recorder

A recorder takes what the screen shows, dropped frames included. Here the app runs on a virtual clock and every frame is
drawn in full before the next, so a heavy 3D scene is as smooth as a button. Three problems it takes care of:

| Problem | Cause | What the skill does |
|---|---|---|
| Soft picture when zoomed in | filmed at 1x, then enlarged | films at the ratio the tightest crop needs, up to 6x |
| Slow zooms tremble | the browser's screenshot area moves by whole pixels | films a box that stays still and moves inside it by fractions of a pixel |
| Panels blink | the browser redraws the page for each picture, or runs out of memory for it | starts the browser at the high ratio with more memory, and checks the video for blinks |

## Install

You need Python 3.9 or newer and Node.js 20 or newer. FFmpeg is used if you have it and installed if you don't.

### All three at once

```bash
npx skills add MrHakan/web-app-promo-video -g -a claude-code -a codex -a hermes-agent
```

Leave out the agents you don't use. Without `-g` it goes into the current project only.
Update with `npx skills update -g web-app-promo-video`.

### Claude Code

As a plugin, inside Claude Code:

```text
/plugin marketplace add MrHakan/web-app-promo-video
/plugin install web-app-promo-video@mrhakan
```

Call it with `/web-app-promo-video:web-app-promo-video`, or just describe the video you want.

### Codex

```bash
codex plugin marketplace add MrHakan/web-app-promo-video
codex plugin add web-app-promo-video@mrhakan
```

Start a new session and name the skill with `$web-app-promo-video` (`/skills` lists it). Codex only sees the names of
skills at first, so naming it is surer than describing the video.

### Hermes Agent

```bash
hermes skills install MrHakan/web-app-promo-video/skills/web-app-promo-video
```

Call it with `/web-app-promo-video` in a new session, or describe the video.

### First run

The agent does this itself when needed; it downloads about 600 MB, mostly Chromium:

```bash
python3 <skill folder>/scripts/promo.py setup
```

Everything goes to `~/.cache/web-app-promo-video` and Playwright's own browser folder. Set `PROMO_HOME` for another
place.

## Prompts

Copy one and change the details. In Codex put `$web-app-promo-video` in front, in Claude Code or Hermes the slash
command.

**Try it first**

> Set up the web-app-promo-video skill, make its bundled example in ~/promo-test and render it as a draft. Show me the
> contact sheet.

**One promo**

> Make a 60-second promo video of the web app in this repository. Look at the code and the README to find the five
> things most worth showing. Show me the scene list first, then the stills, and film after I say yes.

**A feature video for a release**

> Make a 45-second video about what is new since the tag v2.3.0. Read the merged pull requests, pick what a user would
> notice, and show each thing being used. No narrator, short captions in English.

**A series for YouTube**

> List this app's main features and group them into videos of 45 to 90 seconds. Give me one table: number, title,
> scenes, length. After my yes make the first one as a pilot, with thumbnail and YouTube texts, and stop there.

**An app that is already running**

> Film http://localhost:5173. Dark mode, 1440x810 page so the text is large. Three scenes: create a board, drag a card,
> share it. Draw the mouse pointer.

**With your own music**

> Add music/theme.mp3 to v01 (title "Theme", by Jane Doe, CC BY 4.0). Start it where a strong beat falls on the second
> cut, lower it under the end title, and put the credit in the video and the description.

**Repair**

> In v02 the zoom at 0:14 trembles and the caption covers the number it talks about. Measure the zoom, find the cause,
> film only that shot again and render.

## By hand

```bash
alias promo="python3 $PWD/skills/web-app-promo-video/scripts/promo.py"   # in a clone of this repository
promo setup
promo new ~/promo-test && cd ~/promo-test
promo still v01      # pictures of every shot, captions drawn in
promo shoot v01      # film
promo render v01     # cut, captions, sound, 4K MP4, checks
promo youtube        # thumbnail and texts
```

For your own app: `promo new my-videos --app ./dist`, or `--app http://localhost:5173`. Then edit two files:

```jsonc
// shots.json: what to film
{ "name": "panel", "seconds": 6, "crop": [720, 20, 700], "cropTo": [930, 30, 500], "setup": "app.open('mars')" }

// edl.json: the cut
{ "shot": "panel", "seconds": 5.5, "caption": "See how far its light travels", "sounds": [{ "kind": "whoosh" }] }
```

All fields: [filming](skills/web-app-promo-video/references/filming.md),
[cut, captions and sound](skills/web-app-promo-video/references/editing.md),
[YouTube](skills/web-app-promo-video/references/youtube.md).

On an Apple M5 Pro the 22-second example takes about a minute to film and another to render in 4K. `--draft` (720p, 15 fps) is
several times faster.

## Good to know

- It films web pages: not native apps, and not a site you have to log in to unless you set the login up in `storage` or `setup`.
- Code in a Web Worker, and video and audio elements, keep their own clock.
  [What the clock reaches](skills/web-app-promo-video/references/filming.md#what-the-clock-reaches) says what to do.
- The app's own sound is not recorded. Effects are made or added in `edl.json`.
- The skill runs scripts on your computer and opens the app you point it at. Read them first, as with any skill.
- Tested on macOS (4K) and, in CI, on Ubuntu (draft). Windows should work but has not been tried.

It grew out of the videos for [Bridge 3D](https://github.com/MrHakan/bridge3d), a ship's bridge simulator in the browser.

## License

[MIT](LICENSE). The bundled font, Barlow Semi Condensed, is under the
[SIL Open Font License](skills/web-app-promo-video/assets/fonts/OFL.txt). Your videos are yours.
