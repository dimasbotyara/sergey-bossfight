# -*- coding: utf-8 -*-
"""Офлайн-генератор спрайтов в assets/processed/ (быстрая сборка, ~15 секунд).

Использует PIL, OpenCV, numpy и scipy ТОЛЬКО на этапе подготовки ассетов.
Сама игра загружает готовые PNG через pygame.image.load без этих библиотек.
"""
from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "processed"
OUT_SERGEY = OUT / "sergey"
OUT_FEM = OUT / "famsul"
OUT_ANYA = OUT / "anya"

# Источники Фам Суль (анимированные карточки/idle/голова в assets/drunk-woman/).
FEM_DIR = ROOT / "assets" / "drunk-woman"


def load_rgb(path: Path) -> np.ndarray:
    return np.array(Image.open(path).convert("RGB"))


def clean_mask(mask: np.ndarray, min_area_ratio: float = 0.005, close_px: int = 5) -> np.ndarray:
    m = (mask > 0).astype(np.uint8)
    num, labels, stats, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    h, w = m.shape
    clean = np.zeros_like(m)
    min_area = max(90, h * w * min_area_ratio)
    for i in range(1, num):
        if int(stats[i, cv2.CC_STAT_AREA]) >= min_area:
            clean[labels == i] = 1
    k = np.ones((close_px, close_px), np.uint8)
    clean = cv2.morphologyEx(clean, cv2.MORPH_CLOSE, k)
    filled = ndimage.binary_fill_holes(clean > 0).astype(np.uint8)
    filled = cv2.morphologyEx(filled, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    return filled


def grab_mask(
    rgb: np.ndarray,
    rect_rel=(0.07, 0.03, 0.86, 0.94),
    init_mask_rel=None,
    iters: int = 3,
    fg_boxes_rel=None,
    definite_fg_rel=None,
) -> np.ndarray:
    """GrabCut на превью до 440px высотой с надёжной маской инициализации.

    rect_rel — (x, y, w, h) в долях: всё ВНЕ этой области — фон (GC_BGD),
    внутри неё по умолчанию GC_PR_FGD (предполагаем персонажа, включая голову!).
    fg_boxes_rel — список дополнительных вероятных FG-зон.
    definite_fg_rel — список (x,y,w,h) верных FG-ядер (лицо/торс), которые
    нельзя выкинуть (защита от того, что GrabCut принимает голову за фон!).
    """
    orig_h, orig_w = rgb.shape[:2]
    sc = min(1.0, 440.0 / max(1, orig_h))
    small = cv2.resize(rgb, (max(32, int(orig_w * sc)), max(32, int(orig_h * sc))), interpolation=cv2.INTER_AREA)
    sh, sw = small.shape[:2]
    bgr = cv2.cvtColor(small, cv2.COLOR_RGB2BGR)
    bgd = np.zeros((1, 65), np.float64)
    fgd = np.zeros((1, 65), np.float64)

    def put_box(gm, box_rel, val):
        bx, by, bw, bh = box_rel
        x0, y0 = max(0, int(sw * bx)), max(0, int(sh * by))
        x1, y1 = min(sw, int(sw * (bx + bw))), min(sh, int(sh * (by + bh)))
        if x1 > x0 and y1 > y0:
            gm[y0:y1, x0:x1] = val

    try:
        gm = np.full((sh, sw), cv2.GC_BGD, dtype=np.uint8)
        # Внутри rect_rel — вероятный передний план
        put_box(gm, rect_rel, cv2.GC_PR_FGD)
        # Узкий внутренний пояс вероятного ФОНА — только узкая кайма ROI (не у самого верха головы!)
        # Для светлых бликов внутри силуэта бурый фон не должен замыкаться.
        if fg_boxes_rel:
            for fb in fg_boxes_rel:
                # Вероятный передний план (не GC_FGD! Иначе прямоугольник оставляет квадратные куски стены по бокам головы)
                put_box(gm, fb, cv2.GC_PR_FGD)
        if definite_fg_rel:
            for db in definite_fg_rel:
                put_box(gm, db, cv2.GC_FGD)
        if init_mask_rel is not None:
            # Доп. ядро внутри (x,y,w,h) — точно передний план, чтобы сохранить тело
            put_box(gm, init_mask_rel, cv2.GC_PR_FGD)
        cv2.grabCut(bgr, gm, None, bgd, fgd, iters, cv2.GC_INIT_WITH_MASK)
        m = np.where((gm == cv2.GC_FGD) | (gm == cv2.GC_PR_FGD), 1, 0).astype(np.uint8)
        # Всё строго за пределами ROI обрезаем заново — фон не влезет сбоку!
        yy, xx = np.ogrid[:sh, :sw]
        bx, by, bw, bh = rect_rel
        in_roi = (xx >= bx * sw) & (xx <= (bx + bw) * sw) & (yy >= by * sh) & (yy <= (by + bh) * sh)
        m = np.where(in_roi, m, 0).astype(np.uint8)
        m = clean_mask(m, min_area_ratio=0.0025, close_px=5)
        # Если после чистки слишком мало пикселей — мягкий запасной вариант с rect
        if m.mean() < 0.03:
            m = np.zeros((sh, sw), dtype=np.uint8)
            x0, y0 = int(sw * bx), int(sh * by)
            cv2.grabCut(bgr, gm, (x0, y0, max(10, int(sw * bw)), max(10, int(sh * bh))), bgd, fgd, iters, cv2.GC_INIT_WITH_RECT)
            m = np.where((gm == cv2.GC_FGD) | (gm == cv2.GC_PR_FGD), 1, 0).astype(np.uint8)
            m = clean_mask(m, min_area_ratio=0.002, close_px=5)
    except Exception:
        m = np.zeros((sh, sw), dtype=np.uint8)
        yy, xx = np.ogrid[:sh, :sw]
        m[((xx - sw * 0.5) / (sw * 0.4)) ** 2 + ((yy - sh * 0.5) / (sh * 0.47)) ** 2 < 1] = 1
    return cv2.resize(m, (orig_w, orig_h), interpolation=cv2.INTER_NEAREST)


def make_sticker(
    rgb: np.ndarray,
    alpha: np.ndarray,
    outline: tuple[int, int, int] = (255, 255, 255),
    outline_px: int = 4,
    max_height: int = 280,
) -> Image.Image:
    a_pil = Image.fromarray((np.clip(alpha, 0, 1) * 255).astype(np.uint8), mode="L")
    ys, xs = np.where(np.array(a_pil) > 30)
    if len(xs) == 0:
        box = (0, 0, rgb.shape[1], rgb.shape[0])
    else:
        pad = outline_px * 4 + 12
        box = (
            max(0, int(xs.min()) - pad),
            max(0, int(ys.min()) - pad),
            min(rgb.shape[1], int(xs.max()) + pad),
            min(rgb.shape[0], int(ys.max()) + pad),
        )
    sub_rgb = Image.fromarray(rgb).crop(box)
    sub_a = a_pil.crop(box)
    # Слегка смягчаем край маски перед стикером
    sub_a = sub_a.filter(ImageFilter.GaussianBlur(radius=0.8))
    rgba = Image.merge("RGBA", (*sub_rgb.split(), sub_a))
    scale = min(1.0, max_height / max(1, rgba.height))
    nw, nh = max(8, int(rgba.width * scale)), max(8, int(rgba.height * scale))
    rgba = rgba.resize((nw, nh), Image.Resampling.LANCZOS)
    mask = rgba.getchannel("A")
    outer = mask.filter(ImageFilter.MaxFilter(max(3, (outline_px * 2 + 1) | 1)))
    out_layer = Image.new("RGBA", rgba.size, (*outline, 0))
    out_layer.putalpha(outer)

    pad = outline_px * 4 + 18
    cw, ch = rgba.width + pad * 2, rgba.height + pad * 2
    canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    # мягкая каплевидная тень под ногами
    sh = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    sh_col = Image.new("RGBA", out_layer.size, (12, 10, 24, 115))
    sh_col.putalpha(out_layer.getchannel("A").point(lambda v: int(v * 0.42)))
    sh.alpha_composite(sh_col, (pad - 2, pad + 8))
    sh = sh.filter(ImageFilter.GaussianBlur(radius=4))
    canvas.alpha_composite(sh)
    canvas.alpha_composite(out_layer, (pad, pad))
    canvas.alpha_composite(rgba, (pad, pad))
    return canvas


def make_rounded_card(pil_img: Image.Image, out_h: int = 250, border=(255, 125, 205, 255), radius: int = 26) -> Image.Image:
    im = pil_img.convert("RGBA")
    sc = out_h / im.height
    im = im.resize((max(8, int(im.width * sc)), out_h), Image.Resampling.LANCZOS)
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, im.width - 1, im.height - 1), radius=radius, fill=255)
    im.putalpha(mask)
    bw = 5
    cw, ch = im.width + bw * 2 + 12, im.height + bw * 2 + 12
    canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    cd = ImageDraw.Draw(canvas)
    cd.rounded_rectangle((7, 11, cw - 3, ch - 2), radius=radius + bw, fill=(10, 8, 18, 100))
    cd.rounded_rectangle((3, 3, cw - 8, ch - 10), radius=radius + bw, fill=border)
    canvas.alpha_composite(im, (bw + 3, bw + 3))
    return canvas


def border_flood_fast(rgb: np.ndarray, ok: np.ndarray) -> np.ndarray:
    """Маска фона, связанного с границами, по boolean маске `ok` (очень быстро)."""
    num, labels = cv2.connectedComponents(ok.astype(np.uint8), connectivity=4)
    border_labels = np.unique(np.concatenate((labels[0, :], labels[-1, :], labels[:, 0], labels[:, -1])))
    border_labels = border_labels[border_labels != 0]
    if len(border_labels) == 0:
        return np.zeros(rgb.shape[:2], dtype=bool)
    return np.isin(labels, border_labels)


def save_sheet(frames: list[Image.Image], durations: list[float], sheet_png: Path, key_offset_bottom: bool = True) -> dict:
    w = max(f.width for f in frames)
    h = max(f.height for f in frames)
    cols = min(16, len(frames))
    rows = (len(frames) + cols - 1) // cols
    sheet = Image.new("RGBA", (cols * w, rows * h), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        ox = (i % cols) * w + (w - f.width) // 2
        oy = (i // cols) * h + (h - f.height if key_offset_bottom else (h - f.height) // 2)
        sheet.alpha_composite(f, (ox, oy))
    sheet.save(sheet_png)
    return {"file": sheet_png.name, "frame_w": w, "frame_h": h, "count": len(frames), "cols": cols, "durations": durations}


# Точно сверенные по линейкам настройки для всех 17 фото Сергея:
# roi — в какой рамке искать Сергея (всё снаружи = фон);
# fg_core — области верного переднего плана (голова, лицо, торс — не потеряются!);
# pre_crop_w — для sybau физически берём только левую полосу кадра (0..0.335),
# где стоит Сергей, а огромная надпись «Sybau❤️» (начинается с x≈0.37) остаётся
# вне картинки до начала GrabCut и не попадает в стикер даже частично!
STICKER_CFG: dict[str, dict] = {
    "areyouserious": dict(roi=(0.03, 0.01, 0.94, 0.97), fg_core=[(0.35, 0.05, 0.35, 0.25), (0.30, 0.35, 0.42, 0.40)], card_crop=(0.06, 0.0, 0.94, 0.95)),
    "burgers": dict(roi=(0.22, 0.10, 0.68, 0.86), fg_core=[(0.34, 0.20, 0.18, 0.18), (0.30, 0.50, 0.44, 0.30)], card_crop=(0.18, 0.06, 0.94, 0.98)),
    "burgers2": dict(card_only=True, card_crop=(0.04, 0.12, 0.96, 0.99)),
    "chill2": dict(card_only=True, card_center=(0.46, 0.44, 0.96, 0.88)),
    "lasers": dict(roi=(0.23, 0.272, 0.54, 0.71), fg_core=[(0.38, 0.28, 0.24, 0.11), (0.35, 0.42, 0.30, 0.40)], card_crop=(0.05, 0.06, 0.95, 0.96)),
    "lasers2": dict(roi=(0.12, 0.30, 0.76, 0.68), fg_core=[(0.35, 0.31, 0.30, 0.12), (0.33, 0.45, 0.34, 0.42)], card_crop=(0.04, 0.10, 0.96, 0.98)),
    "lasers3": dict(card_only=True, card_center=(0.50, 0.40, 0.88, 0.88)),
    # nerd — никакой нижней панели сторис! Нижний предел 0.752 (панель начинается на 0.78)!
    "nerd": dict(roi=(0.205, 0.225, 0.59, 0.527), fg_core=[(0.36, 0.28, 0.28, 0.16), (0.32, 0.46, 0.36, 0.22)], card_crop=(0.15, 0.21, 0.85, 0.752)),
    "ohhiunderstanditnow": dict(roi=(0.04, 0.215, 0.57, 0.78), fg_core=[(0.09, 0.24, 0.22, 0.16), (0.10, 0.45, 0.42, 0.45)], card_crop=(0.02, 0.19, 0.64, 0.98)),
    "scaryface": dict(roi=(0.16, 0.06, 0.68, 0.93), fg_core=[(0.34, 0.10, 0.28, 0.20), (0.33, 0.32, 0.32, 0.50)], card_crop=(0.20, 0.04, 0.78, 0.85)),
    "selfie": dict(card_only=True, card_crop=(0.24, 0.33, 0.90, 0.96)),
    "shocked": dict(roi=(0.08, 0.01, 0.84, 0.98), fg_core=[(0.30, 0.08, 0.40, 0.40), (0.25, 0.55, 0.50, 0.32)], card_crop=(0.12, 0.02, 0.88, 0.85)),
    # sybau — ТОЛЬКО Сергей слева (его голова в исходнике x=0.135..0.235!), без надписи Sybau (x>0.38)!
    "sybau-shutyourbitchassup": dict(manual_poly="sybau", card_center=(0.31, 0.42, 0.50, 0.72)),
    "tryingnottolaugh": dict(roi=(0.08, 0.02, 0.84, 0.97), fg_core=[(0.32, 0.08, 0.36, 0.32), (0.28, 0.45, 0.44, 0.40)], card_crop=(0.12, 0.04, 0.88, 0.88)),
    "turn-right": dict(card_only=True, card_center=(0.24, 0.22, 1.0, 1.0)),
    "withisraelflagsonbg": dict(roi=(0.20, 0.26, 0.60, 0.72), fg_core=[(0.36, 0.31, 0.28, 0.15), (0.28, 0.50, 0.44, 0.34)], card_crop=(0.04, 0.14, 0.96, 0.95)),
    "withlemon": dict(card_only=True, card_crop=(0.0, 0.49, 0.82, 1.0)),
}


def centered_crop(im: Image.Image, cx: float, cy: float, w_rel: float, aspect_w_h: float = 0.9) -> Image.Image:
    """Кроп прямоугольника с правильными пропорциями (без вытягивания в узкую полоску!)."""
    W, H = im.size
    cw = max(20.0, W * w_rel)
    ch = cw / max(0.1, aspect_w_h)
    # Если ch не влезает в высоту H — уменьшаем обе стороны пропорционально
    if ch > H * 0.99:
        k = (H * 0.99) / ch
        ch *= k
        cw *= k
    px, py = W * cx, H * cy
    x0 = max(0.0, min(W - cw, px - cw * 0.5))
    y0 = max(0.0, min(H - ch, py - ch * 0.5))
    return im.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch)))


def classic_grab(rgb: np.ndarray, rect_rel, iters: int = 3) -> np.ndarray:
    """Классический GrabCut по одной рамке GC_INIT_WITH_RECT (стабильный для простых студийных фото)."""
    orig_h, orig_w = rgb.shape[:2]
    sc = min(1.0, 440.0 / max(1, orig_h))
    small = cv2.resize(rgb, (max(32, int(orig_w * sc)), max(32, int(orig_h * sc))), interpolation=cv2.INTER_AREA)
    sh, sw = small.shape[:2]
    bgr = cv2.cvtColor(small, cv2.COLOR_RGB2BGR)
    bgd = np.zeros((1, 65), np.float64)
    fgd = np.zeros((1, 65), np.float64)
    gm = np.zeros((sh, sw), np.uint8)
    x0, y0, rw, rh = rect_rel
    cv2.grabCut(bgr, gm, (int(sw * x0), int(sh * y0), max(10, int(sw * rw)), max(10, int(sh * rh))), bgd, fgd, iters, cv2.GC_INIT_WITH_RECT)
    m = np.where((gm == cv2.GC_FGD) | (gm == cv2.GC_PR_FGD), 1, 0).astype(np.uint8)
    m = clean_mask(m, min_area_ratio=0.0025, close_px=5)
    return cv2.resize(m, (orig_w, orig_h), interpolation=cv2.INTER_NEAREST)



SYBAU_POLYGON_POINTS = [
    (0.290, 0.012), (0.365, 0.012),
    (0.398, 0.040), (0.408, 0.105), (0.402, 0.175), (0.378, 0.225),
    (0.382, 0.240), (0.465, 0.275),
    (0.492, 0.380), (0.495, 0.455),
    (0.478, 0.465), (0.488, 0.555), (0.508, 0.665), (0.525, 0.725), (0.520, 0.766), (0.485, 0.778),
    (0.474, 0.735), (0.425, 0.738),
    (0.422, 0.995), (0.176, 0.995),
    (0.173, 0.742), (0.130, 0.745),
    (0.118, 0.785), (0.112, 0.740),
    (0.107, 0.640), (0.103, 0.455),
    (0.110, 0.370), (0.152, 0.300), (0.265, 0.242),
    (0.270, 0.222), (0.260, 0.155), (0.265, 0.055),
]


def process_sergey(only_keys: set[str] | None = None) -> None:
    OUT_SERGEY.mkdir(parents=True, exist_ok=True)
    for p in sorted((ROOT / "assets" / "sergey").glob("*.jpg")):
        if only_keys is not None and p.stem not in only_keys:
            continue
        cfg = STICKER_CFG.get(p.stem, {})
        rgb = load_rgb(p)
        im_pil = Image.open(p).convert("RGB")
        card_src = im_pil
        if p.stem == "sybau-shutyourbitchassup":
            # Карточка для галереи/музея — тоже без правой надписи Sybau: берём только область Сергея до x=0.49!
            W, H = im_pil.size
            left_only = im_pil.crop((0, 0, int(W * 0.49), H))
            card_src = centered_crop(left_only, 0.65, 0.42, 0.96, 0.78)
        elif cfg.get("card_center"):
            cx, cy, wr, asp = cfg["card_center"]
            card_src = centered_crop(im_pil, cx, cy, wr, asp)
        elif cfg.get("card_crop"):
            W, H = im_pil.size
            x0, y0, x1, y1 = cfg["card_crop"]
            card_src = im_pil.crop((int(W * x0), int(H * y0), max(int(W * x0) + 10, int(W * x1)), max(int(H * y0) + 10, int(H * y1))))
        card = make_rounded_card(card_src, out_h=270, border=(72, 214, 255, 255), radius=22)
        card.save(OUT_SERGEY / f"{p.stem}_card.png")

        if cfg.get("card_only"):
            # Для стикеров, которым лучше быть аккуратной ближней карточкой без срезов: сохраняем и cut-копию той же карточки,
            # чтобы любой код, читающий *_cut.png, получал чистый, красивый спрайт.
            cut_copy = card.copy()
            cut_copy.save(OUT_SERGEY / f"{p.stem}_cut.png")
            print(f"Сергей {p.stem}: используется чистая ближняя карточка {card.size}")
            continue

        work_rgb = rgb
        if cfg.get("manual_poly") == "sybau":
            # Точный полигон силуэта с мелкой сетки 0.05: вся белая футболка целая (GrabCut терял её на белом песке),
            # правая рука на месте (до x=0.525), а надпись «Sybau» начинается только с x=0.54 — её НЕТ на 100%!
            Wh, Hh = work_rgb.shape[1], work_rgb.shape[0]
            msk_im = Image.new("L", (Wh, Hh), 0)
            ImageDraw.Draw(msk_im).polygon([(x * Wh, y * Hh) for x, y in SYBAU_POLYGON_POINTS], fill=255)
            msk_im = msk_im.filter(ImageFilter.GaussianBlur(radius=1.2))
            m = (np.array(msk_im) / 255.0)
            st = make_sticker(work_rgb, m, max_height=280)
            st.save(OUT_SERGEY / f"{p.stem}_cut.png")
            print(f"Сергей {p.stem}: чистый полигональный стикер без Sybau, итог {st.size}")
            continue
        if cfg.get("classic_rect"):
            m = classic_grab(work_rgb, cfg["classic_rect"], iters=4)
            st = make_sticker(work_rgb, m, max_height=280)
            st.save(OUT_SERGEY / f"{p.stem}_cut.png")
            print(f"Сергей {p.stem}: classic доля {m.mean():.2f}, итог {st.size}")
            continue
        roi = cfg.get("roi", (0.06, 0.02, 0.88, 0.95))
        fg_core = cfg.get("fg_core", [])
        if cfg.get("pre_crop_w"):
            W, H = im_pil.size
            wcut = int(W * float(cfg["pre_crop_w"]))
            im_sub = im_pil.crop((0, 0, wcut, H))
            work_rgb = np.array(im_sub.convert("RGB"))
            # Пересчитываем roi/fg_core из долей полного исходника в доли обрезанной полосы:
            # проще сразу задать roi/fg_core относительно ширины work_rgb!
            # Для sybau roi=(0.04,0.02,0.90,0.97) уже подобран под полосу 0..0.335 ширины!
        # Маленькие точки стопроцентного переднего плана — строго в центре торса/лица (не возле краёв силуэта!)
        seeds = []
        for fb in fg_core:
            sx = fb[0] + fb[2] * 0.38
            sy = fb[1] + fb[3] * 0.38
            seeds.append((sx, sy, max(0.02, fb[2] * 0.24), max(0.015, fb[3] * 0.24)))
        m = grab_mask(
            work_rgb,
            rect_rel=roi,
            fg_boxes_rel=fg_core,
            definite_fg_rel=seeds,
            iters=5 if p.stem == "sybau-shutyourbitchassup" else 3,
        )
        # Дополнительная жёсткая защита nerd от сторис-панели даже в пикселях:
        if p.stem == "nerd":
            mh, mw = m.shape
            y_lim = int(mh * 0.755)
            m[y_lim:, :] = 0
        st = make_sticker(work_rgb, m, max_height=280)
        st.save(OUT_SERGEY / f"{p.stem}_cut.png")
        print(f"Сергей {p.stem}: доля силуэта {m.mean():.2f}, итог {st.size}")


def process_terrain() -> None:
    """Чистая, бесшовная, без чёрных точек зелёная трава на палитре Kenney Tiny Farm.

    Никаких случайных пикселей из цветочных тайлов (которые давали чёрные точки обводки)!
    Только мягкая трава однородного оттенка + аккуратные травинки с обёрткой modulo P,
    а настоящие ЦЕЛЫЕ цветочки tiny-farm рисуются поверх как декор в SpriteLibrary.
    """
    from PIL import Image as _PILImage, ImageDraw as _ImageDraw
    terr_dir = OUT / "terrain"
    terr_dir.mkdir(parents=True, exist_ok=True)
    P = 64
    base = (126, 186, 99)
    grass = _PILImage.new("RGBA", (P, P), (*base, 255))
    draw = _ImageDraw.Draw(grass)
    rng = np.random.default_rng(6707)
    # Мягкие парные мазки (draw + wrap modulo 64 — рисуются и на противоположном крае => строго бесшовно!)
    def wrap_rect(x0, y0, x1, y1, col):
        for dx in (-P, 0, P):
            for dy in (-P, 0, P):
                xx0, yy0, xx1, yy1 = x0 + dx, y0 + dy, x1 + dx, y1 + dy
                if xx1 >= 0 and xx0 < P and yy1 >= 0 and yy0 < P:
                    draw.rectangle((xx0, yy0, xx1 - 1, yy1 - 1), fill=col)
    def wrap_line(x0, y0, x1, y1, col):
        for dx in (-P, 0, P):
            for dy in (-P, 0, P):
                draw.line((x0 + dx, y0 + dy, x1 + dx, y1 + dy), fill=col, width=1)
    # v0.1.1+: плитка НЕ должна быть одним цветом (старая: 89% пикселей — один RGB,
    # σ зелёного ~6 — на мониторе игрока трава читалась как статичная заливка, а вся
    # детализация висела только на полупрозрачных мазках запекания). Поэтому плитка
    # сама богатая: пятна тона + сотни травинок + крапины + светлые кончики, mean цвета
    # при этом остаётся около базового (126,186,99) — палитра запекания не страдает.
    patch_cols = ((112, 172, 88), (118, 180, 94), (140, 202, 110), (150, 212, 118))
    for _ in range(90):
        x = int(rng.integers(0, P))
        y = int(rng.integers(0, P))
        col = patch_cols[int(rng.integers(0, len(patch_cols)))]
        wrap_rect(x, y, x + 3, y + 2, col)
    # Короткие травинки-линии (как стебельки из tiny-farm, но в цветах травы, без чёрного контура):
    blade_cols = ((96, 160, 76), (108, 170, 84), (156, 216, 120), (176, 228, 132))
    for _ in range(240):
        x = int(rng.integers(0, P))
        y = int(rng.integers(0, P))
        h = int(rng.integers(3, 7))
        lean = int(rng.integers(-1, 2))
        col = blade_cols[int(rng.integers(0, len(blade_cols)))]
        wrap_line(x, y, x + lean, y - h, col)
    # Мелкие крапины темнее/светлее базы:
    dot_cols = ((98, 164, 80), (164, 222, 128))
    for _ in range(130):
        x = int(rng.integers(0, P))
        y = int(rng.integers(0, P))
        col = dot_cols[int(rng.integers(0, len(dot_cols)))]
        wrap_rect(x, y, x + int(rng.integers(1, 3)), y + 1, col)
    # Редкие яркие кончики травинок (1px, дозированно — без конфетти):
    tip_cols = ((196, 236, 146), (210, 242, 158))
    for _ in range(55):
        x = int(rng.integers(0, P))
        y = int(rng.integers(0, P))
        col = tip_cols[int(rng.integers(0, len(tip_cols)))]
        wrap_rect(x, y, x + 1, y + 1, col)
    grass.save(terr_dir / "grass_patch.png")

    # Каменная бордюрная плита в палитре пака (без контрастных чёрных квадратов)
    stone_patch = _PILImage.new("RGBA", (16, 16), (223, 175, 142, 255))
    sd = _ImageDraw.Draw(stone_patch)
    sd.rectangle((0, 0, 15, 15), outline=(202, 150, 118, 255))
    sd.line((0, 8, 15, 8), fill=(202, 150, 118, 255), width=1)
    sd.line((8, 0, 8, 8), fill=(202, 150, 118, 255), width=1)
    sd.line((4, 8, 4, 15), fill=(202, 150, 118, 255), width=1)
    sd.point([(3, 3), (11, 4), (12, 12), (2, 12)], fill=(232, 190, 158, 255))
    stone_patch.save(terr_dir / "stone_tile.png")
    print("Трава (чистая бесшовная 64x64) и каменный бордюр сохранены.")


def process_anya() -> None:
    anya_p = ROOT / "assets" / "anya-sergeysgf" / "anya.jpg"
    rgb = load_rgb(anya_p)
    m = grab_mask(rgb, rect_rel=(0.01, 0.06, 0.98, 0.93), init_mask_rel=(0.28, 0.14, 0.48, 0.55), iters=4)
    # Аня сидит за столом — нижняя линия стола внизу часто выходит рваной. Оставляем
    # вырезание как вариант и параллельно делаем идеальную круглую стикер-рамку.
    st_anya = make_sticker(rgb, m, max_height=280)
    st_anya.save(OUT_ANYA / "anya_cut.png")

    card = make_rounded_card(Image.fromarray(rgb), out_h=270, border=(255, 156, 204, 255), radius=46)
    card.save(OUT_ANYA / "anya_card.png")

    # Круглый портрет в аккуратной розово-белой оправе — 100% чистый вид
    por = Image.open(anya_p).convert("RGBA")
    pw, ph = por.size
    side = int(min(pw, ph) * 0.86)
    cx, cy = int(pw * 0.53), int(ph * 0.44)
    l = max(0, min(pw - side, cx - side // 2))
    t = max(0, min(ph - side, cy - side // 2))
    crop = por.crop((l, t, l + side, t + side)).resize((300, 300), Image.Resampling.LANCZOS)
    msk = Image.new("L", (300, 300), 0)
    ImageDraw.Draw(msk).ellipse((0, 0, 299, 299), fill=255)
    crop.putalpha(msk)
    cc = Image.new("RGBA", (326, 338), (0, 0, 0, 0))
    cdr = ImageDraw.Draw(cc)
    cdr.ellipse((9, 13, 323, 325), fill=(20, 12, 26, 110))
    cdr.ellipse((2, 2, 321, 321), fill=(255, 160, 208, 255))
    cc.alpha_composite(crop, (13, 13))
    cc.save(OUT_ANYA / "anya_portrait_circle.png")

    # Для компаньона на арене важно, чтобы рядом с Сергеем стояла узнаваемая Аня без
    # криво срезанных волос/плеч — выберем визуально между anya_cut и anya_card.
    # Сохраним «стоящий стикер-кружок/медальон» тоже как fallback с ногами тени
    print(f"Аня: cut доля {m.mean():.2f}, итог {st_anya.size}")



def process_famsul() -> None:
    OUT_FEM.mkdir(parents=True, exist_ok=True)
    sheets_info = {}

    im2 = Image.open(FEM_DIR / "2.webp")
    raw_fem = []
    for i in range(im2.n_frames):
        im2.seek(i)
        dms = max(16, int(im2.info.get("duration", 45)))
        rgb_arr = np.array(im2.convert("RGB")).astype(np.uint8)
        lum = rgb_arr.astype(np.int32).sum(axis=2)
        # Фон — почти чёрный с суммой яркостей около 12; берём допуск до 105 (заодно антиалиасинг у краёв)
        bgm = border_flood_fast(rgb_arr, lum < 105)
        fg = clean_mask((~bgm).astype(np.uint8), min_area_ratio=0.004, close_px=7)
        # Дополнительно: оставляем только куски вблизи центра масс крупнейшего пятна (отсекаем редкие брызги)
        num, labels, stats, centroids = cv2.connectedComponentsWithStats(fg, connectivity=8)
        if num > 1:
            big_idx = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
            bx, by = centroids[big_idx]
            keep = np.zeros_like(fg)
            for ci in range(1, num):
                if int(stats[ci, cv2.CC_STAT_AREA]) < 250:
                    continue
                cx, cy = centroids[ci]
                if (cx - bx) ** 2 + (cy - by) ** 2 <= (115.0 ** 2) or ci == big_idx:
                    keep[labels == ci] = 1
            fg = keep
        alpha_img = Image.fromarray((fg * 255).astype(np.uint8), mode="L").filter(ImageFilter.GaussianBlur(radius=0.7))
        pil_f = Image.fromarray(rgb_arr, "RGB").convert("RGBA")
        pil_f.putalpha(alpha_img)
        raw_fem.append((pil_f, fg, dms))

    # Выравнивание каждого кадра на единую точку (ступни и медиана X силуэта), чтобы Фам Суль стояла на месте
    boxes = []
    for _, m, _ in raw_fem:
        yy, xx = np.where(m > 0)
        if len(yy) == 0:
            boxes.append((0, 0, 10, 10, 5, 10))
        else:
            # медиана x (устойчива к вытянутым волосам), нижняя точка y (ступни)
            cx = float(np.percentile(xx, 42))
            yb = int(yy.max())
            boxes.append((int(xx.min()), int(yy.min()), int(xx.max()) + 1, yb, cx, yb))
    widths = [b[2] - b[0] for b in boxes]
    max_w = int(np.percentile(widths, 90)) + 40
    max_h = max(min(im2.height, b[5] - b[1]) for b in boxes) + 40
    CW, CH = max(260, max_w), max(300, max_h)
    ax_cx, ax_yb = CW // 2, CH - 20
    lined, durs2 = [], []
    for (f, m, dms), (x0, y0, x1, y1, cx, yb) in zip(raw_fem, boxes):
        sub = f.crop((max(0, x0 - 10), max(0, y0 - 10), min(im2.width, x1 + 10), min(im2.height, y1 + 6)))
        # относительные координаты опор в sub
        sub_cx = cx - (x0 - 10)
        sub_yb = yb - (y0 - 10)
        canvas = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        px = int(round(ax_cx - sub_cx))
        py = int(round(ax_yb - sub_yb))
        canvas.alpha_composite(sub, (px, py))
        # Нежный светло-розовый контур чтобы чёрный корсет не сливался с тенью
        outer = canvas.getchannel("A").filter(ImageFilter.MaxFilter(7))
        rim = Image.new("RGBA", (CW, CH), (255, 205, 236, 0))
        rim.putalpha(outer.point(lambda v: int(v * 0.9)))
        rim.alpha_composite(canvas)
        lined.append(rim)
        durs2.append(dms)
    info2 = save_sheet(lined, durs2, OUT_FEM / "famsul_idle_sheet.png", key_offset_bottom=True)
    sheets_info["famsul_idle"] = info2
    lined[0].save(OUT_FEM / "famsul_idle_preview.png")
    print(f"Фам Суль idle (2.webp): {info2['count']} кадров {info2['frame_w']}x{info2['frame_h']} (выровнено по стопам)")

    im3 = Image.open(FEM_DIR / "3.webp")
    raw3 = []
    for i in range(im3.n_frames):
        im3.seek(i)
        rgbf = np.array(im3.convert("RGB"))
        bgm = border_flood_fast(rgbf, (rgbf[:, :, 0] > 230) & (rgbf[:, :, 1] > 230) & (rgbf[:, :, 2] > 230))
        fg = clean_mask((~bgm).astype(np.uint8), min_area_ratio=0.005, close_px=3)
        a_img = Image.fromarray((fg * 255).astype(np.uint8), mode="L").filter(ImageFilter.GaussianBlur(radius=0.6))
        f = Image.fromarray(rgbf).convert("RGBA")
        f.putalpha(a_img)
        raw3.append((f, max(16, int(im3.info.get("duration", 100)))))

    # Голова из 3.webp: сохраняем кадры ЦЕЛИКОМ в исходных пропорциях и положении, просто уменьшенные до 180x180!
    # Так она вращается так, как задумал художник (с близкими пролётами и отлетанием назад), не срезаясь по глазам.
    cropped3, durs3 = [], []
    for f, dms in raw3:
        sq = f.resize((180, 180), Image.Resampling.LANCZOS)
        # Тонкая мягкая обводка по альфе
        outer = sq.getchannel("A").filter(ImageFilter.MaxFilter(3))
        rim = Image.new("RGBA", (180, 180), (255, 230, 245, 0))
        rim.putalpha(outer.point(lambda v: int(v * 0.7)))
        rim.alpha_composite(sq)
        cropped3.append(rim)
        durs3.append(dms)
    info3 = save_sheet(cropped3, durs3, OUT_FEM / "famsul_head_sheet.png", key_offset_bottom=False)
    sheets_info["famsul_head"] = info3
    cropped3[0].save(OUT_FEM / "famsul_head_preview.png")
    print(f"Фам Суль голова (3.webp): {info3['count']} кадров {info3['frame_w']}x{info3['frame_h']}")

    # 1, 4, 5 — анимированные карточки
    for num in (1, 4, 5):
        im = Image.open(FEM_DIR / f"{num}.webp")
        cards, durs = [], []
        for i in range(im.n_frames):
            im.seek(i)
            durs.append(max(16, int(im.info.get("duration", 60))))
            cards.append(make_rounded_card(im.convert("RGBA"), out_h=240, border=(238, 96, 166, 255), radius=22))
        info = save_sheet(cards, durs, OUT_FEM / f"famsul_card{num}_sheet.png")
        sheets_info[f"famsul_card{num}"] = info
        print(f"Фам Суль карточка {num}: {info['count']} кадров {info['frame_w']}x{info['frame_h']}")

    (OUT_FEM / "sheets.json").write_text(json.dumps(sheets_info, ensure_ascii=False, indent=2), encoding="utf8")
    print("Фам Суль: все листы обновлены.")


def process_vlad() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    # Стикер Влада
    vlad_p = ROOT / "assets" / "friend-vlad" / "sticker.webp"
    if vlad_p.exists():
        vim = Image.open(vlad_p)
        vim.seek(0)
        raw_v = vim.convert("RGBA")
        make_rounded_card(raw_v, out_h=230, border=(150, 110, 255, 255), radius=28).save(OUT / "vlad_card.png")
        # Чистый прозрачный стикер Влада без рамки — для события «Влад залетает» в бою и галереи
        sc = 240.0 / max(raw_v.width, raw_v.height)
        vr = raw_v.resize((max(8, int(raw_v.width * sc)), max(8, int(raw_v.height * sc))), Image.Resampling.LANCZOS)
        vr.save(OUT / "vlad_sticker.png")



def main() -> None:
    import sys
    only = "all"
    if "--only" in sys.argv:
        only = sys.argv[sys.argv.index("--only") + 1]
    parts = set(only.split(",")) if only != "all" else {"sergey", "anya", "terrain", "famsul", "vlad"}
    for d in (OUT_SERGEY, OUT_FEM, OUT_ANYA, OUT / "terrain"):
        d.mkdir(parents=True, exist_ok=True)
    if "sergey" in parts:
        process_sergey()
    if "terrain" in parts:
        process_terrain()
    if "anya" in parts:
        process_anya()
    if "famsul" in parts:
        process_famsul()
    if "vlad" in parts:
        process_vlad()
    # Если передали конкретные имена стикеров — пересоберём только их
    known = {"sergey", "terrain", "anya", "famsul", "vlad"}
    extra = parts - known
    if extra:
        process_sergey(extra)
    print("Готово! Подготовленные спрайты в", OUT)


if __name__ == "__main__":
    main()
