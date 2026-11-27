#!/usr/bin/env python3
"""
shajan-heartbreak-shorts - automatic sad TikTok videos (vertical, typewriter text).

Picks a sad-relationship topic, takes two original lines from the built-in
bank (Arabic or English), finds a matching free CC-licensed photo through the
keyless Openverse API, and renders a 1080x1920 MP4 where the lines appear
word by word. Ready to upload to TikTok.

Two TikTok rules are built in:
  * the first frame is never black - the photo is already at full brightness
    and the first word is already on screen when the video starts, because
    TikTok shows that frame as the cover in the feed;
  * every word stays inside the "For You" safe area, clear of the right-hand
    button rail and the bottom caption bar, so the text is readable in-feed.

Everything used is free. No API keys anywhere.
Built by Khaled Dawod.
"""

import argparse
import json
import os
import random
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

W, H = 1080, 1920
FPS = 24
WORD_SECONDS = 0.45      # each word stays this long before the next appears
INTRO_SECONDS = 0.0      # no black intro: word 1 is on screen at frame 0
BETWEEN_LINES = 0.8      # extra hold after line 1 completes
OUTRO_SECONDS = 3.2      # hold on the full couplet at the end

# TikTok "For You" safe area on a 1080x1920 frame. The right-hand button
# rail (like / comment / share) and the bottom caption + search bar sit on
# top of the video, so the words must never go there.
SAFE_LEFT = 70
SAFE_RIGHT = 940         # 140 px kept free on the right for the icon rail
SAFE_TOP = 230           # below the For You / Following tabs
SAFE_BOTTOM = 1240       # above the caption, username and search bar
TEXT_CENTER_Y = 0.42     # where the couplet sits vertically

USER_AGENT = "shajan-heartbreak-shorts/1.1 (+https://github.com/KhaledDawod88/shajan-heartbreak-shorts)"
OPENVERSE = "https://api.openverse.org/v1/images/"
FONT_URL = ("https://raw.githubusercontent.com/google/fonts/main/"
            "ofl/amiri/Amiri-Regular.ttf")
HERE = os.path.dirname(os.path.abspath(__file__))
FONT_PATH = os.path.join(HERE, "assets", "fonts", "Amiri-Regular.ttf")


# ---------------------------------------------------------------- helpers

def fetch(url, binary=False):
    """GET a URL, print its HTTP status (nothing is fetched silently)."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as r:
        print("  [HTTP {}] {}".format(r.status, url[:110]))
        return r.read() if binary else json.loads(r.read().decode("utf-8"))


def ensure_font():
    if os.path.exists(FONT_PATH):
        return
    os.makedirs(os.path.dirname(FONT_PATH), exist_ok=True)
    print("Downloading the free Amiri font (SIL OFL):")
    data = fetch(FONT_URL, binary=True)
    with open(FONT_PATH, "wb") as f:
        f.write(data)


from PIL import features as _pil_features
_RAQM = _pil_features.check("raqm")


def ar_shape(text):
    """Shape Arabic for Pillow. Builds with libraqm shape and reorder on
    their own (pass logical text); older builds need reshaper + bidi."""
    if _RAQM:
        return text
    import arabic_reshaper
    from bidi.algorithm import get_display
    return get_display(arabic_reshaper.reshape(text))


def wrap_words(words, font, max_width, is_ar):
    """Split a word list into visual lines that fit max_width."""
    lines, cur = [], []
    for w in words:
        trial = " ".join(cur + [w])
        probe = ar_shape(trial) if is_ar else trial
        if font.getlength(probe) <= max_width or not cur:
            cur.append(w)
        else:
            lines.append(cur)
            cur = [w]
    if cur:
        lines.append(cur)
    return lines


def load_topics():
    with open(os.path.join(HERE, "content", "topics.json"), encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------- images

def search_photo(query):
    """One keyless Openverse search. Returns CC image candidates."""
    params = urllib.parse.urlencode({
        "q": query, "page_size": 20,
        # only licenses that allow commercial use and changes: CC0, public
        # domain mark, CC BY and CC BY-SA. NC / ND photos are skipped because
        # a TikTok upload with text over the photo is a commercial derivative.
        "license": "cc0,pdm,by,by-sa",
        "filter_dead": "false",
    })
    data = fetch(OPENVERSE + "?" + params)
    good = []
    for r in data.get("results", []):
        if (r.get("width") or 0) >= 700 and r.get("url"):
            good.append(r)
    return good


def download_photo(candidates, dest):
    """Try candidates in random order until one downloads."""
    random.shuffle(candidates)
    for c in candidates[:8]:
        try:
            data = fetch(c["url"], binary=True)
            with open(dest, "wb") as f:
                f.write(data)
            Image.open(dest).verify()
            return c
        except Exception as e:
            print("  (skipped a photo: {})".format(type(e).__name__))
    return None


def make_background(photo_path):
    """Crop-to-fill 1080x1920, darken, add a soft vignette."""
    im = Image.open(photo_path).convert("RGB")
    scale = max(W / im.width, H / im.height)
    im = im.resize((int(im.width * scale) + 1, int(im.height * scale) + 1),
                   Image.LANCZOS)
    x, y = (im.width - W) // 2, (im.height - H) // 2
    im = im.crop((x, y, x + W, y + H))
    im = ImageEnhance.Brightness(im).enhance(0.62)
    im = ImageEnhance.Color(im).enhance(0.85)
    # vignette: darker edges
    mask = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mask)
    d.ellipse((-W * 0.35, -H * 0.25, W * 1.35, H * 1.25), fill=110)
    mask = mask.filter(ImageFilter.GaussianBlur(300))
    black = Image.new("RGB", (W, H), (0, 0, 0))
    return Image.composite(im, black, mask.point(lambda p: 110 + p))


# ---------------------------------------------------------------- text

def text_layer(line1_words, line2_words, lang, font_size):
    """Transparent 1080x1920 PNG with the current visible words drawn,
    kept inside the TikTok For You safe area."""
    is_ar = lang == "ar"
    font = ImageFont.truetype(FONT_PATH, font_size)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    max_w = SAFE_RIGHT - SAFE_LEFT
    wrapped1 = wrap_words(line1_words, font, max_w, is_ar) if line1_words else []
    wrapped2 = wrap_words(line2_words, font, max_w, is_ar) if line2_words else []
    visual = wrapped1 + wrapped2
    if not visual:
        return img

    line_h = int(font_size * 1.5)
    gap = int(font_size * 0.9) if (wrapped1 and wrapped2) else 0
    block_h = line_h * len(visual) + gap
    # centred on TEXT_CENTER_Y, then clamped so the block never leaves the
    # safe band (long couplets sit a little higher instead of running under
    # the caption bar)
    y = int(H * TEXT_CENTER_Y) - block_h // 2
    y = max(SAFE_TOP, min(y, SAFE_BOTTOM - block_h))

    for i, words in enumerate(visual):
        text = " ".join(words)
        if is_ar:
            text = ar_shape(text)
        wpx = font.getlength(text)
        x = SAFE_LEFT + (max_w - wpx) / 2   # centred inside the safe band
        if i == len(wrapped1) and wrapped1 and wrapped2:
            y += gap  # extra gap before line 2's first visual line
        # a soft shadow plus a thin dark outline, so the words stay readable
        # over a bright photo while the video plays in the feed
        draw.text((x, y + 5), text, font=font, fill=(0, 0, 0, 190),
                  stroke_width=4, stroke_fill=(0, 0, 0, 190))
        draw.text((x, y), text, font=font, fill=(255, 255, 255, 255),
                  stroke_width=2, stroke_fill=(0, 0, 0, 150))
        y += line_h
    return img


# ---------------------------------------------------------------- video

def build_video(bg_path, states, dur, out_mp4, audio=None):
    """states: list of (png_path, start_s, end_s). Ken Burns bg + overlays.

    No fade-in: frame 0 is the photo at full brightness with the first word
    already visible, because TikTok uses that frame as the cover."""
    inputs = ["-loop", "1", "-framerate", str(FPS), "-i", bg_path]
    for png, _, _ in states:
        inputs += ["-loop", "1", "-framerate", str(FPS), "-i", png]
    fc = ["[0:v]zoompan=z='min(zoom+0.0006,1.13)':d=1:"
          "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={}x{}:fps={}[bg]".format(W, H, FPS)]
    cur = "bg"
    for i, (_, start, end) in enumerate(states):
        nxt = "v{}".format(i)
        fc.append("[{c}][{n}:v]overlay=0:0:enable='between(t,{s:.3f},{e:.3f})'[{x}]"
                  .format(c=cur, n=i + 1, s=start, e=end, x=nxt))
        cur = nxt
    fade_out_start = max(0.0, dur - 1.2)
    fc.append("[{c}]fade=t=out:st={:.3f}:d=1.2,"
              "format=yuv420p[out]".format(fade_out_start, c=cur))

    cmd = ["ffmpeg", "-y"] + inputs
    if audio:
        cmd += ["-i", audio]
    cmd += ["-filter_complex", ";".join(fc), "-map", "[out]"]
    if audio:
        cmd += ["-map", "{}:a".format(len(states) + 1),
                "-c:a", "aac", "-shortest"]
    cmd += ["-t", "{:.3f}".format(dur), "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            "-r", str(FPS), out_mp4]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.stderr.write(r.stderr[-2500:])
        raise SystemExit("ffmpeg failed")
    return out_mp4


# ---------------------------------------------------------------- main

def main():
    p = argparse.ArgumentParser(description="Sad TikTok video generator (free, no keys)")
    p.add_argument("--lang", choices=["ar", "en"], default="ar")
    p.add_argument("--topic", help="topic id from content/topics.json")
    p.add_argument("--lines", help='custom lines: "first line|second line"')
    p.add_argument("--image", help="use a local image instead of downloading")
    p.add_argument("--query", help="override the photo search query")
    p.add_argument("--audio", help="optional local audio file (mp3/wav)")
    p.add_argument("--seed", type=int, help="reproducible pick")
    p.add_argument("--out", default=os.path.join(HERE, "out"))
    args = p.parse_args()

    if args.seed is not None:
        random.seed(args.seed)
    ensure_font()
    os.makedirs(args.out, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="shajan_")

    # 1. topic + lines
    topics = load_topics()[args.lang]
    topic = (next((t for t in topics if t["id"] == args.topic), None)
             if args.topic else random.choice(topics))
    if topic is None:
        raise SystemExit("unknown topic id: " + args.topic)
    if args.lines:
        line1, line2 = [s.strip() for s in args.lines.split("|")]
    else:
        line1, line2 = random.choice(topic["pairs"])
    print("Topic: {}".format(topic["title"]))
    print("Line 1: {}".format(line1))
    print("Line 2: {}".format(line2))

    # 2. photo
    credit = None
    if args.image:
        photo_path = args.image
        print("Using local image: {}".format(photo_path))
    else:
        queries = [args.query] if args.query else topic["queries"]
        photo_path = os.path.join(tmp, "photo.jpg")
        for q in queries:
            print('Searching Openverse (CC images, no key): "{}"'.format(q))
            cands = search_photo(q)
            credit = download_photo(cands, photo_path)
            if credit:
                break
        if not credit:
            raise SystemExit("No photo downloaded. Re-run or pass --image local.jpg")
        print("Photo: \"{}\" by {} | license {} {}".format(
            credit.get("title"), credit.get("creator"),
            credit.get("license"), credit.get("license_version")))

    # 3. background
    bg = make_background(photo_path)
    bg_path = os.path.join(tmp, "bg.png")
    # 1.5x source so the Ken Burns zoom stays sharp
    bg.resize((W * 3 // 2, H * 3 // 2), Image.LANCZOS).save(bg_path)

    # 4. word-by-word states (the first one starts at t=0, so frame 0 is the
    #    photo with the first word already on it - never a black screen)
    w1, w2 = line1.split(), line2.split()
    font_size = 78 if args.lang == "ar" else 64
    states, t = [], INTRO_SECONDS
    seen1 = []
    for w in w1:
        seen1.append(w)
        png = os.path.join(tmp, "t{:02d}.png".format(len(states)))
        text_layer(seen1, [], args.lang, font_size).save(png)
        states.append((png, t, t + WORD_SECONDS))
        t += WORD_SECONDS
    states[-1] = (states[-1][0], states[-1][1], t + BETWEEN_LINES)
    t += BETWEEN_LINES
    seen2 = []
    for w in w2:
        seen2.append(w)
        png = os.path.join(tmp, "t{:02d}.png".format(len(states)))
        text_layer(w1, seen2, args.lang, font_size).save(png)
        states.append((png, t, t + WORD_SECONDS))
        t += WORD_SECONDS
    states[-1] = (states[-1][0], states[-1][1], t + OUTRO_SECONDS)
    dur = t + OUTRO_SECONDS

    # covers: first frame (what TikTok shows in the feed) and final frame
    first = bg.copy().convert("RGBA")
    first.alpha_composite(Image.open(states[0][0]))
    first.convert("RGB").save(os.path.join(args.out, "first_frame.jpg"), quality=92)
    poster = bg.copy().convert("RGBA")
    poster.alpha_composite(Image.open(states[-1][0]))
    poster.convert("RGB").save(os.path.join(args.out, "poster.jpg"), quality=92)

    # 5. render
    mp4 = os.path.join(args.out, "video.mp4")
    print("Rendering video ({:.1f}s, {} text states)...".format(dur, len(states)))
    build_video(bg_path, states, dur, mp4, args.audio)
    size_mb = os.path.getsize(mp4) / 1e6
    print("Video: {} ({:.1f} MB)".format(mp4, size_mb))
    print("First frame: {}/first_frame.jpg (photo + first word, never black)".format(args.out))

    # 6. caption + credits
    tags = " ".join(topic["hashtags"])
    attribution = ""
    if credit:
        attribution = ('\n\nPhoto: "{}" by {} - {} {}\n{}\nFound via Openverse'
                       .format(credit.get("title"), credit.get("creator"),
                               (credit.get("license") or "").upper(),
                               credit.get("license_version") or "",
                               credit.get("foreign_landing_url") or credit.get("url")))
    with open(os.path.join(args.out, "caption.txt"), "w", encoding="utf-8") as f:
        f.write("{}\n{}\n\n{}{}".format(line1, line2, tags, attribution))
    with open(os.path.join(args.out, "credits.txt"), "w", encoding="utf-8") as f:
        f.write("Topic: {}\nLines: original, written for this project (MIT)\n"
                "Font: Amiri (SIL OFL)\n{}".format(
                    topic["title"], (attribution.strip() or "Local image: no online credit")))
    print("Caption + credits written to {}/caption.txt and credits.txt".format(args.out))


if __name__ == "__main__":
    main()
