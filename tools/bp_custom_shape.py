"""Build a BurgerPrints "Acrylic Ornament - Custom Shape (EU)" print file from a Teeinblue design.

Output: one transparent PNG, 1800 x 3600 px @300 DPI
  top half    = Shape: solid black silhouette of the design, with the hanging hole kept open
                (if the design has no drawn ring, a round tab with a hole is added at its highest point)
  bottom half = Front: the design itself, with the drawn hanging ring removed
Both halves use the same scale and position, centred with a 60 px margin.

Usage: python3 -I tools/bp_custom_shape.py design.png out.png [preview.jpg]
"""
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

W = 1800
MARGIN = 60
TAB_R = 60   # hanging tab radius (px) added when the design has no ring
HOLE_R = 26  # hole radius (px), ~4.4 mm wide on a 6x6


def find_ring(alpha_mask, holes, h):
    """Return (inner_hole_mask, cx, cy, outer_radius) for the hanging ring near the top, or None."""
    lab, _ = ndimage.label(holes)
    comps = []
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        y0, y1 = sl[0].start, sl[0].stop
        x0, x1 = sl[1].start, sl[1].stop
        bw, bh = x1 - x0, y1 - y0
        size = int((lab[sl] == i).sum())
        if size < 200 or y0 > 0.25 * h:
            continue
        if 0.6 < bw / max(bh, 1) < 1.6:
            comps.append((size, i, x0, y0, bw, bh, size > 0.45 * bw * bh))
    if not comps:
        return None
    # innermost = smallest round hole in the top area; outer ring = largest round hole whose box contains it
    round_holes = sorted(c for c in comps if c[6])
    if not round_holes:
        return None
    size, i, x0, y0, bw, bh, _ = round_holes[0]
    cx, cy = x0 + bw / 2, y0 + bh / 2
    outer_r = max(bw, bh) / 2
    for s2, j, a0, b0, aw, ah, _ in comps:
        if j != i and a0 <= cx <= a0 + aw and b0 <= cy <= b0 + ah and max(aw, ah) < 0.3 * h:
            outer_r = max(outer_r, max(aw, ah) / 2)
    # the drawn ring's rim sits just outside the clear area it encloses
    return lab == i, cx, cy, outer_r + 25


def build(design_path, out_path, preview_path=None):
    im = Image.open(design_path).convert('RGBA')
    # drop stray specks (tiny blobs detached from the artwork), then crop to the visible artwork
    A = np.array(im).astype(int)
    vis = A[..., 3] > 20
    lab, n = ndimage.label(ndimage.binary_dilation(vis, iterations=3))
    if n > 1:
        sizes = ndimage.sum(vis, lab, range(1, n + 1))
        keep_ids = [i + 1 for i, sz in enumerate(sizes) if sz >= max(2000, 0.002 * sizes.max())]
        stray = ~np.isin(lab, keep_ids)
        if (stray & vis).any():
            print('removed %d stray px' % int((stray & vis).sum()))
        A[stray, 3] = 0
    im = Image.fromarray(A.astype('uint8'), 'RGBA')
    im = im.crop(im.getchannel('A').point(lambda v: 255 if v > 20 else 0).getbbox())
    A = np.array(im).astype(int)
    a = A[..., 3] > 20
    h, w = a.shape
    outside = ndimage.binary_fill_holes(a) == 0  # transparent region connected to the border
    holes = ~a & ~outside
    solid = ~outside

    ring = find_ring(a, holes, h)
    front = A.copy()
    if ring:
        inner, cx, cy, r_out = ring
        yy, xx = np.mgrid[0:h, 0:w]
        # cut a clean round hole (same area as the drawn one, centred on it) so the drill/cut line is regular
        hy, hx = np.nonzero(inner)
        hcx, hcy = hx.mean(), hy.mean()
        hr = max(np.sqrt(inner.sum() / np.pi), 20)
        hole = (xx - hcx) ** 2 + (yy - hcy) ** 2 <= hr ** 2
        shape = ndimage.binary_dilation(solid, iterations=4) & ~hole
        # remove the drawn ring (whitish / semi-transparent pixels) from the front, keep coloured artwork
        disk = (xx - cx) ** 2 + (yy - cy) ** 2 <= (r_out + 30) ** 2
        mx = A[..., :3].max(2)
        sat = mx - A[..., :3].min(2)
        ringlike = (A[..., 3] <= 200) | ((sat <= 45) & (mx > 140))
        front[disk & ringlike, 3] = 0
        print('ring at (%d,%d) r=%d' % (cx, cy, r_out))
    else:
        shape = ndimage.binary_dilation(solid, iterations=4)
        print('no hanging ring in the design: adding a hanging tab with a hole at the top')

    # layout; when we add a tab we keep room for it above the artwork
    tab = None if ring else (TAB_R, HOLE_R)
    room = TAB_R + HOLE_R + 8 if tab else 0
    s = min((W - 2 * MARGIN - room) / h, (W - 2 * MARGIN) / w)
    nw, nh = round(w * s), round(h * s)
    left = (W - nw) // 2
    top = (W - nh + round(room)) // 2
    canvas = Image.new('RGBA', (W, 2 * W), (0, 0, 0, 0))
    sh = Image.fromarray((shape * 255).astype('uint8')).resize((nw, nh), Image.LANCZOS).point(lambda v: 255 if v >= 128 else 0)
    if tab:
        # tab centred over the highest point of the silhouette, overlapping it so it is cut as one piece
        full = Image.new('L', (W, W), 0)
        full.paste(sh, (left, top))
        arr = np.array(full) > 0
        ys, xs = np.nonzero(arr)
        y_top = ys.min()
        x_top = int(np.median(xs[ys <= y_top + 6]))
        cy = y_top - HOLE_R - 8  # hole sits just above the artwork, the tab overlaps the silhouette
        d = ImageDraw.Draw(full)
        d.ellipse((x_top - TAB_R, cy - TAB_R, x_top + TAB_R, cy + TAB_R), fill=255)
        d.ellipse((x_top - HOLE_R, cy - HOLE_R, x_top + HOLE_R, cy + HOLE_R), fill=0)
        shape_img = Image.new('RGBA', (W, W), (0, 0, 0, 255))
        shape_img.putalpha(full)
        canvas.alpha_composite(shape_img, (0, 0))
        print('tab at (%d,%d) r=%d hole r=%d' % (x_top, cy, TAB_R, HOLE_R))
        sh = None
    if sh is not None:
        shape_img = Image.new('RGBA', (nw, nh), (0, 0, 0, 255))
        shape_img.putalpha(sh)
        canvas.alpha_composite(shape_img, (left, top))
    canvas.alpha_composite(Image.fromarray(front.astype('uint8'), 'RGBA').resize((nw, nh), Image.LANCZOS), (left, top + W))
    canvas.save(out_path, dpi=(300, 300))
    print('scale %.3f size %dx%d px (%.2f x %.2f in at 6x6)' % (s, nw, nh, nw / 300, nh / 300))

    if preview_path:
        bg = Image.new('RGBA', canvas.size, (66, 99, 140, 255))
        bg.alpha_composite(canvas)
        d = ImageDraw.Draw(bg)
        for y0 in (0, W):
            d.rectangle((0, y0, W - 1, y0 + W - 1), outline=(255, 255, 255, 255), width=6)
        bg.convert('RGB').resize((450, 900)).save(preview_path)


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
