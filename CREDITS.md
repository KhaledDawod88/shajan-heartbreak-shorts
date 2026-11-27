# Credits and sources

Everything this project uses is free. This file records where each part comes
from. Every video you generate also writes its own `credits.txt` and adds the
photo attribution to `caption.txt`, so the credit travels with the upload.

## Lines (the couplets)

All sad lines in `content/topics.json` are original, written for this project
and released under the MIT license. Nothing is copied from poets, songs or
other websites, so the text carries no third-party copyright risk.

## Photos

Photos are found at runtime through the Openverse API
(https://api.openverse.org), a free, keyless search over openly licensed and
public-domain images. Each photo keeps the license its creator chose
(CC0, CC BY, CC BY-SA, ...). The generator prints the license while it runs
and saves the photographer name, license and source page into your output
folder.

The search is limited to licenses that allow commercial use and changes
(CC0, Public Domain Mark, CC BY, CC BY-SA). NC and ND photos are never used,
because uploading the video with text over the photo is a commercial
derivative.

Photos used in the sample videos built on 2026-11-27:

1. "Say hello, wave goodbye" by sjpowermac - CC0 1.0
   https://www.flickr.com/photos/41890311@N06/26148892505
2. "Oh Tomorrow I'm Alone ..." by Hamed Saber - CC BY 2.0
   https://www.flickr.com/photos/44124425616@N01/524551091

Photo used in the sample video built on 2026-11-28 (the first-frame and
safe-area version):

3. "15 - Goodbye in the snow" by TijsB - CC BY-SA 2.0
   https://www.flickr.com/photos/17997014@N00/4342045748

## Font

Amiri Regular (https://github.com/aliftype/amiri), licensed under the SIL Open
Font License 1.1. The script downloads it once on first run from the
google/fonts mirror and stores it in `assets/fonts/`.

## Software

- Python + Pillow, arabic-reshaper, python-bidi (free, pip)
- ffmpeg (free, https://ffmpeg.org) - system install
