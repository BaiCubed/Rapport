"""Draw the pictures of the README from the code and the records of this repository.

    pip install -e '.[figures]' && python assets/src/draw.py [names]

Each picture comes in three files: light, dark, and narrow (for phones; it follows the colour scheme by itself).
The banner is not drawn here: its background is a frame of our film.
"""

import sys

import charts
import loop
import story

PICTURES = {
    "week": story.draw,
    "loop": loop.draw,
    "start": charts.start,
    "keep": charts.keep,
    "ask": charts.ask,
    "istas": charts.istas,
}

if __name__ == "__main__":
    for name in sys.argv[1:] or PICTURES:
        for theme in ("light", "dark", "auto"):
            PICTURES[name](theme)
        print(name)
