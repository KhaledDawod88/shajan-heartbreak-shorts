# shajan-heartbreak-shorts

Automatic sad TikTok videos about relationships, in Arabic (or English).

You run one command. The tool picks a topic on its own (a couple parting, a
train and travel, waiting, one-sided love...), takes two short original lines
full of sorrow, longing and parting from its built-in bank, finds a matching
free sad photo with a checked Creative Commons license, and renders a vertical
1080x1920 MP4 where the lines appear **word by word** over the photo. The
output is ready to upload to TikTok.

Two TikTok rules are built in: the **first frame is never black** (the photo is
at full brightness and the first word is already on screen at 0:00, because
TikTok uses that frame as the cover in the feed), and **every word stays inside
the For You safe area** - clear of the right-hand like/comment/share buttons and
of the bottom caption and search bar - so the text is readable while it plays
in the feed.

Everything is free. No API keys, no accounts, no paid services.

## Install

```bash
pip install -r requirements.txt
# plus ffmpeg:  sudo apt install ffmpeg   (or brew install ffmpeg)
```

## Usage

```bash
python3 shajan.py                      # random Arabic topic, random couplet
python3 shajan.py --topic train        # pick the topic (train, farewell, waiting,
                                       #   last-goodbye, memories, absence,
                                       #   one-sided, sea)
python3 shajan.py --lang en            # English lines instead
python3 shajan.py --lines "سطر أول|سطر تاني"        # your own two lines
python3 shajan.py --image my.jpg       # your own photo instead of downloading
python3 shajan.py --audio sad.mp3      # add a music track you have the rights to
python3 shajan.py --seed 7             # reproducible pick
```

Outputs land in `out/`:

- `video.mp4` - the video, ready for TikTok (1080x1920, H.264, faststart)
- `first_frame.jpg` - frame 0 exactly as it plays: the photo with the first
  word, never a black screen (this is the frame TikTok shows as the cover)
- `poster.jpg` - the final frame with both lines, if you prefer it as the cover
- `caption.txt` - the two lines + hashtags + photo attribution, ready to paste
- `credits.txt` - where the photo, lines and font came from

## How it works

1. **Topic and lines.** `content/topics.json` holds the topics, and each topic
   holds several two-line couplets. **All lines are original, written for this
   project** and released under the MIT license, so you can use them freely.
   Nothing is scraped from poets or song lyrics, so there is no copyright risk
   in the text.
2. **Photo.** A keyless search on the [Openverse](https://openverse.org) API
   finds Creative Commons photos matching the topic (a train station goodbye,
   a lonely window in the rain, a silhouette by the sea). The search only
   accepts licenses that allow commercial use and changes - **CC0, Public
   Domain Mark, CC BY, CC BY-SA** - because a TikTok upload with text over the
   photo is a commercial derivative; NC and ND photos are skipped. Every URL is
   printed with its HTTP status while it runs, and the photographer, license
   and source page are saved into `credits.txt` and `caption.txt` so the credit
   is never lost.
3. **Video.** Pillow darkens the photo and adds a vignette, ffmpeg gives it a
   slow zoom (Ken Burns), and the two lines type in **one word at a time** in
   the free Amiri font (auto-downloaded on first run). The typing starts at
   0:00 with no fade from black, the words sit in the TikTok safe area with a
   shadow and a thin dark outline so they read over any photo, and the video
   fades out only at the end.

## Honest limitations

- The lines come from a built-in original bank plus your `--lines`, not from a
  live AI model (that would need a paid key, and this repo is free-only). You
  can add your own couplets to `content/topics.json` in a minute.
- The photo search depends on what Openverse indexes. Most runs find a good
  match; if the photo is not sad enough, pass `--image` or `--query`.
- Anonymous Openverse use is rate-limited, so generating dozens of videos back
  to back may need short pauses.
- No music is bundled (music licensing is a minefield). Add your own licensed
  track with `--audio`.
- The build was smoke-tested on Linux. Windows needs ffmpeg on PATH; the rest
  is pure Python.

## License

MIT (code + original lines). Photos keep their own CC licenses, attributed in
every output. The Amiri font is SIL OFL.

Built by **Khaled Dawod**.
