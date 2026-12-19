"""Blend test: 4 finishing looks on /content/raw.png, saved as a 2x2 grid to /content/blend_test.png."""
import cv2
import numpy as np

raw = cv2.imread('/content/raw.png')
h, w = raw.shape[:2]
yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
d = (np.sqrt((xx / w) ** 2 + (yy / h) ** 2) / np.float32(np.sqrt(2)))[..., None]
warm = np.array([0.92, 1.0, 1.08], np.float32)
cool = np.array([1.06, 1.0, 0.94], np.float32)
vig = 1 - 0.22 * np.clip(((xx / w - 0.5) ** 2 + (yy / h - 0.5) ** 2) / 0.5, 0, 1) ** 1.5
maps = ((warm * (1 - d) + cool * d) * vig[..., None]).astype(np.float32)
SH = np.array([0.42, 0.36, 0.22], np.float32)
HL = np.array([0.82, 0.95, 1.0], np.float32)


def look(img, glow=0.35, mix=0.4, sigma=1.2):
    im = img.astype(np.float32) / 255.0
    hi = np.clip((im - 0.6) / 0.4, 0, 1)
    im = 1 - (1 - im) * (1 - glow * cv2.GaussianBlur(hi, (0, 0), 14))
    im = np.clip(im * maps, 0, 1)
    lum = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)[..., None]
    im = im + (SH - im) * 0.14 * (1 - lum) ** 2
    im = np.clip(im + (HL - im) * 0.14 * lum ** 2, 0, 1)
    im = cv2.addWeighted(im, 1 - mix, cv2.GaussianBlur(im, (0, 0), sigma), mix, 0)
    return (np.clip(im, 0, 1) * 255).astype(np.uint8)


def oil(im, s):
    return cv2.xphoto.oilPainting(im, s, 1)


def bleed(im):
    return cv2.edgePreservingFilter(im, flags=1, sigma_s=30, sigma_r=0.25)


variants = [("M now", look(oil(raw, 4))),
            ("N softer", look(oil(raw, 5), mix=0.5, sigma=1.6)),
            ("O colour bleed", look(bleed(oil(raw, 4)))),
            ("P bleed + softer + glow", look(bleed(oil(raw, 5)), glow=0.45, mix=0.5, sigma=1.6))]
tiles = []
for name, v in variants:
    cv2.imwrite('/content/blend_%s.png' % name[0], v)
    t = v.copy()
    cv2.putText(t, name, (16, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (255, 255, 255), 3, cv2.LINE_AA)
    tiles.append(t)
cv2.imwrite('/content/blend_test.png', np.vstack([np.hstack(tiles[:2]), np.hstack(tiles[2:])]))
print("BLEND TEST DONE")