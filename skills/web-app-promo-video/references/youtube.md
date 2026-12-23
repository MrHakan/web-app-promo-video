# YouTube folder

`promo.py youtube` writes `youtube/<slug>/` for each video in `youtube.json`: the MP4, `thumbnail.jpg` (1280x720) and
`youtube.md` with the title, description and tags to paste. The user uploads.

```json
{
  "about": "What the app is, in two lines. The same under every video.",
  "links": "Try it: https://example.com",
  "tags": "tags, for, every, video",
  "videos": {
    "v01": {
      "slug": "01-first-look",
      "title": "App name: what this video shows",
      "text": "What you see in this one.",
      "chapters": [[0, "Open a file"], [14, "Edit"], [31, "Share"]],
      "hashtags": "#one #two",
      "tags": "tags, for, this, one",
      "thumbnail": { "at": 6.5, "box": [8, 0, 80], "head": "Two\nwords", "pill": "a detail", "side": "left", "size": 150 }
    }
  }
}
```

It checks YouTube's limits: title 100 characters, description 5000 without `<` and `>`, tags 500, and chapters that
start at 0, three or more, 10 s or longer each. Scenes are often shorter than 10 s: let neighbours share a chapter.

## Thumbnail

| Field | Meaning |
|---|---|
| `at` | second of the finished video; the frame is taken without captions |
| `box` | `[x, y, width]` in percent of the frame: zoom in on the subject |
| `head`, `pill` | the headline, `\n` for a new line; a small label under it |
| `side`, `size` | `left` or `right`, away from the subject; headline size in px |
| `filter` | CSS filter for a dull frame: `"brightness(1.2) contrast(1.1)"` |

- The headline names the thing ("Radar"), in two to four words. It is read at the size of a stamp.
- One subject, large. No headline over it, and none over a label of the app.
- Pick a frame that still means something without the headline.
