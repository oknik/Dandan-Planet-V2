import math
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageFilter

from sketch_cards import render_cartoon_card
from sketch_templates import CATEGORIES, CATEGORY_ASYM, CATEGORY_CN, build_template_images

CANVAS_SIZE = 128
CHAMFER_SIZE = 64
CACHE_VERSION = "100cat_v1"
CACHE_PATH = Path(__file__).resolve().parent / "data" / f"sketch_index_{CACHE_VERSION}.npz"

_CHAMFER_GRID_D2 = (
    np.arange(CHAMFER_SIZE, dtype=np.float32)[:, None]
    - np.arange(CHAMFER_SIZE, dtype=np.float32)[None, :]
) ** 2


def _exact_edt_64(mask_64: np.ndarray) -> np.ndarray:
    """Exact 2D Euclidean Distance Transform on a 64x64 boolean stroke mask."""
    g = np.where(mask_64, 0.0, 1e6).astype(np.float32)
    dt1 = np.min(g[:, None, :] + _CHAMFER_GRID_D2[:, :, None], axis=0)
    dt2 = np.min(dt1[:, :, None] + _CHAMFER_GRID_D2[None, :, :], axis=1)
    return np.sqrt(np.maximum(dt2, 0.0))


def _downsample_mask_64(stroke_128: np.ndarray) -> np.ndarray:
    reshaped = stroke_128.reshape(CHAMFER_SIZE, 2, CHAMFER_SIZE, 2)
    return np.any(reshaped, axis=(1, 3))


def _zhang_suen_thin(binary: np.ndarray, max_iter: int = 20) -> np.ndarray:
    img = np.pad(binary.astype(np.uint8), 1, mode="constant")
    for _ in range(max_iter):
        changed = False
        for step in (0, 1):
            p2 = img[:-2, 1:-1]
            p3 = img[:-2, 2:]
            p4 = img[1:-1, 2:]
            p5 = img[2:, 2:]
            p6 = img[2:, 1:-1]
            p7 = img[2:, :-2]
            p8 = img[1:-1, :-2]
            p9 = img[:-2, :-2]
            p1 = img[1:-1, 1:-1]

            neighbors = p2 + p3 + p4 + p5 + p6 + p7 + p8 + p9
            transitions = (
                ((p2 == 0) & (p3 == 1)).astype(np.uint8)
                + ((p3 == 0) & (p4 == 1)).astype(np.uint8)
                + ((p4 == 0) & (p5 == 1)).astype(np.uint8)
                + ((p5 == 0) & (p6 == 1)).astype(np.uint8)
                + ((p6 == 0) & (p7 == 1)).astype(np.uint8)
                + ((p7 == 0) & (p8 == 1)).astype(np.uint8)
                + ((p8 == 0) & (p9 == 1)).astype(np.uint8)
                + ((p9 == 0) & (p2 == 1)).astype(np.uint8)
            )

            if step == 0:
                cond = (p2 * p4 * p6 == 0) & (p4 * p6 * p8 == 0)
            else:
                cond = (p2 * p4 * p8 == 0) & (p2 * p6 * p8 == 0)

            remove = (p1 == 1) & (neighbors >= 2) & (neighbors <= 6) & (transitions == 1) & cond
            if np.any(remove):
                img[1:-1, 1:-1][remove] = 0
                changed = True
        if not changed:
            break
    return img[1:-1, 1:-1] > 0


def _dilate3x3(binary: np.ndarray, iterations: int = 1) -> np.ndarray:
    out = binary
    for _ in range(iterations):
        p = np.pad(out, 1, mode="constant")
        out = (
            p[:-2, :-2] | p[:-2, 1:-1] | p[:-2, 2:]
            | p[1:-1, :-2] | p[1:-1, 1:-1] | p[1:-1, 2:]
            | p[2:, :-2] | p[2:, 1:-1] | p[2:, 2:]
        )
    return out


def _gaussian_blur_np(arr: np.ndarray, radius: float) -> np.ndarray:
    pil = Image.fromarray(np.clip(arr * 255.0, 0, 255).astype(np.uint8), mode="L")
    blurred = pil.filter(ImageFilter.GaussianBlur(radius=radius))
    return np.asarray(blurred, dtype=np.float32) / 255.0


def _analyze_holes(closed_stroke: np.ndarray) -> Tuple[int, float, float, float, float]:
    bg = ~closed_stroke
    h, w = bg.shape
    visited = ~bg.copy()
    stack: List[Tuple[int, int]] = []

    for x in range(w):
        if not visited[0, x]:
            visited[0, x] = True
            stack.append((0, x))
        if not visited[h - 1, x]:
            visited[h - 1, x] = True
            stack.append((h - 1, x))
    for y in range(h):
        if not visited[y, 0]:
            visited[y, 0] = True
            stack.append((y, 0))
        if not visited[y, w - 1]:
            visited[y, w - 1] = True
            stack.append((y, w - 1))

    while stack:
        cy, cx = stack.pop()
        if cy > 0 and not visited[cy - 1, cx]:
            visited[cy - 1, cx] = True
            stack.append((cy - 1, cx))
        if cy + 1 < h and not visited[cy + 1, cx]:
            visited[cy + 1, cx] = True
            stack.append((cy + 1, cx))
        if cx > 0 and not visited[cy, cx - 1]:
            visited[cy, cx - 1] = True
            stack.append((cy, cx - 1))
        if cx + 1 < w and not visited[cy, cx + 1]:
            visited[cy, cx + 1] = True
            stack.append((cy, cx + 1))

    holes_mask = ~visited
    if not np.any(holes_mask):
        return 0, 0.0, 0.0, 0.0, 0.5

    hole_centers_x: List[float] = []
    hole_centers_y: List[float] = []
    total_hole_area = 0

    ys, xs = np.nonzero(holes_mask)
    for sy, sx in zip(ys.tolist(), xs.tolist()):
        if visited[sy, sx]:
            continue
        comp_x = 0.0
        comp_y = 0.0
        comp_n = 0
        visited[sy, sx] = True
        q = [(sy, sx)]
        while q:
            cy, cx = q.pop()
            comp_x += cx
            comp_y += cy
            comp_n += 1
            if cy > 0 and not visited[cy - 1, cx]:
                visited[cy - 1, cx] = True
                q.append((cy - 1, cx))
            if cy + 1 < h and not visited[cy + 1, cx]:
                visited[cy + 1, cx] = True
                q.append((cy + 1, cx))
            if cx > 0 and not visited[cy, cx - 1]:
                visited[cy, cx - 1] = True
                q.append((cy, cx - 1))
            if cx + 1 < w and not visited[cy, cx + 1]:
                visited[cy, cx + 1] = True
                q.append((cy, cx + 1))
        if comp_n >= 26:
            total_hole_area += comp_n
            hole_centers_x.append(comp_x / comp_n / w)
            hole_centers_y.append(comp_y / comp_n / h)

    num_holes = len(hole_centers_x)
    if num_holes == 0:
        return 0, 0.0, 0.0, 0.0, 0.5

    area_ratio = min(1.0, total_hole_area / float(h * w * 0.45))
    spread_x = float(np.std(hole_centers_x)) if num_holes > 1 else 0.0
    spread_y = float(np.std(hole_centers_y)) if num_holes > 1 else 0.0
    mean_y = float(np.mean(hole_centers_y))
    return num_holes, area_ratio, spread_x * 3.0, spread_y * 3.0, mean_y


def _soft_hog(field: np.ndarray, grid_n: int, orient_bins: int = 8) -> np.ndarray:
    gy = np.zeros_like(field)
    gx = np.zeros_like(field)
    gy[1:-1, :] = field[2:, :] - field[:-2, :]
    gx[:, 1:-1] = field[:, 2:] - field[:, :-2]

    mag = np.hypot(gx, gy)
    mask = mag > 1e-4
    if not np.any(mask):
        return np.zeros(grid_n * grid_n * orient_bins, dtype=np.float32)

    ang = np.mod(np.arctan2(gy, gx), np.pi)
    h, w = field.shape

    yy, xx = np.nonzero(mask)
    m = mag[yy, xx]
    a = ang[yy, xx]

    gy_f = (yy + 0.5) / h * grid_n - 0.5
    gx_f = (xx + 0.5) / w * grid_n - 0.5
    iy0 = np.floor(gy_f).astype(np.int32)
    ix0 = np.floor(gx_f).astype(np.int32)
    wy1 = gy_f - iy0
    wx1 = gx_f - ix0
    wy0 = 1.0 - wy1
    wx0 = 1.0 - wx1

    ga_f = a / np.pi * orient_bins
    ia0 = np.floor(ga_f).astype(np.int32) % orient_bins
    wa1 = ga_f - np.floor(ga_f)
    wa0 = 1.0 - wa1
    ia1 = (ia0 + 1) % orient_bins

    hist = np.zeros((grid_n, grid_n, orient_bins), dtype=np.float32)

    for iy, wy in ((iy0, wy0), (iy0 + 1, wy1)):
        valid_y = (iy >= 0) & (iy < grid_n)
        for ix, wx in ((ix0, wx0), (ix0 + 1, wx1)):
            valid = valid_y & (ix >= 0) & (ix < grid_n)
            if not np.any(valid):
                continue
            w_spatial = m[valid] * wy[valid] * wx[valid]
            vy = iy[valid]
            vx = ix[valid]
            np.add.at(hist, (vy, vx, ia0[valid]), w_spatial * wa0[valid])
            np.add.at(hist, (vy, vx, ia1[valid]), w_spatial * wa1[valid])

    vec = hist.ravel()
    norm = float(np.linalg.norm(vec))
    if norm > 1e-6:
        vec /= norm
    return vec


def _polar_descriptor(field: np.ndarray, n_rings: int = 5, n_sectors: int = 12) -> np.ndarray:
    total = float(field.sum())
    if total < 1e-5:
        return np.zeros(n_rings * n_sectors, dtype=np.float32)

    h, w = field.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cy = float((yy * field).sum() / total)
    cx = float((xx * field).sum() / total)

    dy = yy - cy
    dx = xx - cx
    r = np.hypot(dx, dy)
    max_r = max(20.0, float(np.percentile(r[field > 0.08], 96)) if np.any(field > 0.08) else 45.0)

    ring_idx = np.clip((r / (max_r + 1e-5) * n_rings).astype(np.int32), 0, n_rings - 1)
    sec_idx = np.floor((np.arctan2(dy, dx) + np.pi) / (2 * np.pi) * n_sectors).astype(np.int32) % n_sectors

    hist = np.zeros((n_rings, n_sectors), dtype=np.float32)
    np.add.at(hist, (ring_idx.ravel(), sec_idx.ravel()), field.ravel())
    vec = hist.ravel()
    norm = float(np.linalg.norm(vec))
    if norm > 1e-6:
        vec /= norm
    return vec


def preprocess_ink(gray_img: Image.Image) -> Optional[Tuple[np.ndarray, float]]:
    arr = np.asarray(gray_img.convert("L"), dtype=np.float32)
    bg = float(np.percentile(arr, 90))
    if bg < 128:
        ink = arr > (bg + 35)
    else:
        ink = (bg - arr) > 35

    if int(ink.sum()) < 35:
        return None

    ys, xs = np.nonzero(ink)
    y0, y1 = int(ys.min()), int(ys.max())
    x0, x1 = int(xs.min()), int(xs.max())
    h = max(1, y1 - y0 + 1)
    w = max(1, x1 - x0 + 1)

    if h < 8 and w < 8:
        return None

    aspect = float(w) / float(h)
    crop = ink[y0 : y1 + 1, x0 : x1 + 1].astype(np.uint8) * 255

    max_inner = 100
    gamma = 0.58
    if aspect >= 1.0:
        tw = max_inner
        th = max(22, int(round(max_inner / (aspect ** gamma))))
    else:
        th = max_inner
        tw = max(22, int(round(max_inner * (aspect ** gamma))))

    pil_crop = Image.fromarray(crop, mode="L").resize((tw, th), Image.Resampling.BILINEAR)
    canvas = np.zeros((CANVAS_SIZE, CANVAS_SIZE), dtype=bool)
    oy = (CANVAS_SIZE - th) // 2
    ox = (CANVAS_SIZE - tw) // 2
    canvas[oy : oy + th, ox : ox + tw] = np.asarray(pil_crop) > 64

    skel = _zhang_suen_thin(canvas)
    uniform = _dilate3x3(skel, iterations=1)
    return uniform, aspect


def extract_features_from_stroke(uniform_stroke: np.ndarray, aspect: float) -> np.ndarray:
    smooth_fine = _gaussian_blur_np(uniform_stroke.astype(np.float32), radius=2.0)
    smooth_coarse = _gaussian_blur_np(uniform_stroke.astype(np.float32), radius=4.3)

    hog7 = _soft_hog(smooth_fine, grid_n=7, orient_bins=8)
    hog4 = _soft_hog(smooth_fine, grid_n=4, orient_bins=8)

    occ_pil = Image.fromarray(np.clip(smooth_coarse * 255.0, 0, 255).astype(np.uint8), mode="L").resize(
        (14, 14), Image.Resampling.BILINEAR
    )
    occ = np.asarray(occ_pil, dtype=np.float32).ravel()
    occ_norm = float(np.linalg.norm(occ))
    if occ_norm > 1e-6:
        occ /= occ_norm

    polar = _polar_descriptor(smooth_fine, n_rings=5, n_sectors=12)

    log_aspect = float(np.clip(math.log(max(0.15, min(6.5, aspect))), -1.4, 1.4)) / 1.4

    row_mass = smooth_fine.sum(axis=1)
    col_mass = smooth_fine.sum(axis=0)
    total_mass = float(row_mass.sum()) + 1e-6
    top_frac = float(row_mass[:43].sum() / total_mass)
    mid_frac = float(row_mass[43:85].sum() / total_mass)
    bot_frac = float(row_mass[85:].sum() / total_mass)

    left_frac = float(col_mass[:43].sum() / total_mass)
    cmid_frac = float(col_mass[43:85].sum() / total_mass)
    right_frac = float(col_mass[85:].sum() / total_mass)

    flipped_h = np.fliplr(smooth_coarse)
    denom_h = float(np.linalg.norm(smooth_coarse) * np.linalg.norm(flipped_h)) + 1e-6
    h_sym = float((smooth_coarse * flipped_h).sum() / denom_h)

    flipped_v = np.flipud(smooth_coarse)
    denom_v = float(np.linalg.norm(smooth_coarse) * np.linalg.norm(flipped_v)) + 1e-6
    v_sym = float((smooth_coarse * flipped_v).sum() / denom_v)

    yy, xx = np.mgrid[0:CANVAS_SIZE, 0:CANVAS_SIZE].astype(np.float32)
    rr = np.hypot(xx - CANVAS_SIZE / 2.0, yy - CANVAS_SIZE / 2.0)
    center_ink = float(smooth_fine[rr < 18].sum() / total_mass)
    ring_ink = float(smooth_fine[(rr >= 18) & (rr < 38)].sum() / total_mass)
    outer_ink = float(smooth_fine[rr >= 38].sum() / total_mass)

    stroke_density = min(1.0, float(uniform_stroke.sum()) / 1600.0)

    closed = _dilate3x3(uniform_stroke, iterations=1)
    num_holes, hole_area, hole_sx, hole_sy, hole_my = _analyze_holes(closed)
    h_zero = 1.0 if num_holes == 0 else 0.0
    h_one = 1.0 if num_holes == 1 else 0.0
    h_two = 1.0 if num_holes == 2 else 0.0
    h_many = min(1.0, max(0, num_holes - 2) / 3.0)

    struct_vec = np.array(
        [
            log_aspect * 1.35,
            top_frac,
            mid_frac,
            bot_frac,
            left_frac * 0.6,
            cmid_frac * 0.6,
            right_frac * 0.6,
            h_sym * 0.8,
            v_sym * 0.6,
            center_ink * 1.2,
            ring_ink * 1.2,
            outer_ink * 1.2,
            stroke_density * 0.7,
            h_zero * 0.7,
            h_one * 0.8,
            h_two * 0.85,
            h_many * 0.7,
            hole_area * 1.1,
            min(1.2, hole_sx),
            min(1.2, hole_sy),
            hole_my - 0.5,
        ],
        dtype=np.float32,
    )
    s_norm = float(np.linalg.norm(struct_vec))
    if s_norm > 1e-6:
        struct_vec /= s_norm

    combined = np.concatenate(
        [
            hog7 * 1.00,
            hog4 * 0.82,
            occ * 0.72,
            polar * 0.45,
            struct_vec * 0.74,
        ]
    ).astype(np.float32)
    c_norm = float(np.linalg.norm(combined))
    if c_norm > 1e-6:
        combined /= c_norm
    return combined


class OfflineSketchRecognizer:
    def __init__(self) -> None:
        self._labels: List[str] = []
        self._matrix: Optional[np.ndarray] = None
        self._masks64: Optional[np.ndarray] = None
        self._edts64: Optional[np.ndarray] = None
        self._log_aspects: Optional[np.ndarray] = None
        self._mask_flat_indices: List[np.ndarray] = []

    def _ensure_index(self) -> None:
        if self._matrix is not None:
            return

        if CACHE_PATH.exists():
            try:
                cached = np.load(CACHE_PATH, allow_pickle=False)
                self._labels = cached["labels"].tolist()
                self._matrix = cached["matrix"]
                self._masks64 = cached["masks64"]
                self._edts64 = cached["edts64"]
                self._log_aspects = cached["log_aspects"]
                self._mask_flat_indices = [np.flatnonzero(m) for m in self._masks64]
                if len(set(self._labels)) == len(CATEGORIES):
                    return
            except Exception:
                pass

        feats: List[np.ndarray] = []
        labels: List[str] = []
        masks64: List[np.ndarray] = []
        edts64: List[np.ndarray] = []
        log_aspects: List[float] = []

        for label, tpl_img in build_template_images():
            prep = preprocess_ink(tpl_img)
            if prep is None:
                continue
            stroke, aspect = prep
            la = math.log(max(0.15, min(6.5, aspect)))

            m64 = _downsample_mask_64(stroke)
            feats.append(extract_features_from_stroke(stroke, aspect))
            labels.append(label)
            masks64.append(m64)
            edts64.append(_exact_edt_64(m64))
            log_aspects.append(la)

            if CATEGORY_ASYM.get(label, False):
                flipped_stroke = np.fliplr(stroke)
                fm64 = np.fliplr(m64)
                feats.append(extract_features_from_stroke(flipped_stroke, aspect))
                labels.append(label)
                masks64.append(fm64)
                edts64.append(_exact_edt_64(fm64))
                log_aspects.append(la)

        self._labels = labels
        self._matrix = np.vstack(feats).astype(np.float32)
        self._masks64 = np.stack(masks64, axis=0)
        self._edts64 = np.stack(edts64, axis=0).astype(np.float32)
        self._log_aspects = np.array(log_aspects, dtype=np.float32)
        self._mask_flat_indices = [np.flatnonzero(m) for m in self._masks64]

        try:
            CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
            np.savez_compressed(
                CACHE_PATH,
                labels=np.array(self._labels),
                matrix=self._matrix,
                masks64=self._masks64,
                edts64=self._edts64,
                log_aspects=self._log_aspects,
            )
        except Exception:
            pass

    def recognize(self, image_path: Path) -> Tuple[Optional[str], str, float]:
        """Return (entag, chtag, confidence). If canvas is blank, entag is None."""
        ranked = self.candidates(image_path)
        return ranked[0] if ranked else (None, "请先画一幅画哦", 0.0)

    def candidates(self, image_path: Path):
        self._ensure_index()
        assert (
            self._matrix is not None
            and self._edts64 is not None
            and self._log_aspects is not None
        )

        with Image.open(image_path) as img:
            prep = preprocess_ink(img)

        if prep is None:
            return []

        stroke, aspect = prep
        q_la = math.log(max(0.15, min(6.5, aspect)))
        q_feat = extract_features_from_stroke(stroke, aspect)
        feat_scores = self._matrix @ q_feat

        q_m64 = _downsample_mask_64(stroke)
        q_edt64_flat = _exact_edt_64(q_m64).ravel()
        q_ys, q_xs = np.nonzero(q_m64)

        if len(q_ys) > 0:
            d_q2t = self._edts64[:, q_ys, q_xs].mean(axis=1)
        else:
            d_q2t = np.full(len(self._labels), 20.0, dtype=np.float32)

        d_t2q = np.array(
            [float(q_edt64_flat[idx].mean()) if len(idx) > 0 else 20.0 for idx in self._mask_flat_indices],
            dtype=np.float32,
        )

        chamfer_sim = np.exp(-(0.5 * (d_q2t + d_t2q)) / 4.2)
        aspect_penalty = np.exp(-np.abs(q_la - self._log_aspects) * 0.36)
        combined_scores = (0.50 * feat_scores + 0.50 * chamfer_sim) * (0.82 + 0.18 * aspect_penalty)

        ranked = []
        by_cat: Dict[str, List[float]] = {}
        for lbl, sc in zip(self._labels, combined_scores.tolist()):
            by_cat.setdefault(lbl, []).append(sc)

        for lbl, sc_list in by_cat.items():
            sc_list.sort(reverse=True)
            top2 = (sc_list[0] + sc_list[1]) / 2.0 if len(sc_list) > 1 else sc_list[0]
            agg = 0.80 * sc_list[0] + 0.20 * top2
            ranked.append((lbl, CATEGORY_CN.get(lbl, lbl), float(agg)))

        return sorted(ranked, key=lambda item: item[2], reverse=True)[:3]


recognizer = OfflineSketchRecognizer()

__all__ = [
    "CATEGORIES",
    "CATEGORY_CN",
    "OfflineSketchRecognizer",
    "recognizer",
    "render_cartoon_card",
]
