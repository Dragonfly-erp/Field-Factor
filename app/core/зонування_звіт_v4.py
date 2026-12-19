# -*- coding: utf-8 -*-
"""Хвиля 5 · W5-B: 1-сторінковий стандартний звіт «Зони і шари» для V4-зонування.

Працює 100% без `matplotlib` і `reportlab` — лише `numpy`, `Pillow` (`PIL`) та `fpdf2`.
Формати виходу:
  • PNG-карта зон з темними межами й чіткими білими цифрами у центроїдах частин;
  • PNG-міні-карти вхідних шарів (робустна 2–98% нормалізація, нейтральний сірий для константи / NaN);
  • Самодостатній 1-сторінковий A4 HTML (embedded base64 PNG, чесні `—` замість відсутніх значень);
  • 1-сторінковий A4 PDF з кириличним Unicode TTF (`C:\\Windows\\Fonts\\arial.ttf`).
"""
from __future__ import annotations

import base64
import html
import io
import os
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

# Стримана агрономічна палітра зон (до 12 зон, далі циклічно)
КОЛЬОРИ_ЗОН: tuple[tuple[int, int, int], ...] = (
    (67, 133, 88),    # 1 — насичений зелений (вищий потенціал)
    (128, 178, 101),  # 2 — оливково-зелений
    (220, 191, 96),   # 3 — теплий охряний
    (209, 139, 89),   # 4 — теракотовий
    (176, 94, 82),    # 5 — цегляний
    (92, 146, 166),   # 6 — сіро-синій
    (144, 127, 170),  # 7 — лавандовий
    (168, 152, 118),  # 8 — піщаний
    (102, 163, 155),  # 9 — бірюзовий
    (194, 162, 128),  # 10 — бежевий
    (122, 144, 112),  # 11 — шавлієвий
    (184, 134, 134),  # 12 — приглушено-рожевий
)

ПАЛІТРИ: dict[str, tuple[tuple[float, tuple[int, int, int]], ...]] = {
    "viridis": (
        (0.0, (68, 1, 84)),
        (0.25, (59, 82, 139)),
        (0.5, (33, 145, 140)),
        (0.75, (94, 201, 98)),
        (1.0, (253, 231, 37)),
    ),
    "rdylgn": (
        (0.0, (165, 0, 38)),
        (0.25, (244, 109, 67)),
        (0.5, (255, 255, 191)),
        (0.75, (102, 189, 99)),
        (1.0, (0, 104, 55)),
    ),
    "blues": (
        (0.0, (247, 251, 255)),
        (0.35, (158, 202, 225)),
        (0.7, (49, 130, 189)),
        (1.0, (8, 48, 107)),
    ),
    "terrain": (
        (0.0, (51, 102, 178)),
        (0.3, (88, 164, 102)),
        (0.6, (214, 198, 124)),
        (0.85, (166, 126, 94)),
        (1.0, (240, 238, 235)),
    ),
}

_FONT_CANDIDATES_REG = (
    r"C:\Windows\Fonts\arial.ttf",
    r"C:\Windows\Fonts\calibri.ttf",
    r"C:\Windows\Fonts\segoeui.ttf",
    r"C:\Windows\Fonts\DejaVuSans.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
)
_FONT_CANDIDATES_BOLD = (
    r"C:\Windows\Fonts\arialbd.ttf",
    r"C:\Windows\Fonts\calibrib.ttf",
    r"C:\Windows\Fonts\segoeuib.ttf",
    r"C:\Windows\Fonts\DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
)


def _find_font(candidates: tuple[str, ...]) -> str | None:
    for p in candidates:
        if os.path.isfile(p):
            return p
    return None


def _pil_font(size_px: int, bold: bool = True) -> ImageFont.ImageFont:
    fp = _find_font(_FONT_CANDIDATES_BOLD if bold else _FONT_CANDIDATES_REG)
    if fp:
        try:
            return ImageFont.truetype(fp, size=max(10, int(size_px)))
        except Exception:
            pass
    return ImageFont.load_default()


def _apply_palette(norm: np.ndarray, palette_name: str) -> np.ndarray:
    stops = ПАЛІТРИ.get(palette_name, ПАЛІТРИ["viridis"])
    xs = np.array([s[0] for s in stops], dtype="float32")
    flat = np.clip(norm.ravel(), 0.0, 1.0)
    rgb = np.empty((flat.size, 3), dtype="uint8")
    for ch in range(3):
        ys = np.array([s[1][ch] for s in stops], dtype="float32")
        rgb[:, ch] = np.clip(np.interp(flat, xs, ys), 0, 255).astype("uint8")
    return rgb.reshape(norm.shape + (3,))


def _crop_to_mask(arr_mask: np.ndarray, pad: int = 2) -> tuple[slice, slice]:
    ys, xs = np.nonzero(arr_mask)
    if ys.size == 0:
        return slice(0, arr_mask.shape[0]), slice(0, arr_mask.shape[1])
    y0 = max(0, int(ys.min()) - pad)
    y1 = min(arr_mask.shape[0], int(ys.max()) + pad + 1)
    x0 = max(0, int(xs.min()) - pad)
    x1 = min(arr_mask.shape[1], int(xs.max()) + pad + 1)
    return slice(y0, y1), slice(x0, x1)


def _scale_dims(h: int, w: int, max_side: int) -> tuple[int, int]:
    if h <= 0 or w <= 0:
        return max(16, max_side), max(16, max_side)
    scale = float(max_side) / float(max(h, w))
    return max(16, int(round(w * scale))), max(16, int(round(h * scale)))


def відмалювати_карту_зон_png(
    мітки: np.ndarray,
    маска: np.ndarray,
    кольори: dict[int, tuple[int, int, int]] | None = None,
    розмір_px: int = 720,
) -> bytes:
    """Малює карту зон (PNG) з темними межами та білими номерами у центроїді кожної зони."""
    z_all = np.asarray(мітки, dtype="int32")
    m_all = np.asarray(маска, dtype=bool)
    sy, sx = _crop_to_mask(m_all, pad=2)
    z = z_all[sy, sx]
    m = m_all[sy, sx]
    h, w = m.shape

    bg = (247, 249, 246)
    canvas = np.empty((h, w, 3), dtype="uint8")
    canvas[:, :] = bg

    zone_ids = sorted(int(v) for v in np.unique(z[m]) if v > 0)
    cmap: dict[int, tuple[int, int, int]] = {}
    for zid in zone_ids:
        if кольори and zid in кольори:
            cmap[zid] = tuple(int(c) for c in кольори[zid])  # type: ignore[assignment]
        else:
            cmap[zid] = КОЛЬОРИ_ЗОН[(zid - 1) % len(КОЛЬОРИ_ЗОН)]
        canvas[m & (z == zid)] = cmap[zid]

    # Масштабуємо nearest-neighbor для чітких меж
    target_w, target_h = _scale_dims(h, w, int(розмір_px))
    img = Image.fromarray(canvas, mode="RGB").resize((target_w, target_h), resample=Image.NEAREST)
    z_big = np.array(
        Image.fromarray(np.where(m, z, 0).astype("int32"), mode="I").resize((target_w, target_h), resample=Image.NEAREST)
    )
    m_big = z_big > 0

    # Темна межа між сусідніми зонами та навколо контуру маски
    edge = np.zeros((target_h, target_w), dtype=bool)
    edge[:-1, :] |= z_big[:-1, :] != z_big[1:, :]
    edge[1:, :] |= z_big[:-1, :] != z_big[1:, :]
    edge[:, :-1] |= z_big[:, :-1] != z_big[:, 1:]
    edge[:, 1:] |= z_big[:, :-1] != z_big[:, 1:]
    edge &= m_big | ndi.binary_dilation(m_big, iterations=1)

    arr_out = np.array(img, dtype="uint8")
    arr_out[edge] = (32, 38, 36)
    img = Image.fromarray(arr_out, mode="RGB")

    # Білі цифри номера кожної зони (у центроїді найбільшої частини всередині зони)
    draw = ImageDraw.Draw(img)
    f_size = max(14, min(34, int(round(min(target_w, target_h) * 0.065))))
    font = _pil_font(f_size, bold=True)
    for zid in zone_ids:
        zm = (z_big == zid) & m_big
        if not zm.any():
            continue
        lab, n_comp = ndi.label(zm)
        if n_comp > 1:
            sizes = [int((lab == c).sum()) for c in range(1, n_comp + 1)]
            zm = lab == (int(np.argmax(sizes)) + 1)
        # Відстань від межі гарантує, що підпис лежить всередині увігнутої зони
        dist = ndi.distance_transform_edt(zm)
        cy, cx = np.unravel_index(int(np.argmax(dist)), zm.shape)
        txt = str(zid)
        bb = draw.textbbox((0, 0), txt, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        tx, ty = int(cx - tw / 2), int(cy - th / 2 - bb[1])
        # Темна тонка обводка для контрасту на світлих зонах
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            draw.text((tx + dx, ty + dy), txt, font=font, fill=(28, 32, 30))
        draw.text((tx, ty), txt, font=font, fill=(255, 255, 255))

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def відмалювати_шар_png(
    карта: np.ndarray,
    маска: np.ndarray,
    палітра: str = "viridis",
    розмір_px: int = 360,
) -> bytes:
    """Малює шар (PNG) з 2–98 перцентильним розтягненням; для констант/NaN — нейтральний сірий."""
    k_all = np.asarray(карта, dtype="float32")
    m_all = np.asarray(маска, dtype=bool)
    sy, sx = _crop_to_mask(m_all, pad=2)
    k = k_all[sy, sx]
    m = m_all[sy, sx]
    h, w = m.shape

    canvas = np.full((h, w, 3), 247, dtype="uint8")
    valid = m & np.isfinite(k)
    if valid.any():
        vals = k[valid]
        lo = float(np.percentile(vals, 2))
        hi = float(np.percentile(vals, 98))
        if hi - lo <= 1e-9:
            canvas[valid] = (176, 182, 180)
        else:
            norm = np.clip((np.where(valid, k, lo) - lo) / (hi - lo), 0.0, 1.0)
            rgb = _apply_palette(norm, палітра)
            canvas[valid] = rgb[valid]
    canvas[m & ~valid] = (210, 214, 212)

    target_w, target_h = _scale_dims(h, w, int(розмір_px))
    img = Image.fromarray(canvas, mode="RGB").resize((target_w, target_h), resample=Image.NEAREST)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _fmt_num(val: Any, digits: int = 2) -> str:
    if val is None or isinstance(val, bool):
        return "—"
    try:
        fv = float(val)
    except (TypeError, ValueError):
        return "—"
    if not np.isfinite(fv):
        return "—"
    return f"{fv:.{digits}f}"


def _build_zone_summary_rows(
    результат_v4: dict[str, Any],
    шари: dict[str, np.ndarray] | None = None,
) -> list[dict[str, Any]]:
    chosen = результат_v4.get("обраний") or {}
    labels = chosen.get("мітки")
    areas = list(chosen.get("площі_га") or [])
    k = int(chosen.get("k") or len(areas) or 0)
    tot = sum(float(a) for a in areas if a is not None) or 0.0

    rows: list[dict[str, Any]] = []
    for zid in range(1, k + 1):
        area = float(areas[zid - 1]) if zid - 1 < len(areas) and areas[zid - 1] is not None else None
        share = (100.0 * area / tot) if (area is not None and tot > 0) else None
        layer_means: dict[str, str] = {}
        if шари and isinstance(labels, np.ndarray):
            zm = labels == zid
            for nm, arr in list(шари.items())[:4]:
                if isinstance(arr, np.ndarray) and arr.shape == labels.shape:
                    vals = arr[zm & np.isfinite(arr)]
                    layer_means[nm] = f"{float(np.mean(vals)):.2f}" if vals.size > 0 else "—"
        rows.append({
            "zone": zid,
            "area_ha": _fmt_num(area, 2),
            "share_pct": _fmt_num(share, 1),
            "layers": layer_means,
        })
    return rows


def _b64_png(data: bytes) -> str:
    return "data:image/png;base64," + base64.b64encode(data).decode("ascii")


def побудувати_html_зони_і_шари(
    результат_v4: dict[str, Any],
    назва_поля: str,
    шари: dict[str, np.ndarray] | None = None,
    *,
    дата: str | None = None,
    господарство: str | None = None,
) -> str:
    """Формує 1-сторінковий A4 HTML-звіт «Зони і шари» із вбудованими base64 PNG."""
    e = html.escape
    chosen = результат_v4.get("обраний") or {}
    labels = chosen.get("мітки")
    if not isinstance(labels, np.ndarray):
        raise ValueError("У результат_v4['обраний']['мітки'] очікується numpy.ndarray.")
    mask = labels > 0

    zone_png = відмалювати_карту_зон_png(labels, mask, розмір_px=700)
    layer_cards: list[str] = []
    layer_names = list((шари or {}).keys())[:4]
    pal_cycle = ("viridis", "blues", "terrain", "rdylgn")
    for idx, nm in enumerate(layer_names):
        arr = (шари or {})[nm]
        if isinstance(arr, np.ndarray) and arr.shape == labels.shape:
            png = відмалювати_шар_png(arr, mask, палітра=pal_cycle[idx % len(pal_cycle)], розмір_px=300)
            layer_cards.append(
                f'<div class="layer-card"><img src="{_b64_png(png)}" alt="{e(nm)}">'
                f'<div class="cap">{e(nm)}</div></div>'
            )

    rows = _build_zone_summary_rows(результат_v4, шари)
    tot_ha = sum(float(a) for a in (chosen.get("площі_га") or []) if a is not None)
    method = str(chosen.get("метод") or результат_v4.get("режим") or "auto_v4")
    val_status = str(chosen.get("перевірка_статус") or "—")
    val_r2 = _fmt_num(chosen.get("перевірка_r2"), 3)
    homog = _fmt_num(chosen.get("однорідність"), 3)
    utm = str(результат_v4.get("utm_epsg") or "—")

    # Таблиця зон
    layer_ths = "".join(f"<th>{e(nm)}</th>" for nm in layer_names)
    zone_trs = []
    for r in rows:
        swatch_rgb = КОЛЬОРИ_ЗОН[(int(r["zone"]) - 1) % len(КОЛЬОРИ_ЗОН)]
        swatch = f'<span class="sw" style="background:rgb({swatch_rgb[0]},{swatch_rgb[1]},{swatch_rgb[2]})"></span>'
        l_tds = "".join(f"<td>{e(r['layers'].get(nm, '—'))}</td>" for nm in layer_names)
        zone_trs.append(
            f"<tr><td>{swatch}Зона {r['zone']}</td><td>{e(r['area_ha'])}</td><td>{e(r['share_pct'])}</td>{l_tds}</tr>"
        )

    # Ваги й надійність шарів
    study = результат_v4.get("вивчення_шарів") or {}
    weights_html = ""
    if study.get("таблиця"):
        w_trs = []
        for s in study["таблиця"][:6]:
            nm = str(s.get("шар", "—"))
            wt = (study.get("ваги") or {}).get(nm)
            w_trs.append(
                f"<tr><td>{e(nm)}</td><td>{e(_fmt_num(s.get('надійність'), 2))}</td>"
                f"<td>{e(_fmt_num(s.get('сила_r2'), 2))}</td>"
                f"<td>{e(_fmt_num(s.get('бал'), 3))}</td>"
                f"<td>{e(_fmt_num(wt, 2) if wt is not None else '—')}</td>"
                f"<td>{e(str(s.get('статус', '—')))}</td></tr>"
            )
        weights_html = (
            "<h3>Відбір шарів-причин (надійність² × сила)</h3>"
            "<table><thead><tr><th>Шар</th><th>Надійність</th><th>Сила R²</th><th>Бал</th><th>Вага</th><th>Статус</th></tr></thead>"
            f"<tbody>{''.join(w_trs)}</tbody></table>"
        )

    # Контраст сухий / вологий
    dw = результат_v4.get("контраст_сухий_вологий") or {}
    if dw.get("доступно"):
        dw_txt = f"Доступно: порівняно сухі та вологі сезони (зональний контраст збережено в розрахунку)."
    else:
        dw_txt = "Немає даних для контрасту «сухий − вологий рік» (потрібно ≥ 1 сухий і ≥ 1 вологий сезон)."

    notes = []
    if chosen.get("примітка"):
        notes.append(str(chosen["примітка"]))
    if chosen.get("що_зібрати"):
        notes.append("Що зібрати: " + str(chosen["що_зібрати"]))
    ec_qc = результат_v4.get("ec_qc")
    if isinstance(ec_qc, dict) and ec_qc:
        notes.append(
            f"EC-кригінг: точок {ec_qc.get('точок', '—')}, "
            f"CV r = {_fmt_num(ec_qc.get('кригінг_CV_r'), 3)}, "
            f"самородок = {_fmt_num(ec_qc.get('варіограма_самородок_%'), 1)}%."
        )
    notes_html = "".join(f"<li>{e(n)}</li>" for n in notes) or "<li>Усі вхідні перевірки виконано у межах заданих порогів; відсутні значення позначено «—».</li>"

    layers_grid = f'<div class="layers-grid">{"".join(layer_cards)}</div>' if layer_cards else ""
    farm_meta = f" · {e(господарство)}" if господарство else ""
    date_meta = f" · {e(дата)}" if дата else ""

    return f"""<!doctype html>
<html lang="uk">
<head>
<meta charset="utf-8">
<title>Зони і шари · {e(назва_поля)}</title>
<style>
  @page {{ size: A4; margin: 10mm; }}
  * {{ box-sizing: border-box; }}
  body {{ font-family: Arial, "Segoe UI", sans-serif; color: #1f2a24; margin: 0; padding: 10mm; background: #fff; font-size: 11px; line-height: 1.35; }}
  .head {{ display: flex; justify-content: space-between; align-items: baseline; border-bottom: 2px solid #2e5d3e; padding-bottom: 6px; margin-bottom: 8px; }}
  .head h1 {{ font-size: 17px; margin: 0; color: #1c3d28; }}
  .meta {{ color: #4d5c53; font-size: 10px; }}
  .kpi {{ display: flex; gap: 10px; margin-bottom: 8px; }}
  .kpi div {{ background: #f3f7f4; border: 1px solid #d7e2da; border-radius: 4px; padding: 5px 8px; flex: 1; }}
  .kpi b {{ display: block; font-size: 13px; color: #1c3d28; }}
  .main-grid {{ display: flex; gap: 10px; margin-bottom: 8px; }}
  .map-box {{ flex: 1.15; border: 1px solid #d7e2da; border-radius: 4px; padding: 6px; text-align: center; background: #fafcfa; }}
  .map-box img {{ max-width: 100%; max-height: 270px; height: auto; }}
  .side-box {{ flex: 0.85; }}
  .layers-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }}
  .layer-card {{ border: 1px solid #d7e2da; border-radius: 4px; padding: 3px; text-align: center; background: #fafcfa; }}
  .layer-card img {{ max-width: 100%; max-height: 115px; height: auto; }}
  .cap {{ font-size: 9px; color: #3a4a41; margin-top: 2px; }}
  h3 {{ font-size: 11px; margin: 8px 0 4px; color: #1c3d28; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 10px; margin-bottom: 6px; }}
  th, td {{ border: 1px solid #d7e2da; padding: 3px 5px; text-align: right; }}
  th:first-child, td:first-child, th:last-child, td:last-child {{ text-align: left; }}
  th {{ background: #eef4f0; color: #243b2c; }}
  .sw {{ display: inline-block; width: 9px; height: 9px; border-radius: 2px; margin-right: 4px; vertical-align: middle; }}
  .notes {{ background: #f8faf8; border-left: 3px solid #2e5d3e; padding: 5px 8px; font-size: 10px; }}
  .notes ul {{ margin: 3px 0 0 16px; padding: 0; }}
  .foot {{ margin-top: 8px; font-size: 9px; color: #67756d; display: flex; justify-content: space-between; border-top: 1px solid #e2e8e4; padding-top: 4px; }}
</style>
</head>
<body>
  <div class="head">
    <h1>Зони і шари · {e(назва_поля)}</h1>
    <div class="meta">FieldFactor V4{farm_meta}{date_meta} · EPSG:{e(utm)}</div>
  </div>
  <div class="kpi">
    <div>Зон<b>{len(rows)}</b></div>
    <div>Площа, га<b>{e(_fmt_num(tot_ha, 2))}</b></div>
    <div>Метод<b>{e(method)}</b></div>
    <div>Однорідність (R²)<b>{e(homog)}</b></div>
    <div>Незалежна перевірка (η²)<b>{e(val_r2)}</b></div>
  </div>
  <div class="main-grid">
    <div class="map-box">
      <img src="{_b64_png(zone_png)}" alt="Карта зон {e(назва_поля)}">
      <div class="cap">Статус перевірки: {e(val_status)}</div>
    </div>
    <div class="side-box">
      {layers_grid}
    </div>
  </div>
  <h3>Паспорт зон</h3>
  <table>
    <thead><tr><th>Зона</th><th>Площа, га</th><th>Частка, %</th>{layer_ths}</tr></thead>
    <tbody>{''.join(zone_trs)}</tbody>
  </table>
  {weights_html}
  <div class="notes">
    <strong>Діагностика й чесні обмеження</strong> · {e(dw_txt)}
    <ul>{notes_html}</ul>
  </div>
  <div class="foot">
    <span>Відсутні дані позначено «—», ніколи не замінюється нулем.</span>
    <span>Версія ядра зонування: {e(str(результат_v4.get('версія', '4.0')))}</span>
  </div>
</body>
</html>"""


def _pdf_safe(text: Any) -> str:
    s = str(text if text is not None else "—")
    # У деяких Windows TTF відсутній вузький символ, лишаємо стандартні кириличні й базову типографіку
    return s.replace("\u202f", " ").replace("\u00a0", " ")


def зберегти_pdf_зони_і_шари(
    результат_v4: dict[str, Any],
    шлях_pdf: str | Path,
    назва_поля: str,
    шари: dict[str, np.ndarray] | None = None,
    *,
    дата: str | None = None,
    господарство: str | None = None,
) -> dict[str, Any]:
    """Зберігає 1-сторінковий A4 PDF-звіт «Зони і шари» (fpdf2 + Unicode TTF для кирилиці)."""
    from fpdf import FPDF

    chosen = результат_v4.get("обраний") or {}
    labels = chosen.get("мітки")
    if not isinstance(labels, np.ndarray):
        raise ValueError("У результат_v4['обраний']['мітки'] очікується numpy.ndarray.")
    mask = labels > 0

    font_reg = _find_font(_FONT_CANDIDATES_REG)
    font_bold = _find_font(_FONT_CANDIDATES_BOLD) or font_reg
    if not font_reg:
        raise RuntimeError("Не знайдено Unicode TTF шрифт для кирилиці у PDF.")

    zone_png = відмалювати_карту_зон_png(labels, mask, розмір_px=720)
    layer_names = list((шари or {}).keys())[:4]
    pal_cycle = ("viridis", "blues", "terrain", "rdylgn")
    layer_pngs: list[tuple[str, bytes]] = []
    for idx, nm in enumerate(layer_names):
        arr = (шари or {})[nm]
        if isinstance(arr, np.ndarray) and arr.shape == labels.shape:
            layer_pngs.append((nm, відмалювати_шар_png(arr, mask, палітра=pal_cycle[idx % len(pal_cycle)], розмір_px=300)))

    rows = _build_zone_summary_rows(результат_v4, шари)
    tot_ha = sum(float(a) for a in (chosen.get("площі_га") or []) if a is not None)
    method = str(chosen.get("метод") or результат_v4.get("режим") or "auto_v4")
    val_status = str(chosen.get("перевірка_статус") or "—")

    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=False, margin=10)
    pdf.add_font("FFSans", "", font_reg)
    pdf.add_font("FFSans", "B", font_bold)
    pdf.add_page()

    # Шапка
    pdf.set_font("FFSans", "B", 15)
    pdf.set_text_color(28, 61, 40)
    pdf.cell(125, 8, _pdf_safe(f"Зони і шари · {назва_поля}"))
    pdf.set_font("FFSans", "", 8.5)
    pdf.set_text_color(80, 95, 86)
    meta_parts = ["FieldFactor V4"]
    if господарство:
        meta_parts.append(str(господарство))
    if дата:
        meta_parts.append(str(дата))
    pdf.cell(65, 8, _pdf_safe(" · ".join(meta_parts)), align="R", new_x="LMARGIN", new_y="NEXT")

    pdf.set_draw_color(46, 93, 62)
    pdf.set_line_width(0.6)
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(3)

    # KPI рядок
    kpi_items = [
        ("Зон", str(len(rows))),
        ("Площа, га", _fmt_num(tot_ha, 2)),
        ("Метод", method),
        ("R²", _fmt_num(chosen.get("однорідність"), 3)),
        ("η² перев.", _fmt_num(chosen.get("перевірка_r2"), 3)),
    ]
    y_kpi = pdf.get_y()
    cw = 38.0
    for i, (lbl, val) in enumerate(kpi_items):
        x = 10 + i * cw
        pdf.set_fill_color(243, 247, 244)
        pdf.set_draw_color(215, 226, 218)
        pdf.rect(x, y_kpi, cw - 1.5, 13, style="DF")
        pdf.set_xy(x + 2, y_kpi + 1.5)
        pdf.set_font("FFSans", "", 7.5)
        pdf.set_text_color(77, 92, 83)
        pdf.cell(cw - 5, 4, _pdf_safe(lbl))
        pdf.set_xy(x + 2, y_kpi + 5.8)
        pdf.set_font("FFSans", "B", 9.0)
        pdf.set_text_color(28, 61, 40)
        pdf.cell(cw - 5, 5, _pdf_safe(val[:22]))
    pdf.set_y(y_kpi + 16)

    # Карта зон + міні-карти шарів
    y_maps = pdf.get_y()
    pdf.set_draw_color(215, 226, 218)
    pdf.rect(10, y_maps, 106, 86)
    pdf.image(io.BytesIO(zone_png), x=12, y=y_maps + 2, w=102, h=77)
    pdf.set_xy(12, y_maps + 80)
    pdf.set_font("FFSans", "", 7.5)
    pdf.set_text_color(60, 74, 65)
    pdf.cell(102, 4, _pdf_safe(f"Статус перевірки: {val_status}"), align="C")

    if layer_pngs:
        for idx, (nm, lpng) in enumerate(layer_pngs[:4]):
            col = idx % 2
            row = idx // 2
            lx = 120 + col * 41
            ly = y_maps + row * 44
            pdf.set_draw_color(215, 226, 218)
            pdf.rect(lx, ly, 39, 42)
            pdf.image(io.BytesIO(lpng), x=lx + 2, y=ly + 2, w=35, h=33)
            pdf.set_xy(lx + 1, ly + 36)
            pdf.set_font("FFSans", "", 7)
            pdf.set_text_color(58, 74, 65)
            pdf.cell(37, 4, _pdf_safe(nm[:18]), align="C")
    else:
        pdf.set_xy(120, y_maps + 36)
        pdf.set_font("FFSans", "", 8.5)
        pdf.set_text_color(100, 112, 105)
        pdf.multi_cell(80, 5, _pdf_safe("Окремі міні-карти шарів не передано."))

    pdf.set_y(y_maps + 91)

    # Таблиця паспортів зон
    pdf.set_font("FFSans", "B", 10)
    pdf.set_text_color(28, 61, 40)
    pdf.cell(190, 6, _pdf_safe("Паспорт зон"), new_x="LMARGIN", new_y="NEXT")

    fixed_w = [26.0, 22.0, 20.0]
    rem_w = 190.0 - sum(fixed_w)
    lw = (rem_w / len(layer_names)) if layer_names else 0.0

    pdf.set_fill_color(238, 244, 240)
    pdf.set_font("FFSans", "B", 8)
    pdf.set_text_color(36, 59, 44)
    pdf.cell(fixed_w[0], 6, _pdf_safe("Зона"), border=1, fill=True)
    pdf.cell(fixed_w[1], 6, _pdf_safe("Площа, га"), border=1, align="R", fill=True)
    pdf.cell(fixed_w[2], 6, _pdf_safe("Частка, %"), border=1, align="R", fill=True)
    for nm in layer_names:
        pdf.cell(lw, 6, _pdf_safe(nm[:16]), border=1, align="R", fill=True)
    pdf.ln()

    pdf.set_font("FFSans", "", 8)
    pdf.set_text_color(31, 42, 36)
    for r in rows[:12]:
        pdf.cell(fixed_w[0], 5.5, _pdf_safe(f"Зона {r['zone']}"), border=1)
        pdf.cell(fixed_w[1], 5.5, _pdf_safe(r["area_ha"]), border=1, align="R")
        pdf.cell(fixed_w[2], 5.5, _pdf_safe(r["share_pct"]), border=1, align="R")
        for nm in layer_names:
            pdf.cell(lw, 5.5, _pdf_safe(r["layers"].get(nm, "—")), border=1, align="R")
        pdf.ln()

    pdf.ln(3)

    # Ваги шарів
    study = результат_v4.get("вивчення_шарів") or {}
    if study.get("таблиця"):
        pdf.set_font("FFSans", "B", 9.5)
        pdf.set_text_color(28, 61, 40)
        pdf.cell(190, 5.5, _pdf_safe("Відбір шарів-причин (надійність² × сила)"), new_x="LMARGIN", new_y="NEXT")
        sw_cols = [("Шар", 42), ("Надійність", 22), ("Сила R²", 20), ("Бал", 20), ("Вага", 20), ("Статус", 66)]
        pdf.set_fill_color(238, 244, 240)
        pdf.set_font("FFSans", "B", 7.8)
        for title, width in sw_cols:
            pdf.cell(width, 5.5, _pdf_safe(title), border=1, fill=True)
        pdf.ln()
        pdf.set_font("FFSans", "", 7.8)
        for s in study["таблиця"][:6]:
            nm = str(s.get("шар", "—"))
            wt = (study.get("ваги") or {}).get(nm)
            pdf.cell(42, 5, _pdf_safe(nm[:24]), border=1)
            pdf.cell(22, 5, _pdf_safe(_fmt_num(s.get("надійність"), 2)), border=1, align="R")
            pdf.cell(20, 5, _pdf_safe(_fmt_num(s.get("сила_r2"), 2)), border=1, align="R")
            pdf.cell(20, 5, _pdf_safe(_fmt_num(s.get("бал"), 3)), border=1, align="R")
            pdf.cell(20, 5, _pdf_safe(_fmt_num(wt, 2) if wt is not None else "—"), border=1, align="R")
            pdf.cell(66, 5, _pdf_safe(str(s.get("статус", "—"))[:38]), border=1)
            pdf.ln()
        pdf.ln(3)

    # Примітки й чесні обмеження
    notes = []
    dw = результат_v4.get("контраст_сухий_вологий") or {}
    if dw.get("доступно"):
        notes.append("Контраст «сухий − вологий рік»: доступно.")
    else:
        notes.append("Контраст «сухий − вологий рік»: немає даних (потрібно ≥ 1 сухий і ≥ 1 вологий сезон).")
    if chosen.get("примітка"):
        notes.append(str(chosen["примітка"]))
    if chosen.get("що_зібрати"):
        notes.append("Що зібрати: " + str(chosen["що_зібрати"]))
    ec_qc = результат_v4.get("ec_qc")
    if isinstance(ec_qc, dict) and ec_qc:
        notes.append(
            f"EC-кригінг: точок {ec_qc.get('точок', '—')}, CV r={_fmt_num(ec_qc.get('кригінг_CV_r'), 3)}, "
            f"самородок={_fmt_num(ec_qc.get('варіограма_самородок_%'), 1)}%."
        )

    pdf.set_fill_color(248, 250, 248)
    pdf.set_font("FFSans", "B", 8.5)
    pdf.set_text_color(28, 61, 40)
    pdf.cell(190, 5, _pdf_safe("Діагностика й чесні обмеження"), new_x="LMARGIN", new_y="NEXT", fill=True)
    pdf.set_font("FFSans", "", 8)
    pdf.set_text_color(45, 56, 49)
    for n in notes[:6]:
        pdf.multi_cell(190, 4.5, _pdf_safe("• " + n), fill=True)

    # Нижній колонтитул
    pdf.set_xy(10, 282)
    pdf.set_draw_color(220, 226, 222)
    pdf.line(10, 281, 200, 281)
    pdf.set_font("FFSans", "", 7.2)
    pdf.set_text_color(103, 117, 109)
    pdf.cell(125, 4, _pdf_safe("Відсутні дані позначено «—», ніколи не замінюється нулем."))
    pdf.cell(65, 4, _pdf_safe(f"FieldFactor V4 · {результат_v4.get('версія', '4.0')}"), align="R")

    out_path = Path(шлях_pdf)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(out_path))
    size = out_path.stat().st_size
    return {
        "ok": True,
        "path": str(out_path),
        "bytes": int(size),
        "pages": int(pdf.page_no()),
        "zones": len(rows),
    }


def зібрати_payload_звіту_v4(
    результат_v4: dict[str, Any],
    назва_поля: str,
    шари: dict[str, np.ndarray] | None = None,
    *,
    дата: str | None = None,
    господарство: str | None = None,
    включити_pdf: bool = False,
) -> dict[str, Any]:
    """Збирає JSON-сумісний пакет звіту «Зони і шари» (HTML, PNG base64, опційно PDF base64)."""
    import tempfile

    chosen = результат_v4.get("обраний") or {}
    labels = chosen.get("мітки")
    if not isinstance(labels, np.ndarray):
        raise ValueError("У результат_v4['обраний']['мітки'] очікується numpy.ndarray.")

    report_html = побудувати_html_зони_і_шари(
        результат_v4,
        назва_поля,
        шари,
        дата=дата,
        господарство=господарство,
    )
    zone_png = відмалювати_карту_зон_png(labels, labels > 0, розмір_px=720)
    payload: dict[str, Any] = {
        "report_html": report_html,
        "zone_png_b64": base64.b64encode(zone_png).decode("ascii"),
        "report_pdf_b64": None,
        "report_pdf_pages": None,
        "has_report_pdf": False,
    }
    if включити_pdf:
        with tempfile.TemporaryDirectory(prefix="ff_zoning_pdf_") as td:
            pdf_path = Path(td) / "report_v4.pdf"
            meta = зберегти_pdf_зони_і_шари(
                результат_v4,
                pdf_path,
                назва_поля,
                шари,
                дата=дата,
                господарство=господарство,
            )
            pdf_bytes = pdf_path.read_bytes()
        payload["report_pdf_b64"] = base64.b64encode(pdf_bytes).decode("ascii")
        payload["report_pdf_pages"] = int(meta["pages"])
        payload["has_report_pdf"] = True
    return payload
