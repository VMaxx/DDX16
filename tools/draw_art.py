"""Draws the pictures of the monsters and items (figures.py) as PNG files.

  draw_art.py                 draws those that are missing
  draw_art.py RAT SWORD ...   draws these again, over what is there
  draw_art.py --all           draws everything again

art\\monsters\\NN_name.png   192x64: close-up, attacking, 2 squares away, 3 away
art\\items\\NN_name.png      128x32: on your own square, 1 away, 2 away, 3 away
Every picture stands on the last line, in the middle of its box (the boxes are
64, 64, 32, 32 and 64, 32, 16, 16 wide). The build takes these files as they
are, so they can be painted over in any program: RGB with a transparent
background. The build picks the colours (build_art.py).
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from artfile import ART, MON_BOX, ITEM_BOX, item_files, monster_files, write_png   # noqa: E402
import figures                                                                     # noqa: E402

MON = [(64, 64, 1, .42, .5), (64, 64, 1, .42, .5), (32, 32, 1 / 2, .55, .45), (24, 24, 1 / 3, .70, .42)]
ITEM = [(48, 32, 1, .42, .5), (24, 16, 1 / 2, .55, .45), (12, 8, 1 / 4, .75, .4), (8, 6, 1 / 6, .85, .35)]


def strip(figs, views, boxes, height):
    im, x = np.zeros((height, sum(boxes), 4), np.uint8), 0
    for f, (w, h, scale, edge, thin), b in zip(figs, views, boxes):
        p = f.render(w, h, scale, edge=edge, thin=thin)
        p[..., 3] *= 255
        x0 = x + (b - w) // 2
        im[height - h:, x0:x0 + w] = np.round(p)
        x += b
    return im


def main():
    again = [a.upper() for a in sys.argv[1:]]
    n = 0
    for files, art, views, boxes, height in ((monster_files(), figures.MONSTERS, MON, MON_BOX, 64),
                                             (item_files(), figures.ITEMS, ITEM, ITEM_BOX, 32)):
        for name, path in files:
            if name not in art or (os.path.exists(path) and name not in again and '--ALL' not in again):
                continue
            if height == 64:
                idle = art[name](False)
                figs = [idle, art[name](True), idle, idle]
            else:
                figs = [art[name]()] * 4
            os.makedirs(os.path.dirname(path), exist_ok=True)
            write_png(path, strip(figs, views, boxes, height))
            n += 1
    print('%d pictures drawn in %s' % (n, os.path.normpath(ART)))


if __name__ == '__main__':
    main()
