import asyncio
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont

MAP_SEM = asyncio.Semaphore(2)
FONT_SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"

def _load_f(path, size):
    try: return ImageFont.truetype(path, size)
    except Exception: return ImageFont.load_default()

def _render_crew_map_sync(crew_name: str, ship_lv: int, cur_region: str, unlocked: set[str]) -> bytes:
    W, H = 780, 480
    img = Image.new("RGB", (W, H), (18, 36, 62))
    draw = ImageDraw.Draw(img)

    # Nautical latitude / longitude grid
    for x in range(60, W, 90):
        draw.line([(x, 0), (x, H)], fill=(28, 52, 86), width=1)
    for y in range(60, H, 80):
        draw.line([(0, y), (W, y)], fill=(28, 52, 86), width=1)

    # Ornate map border + Red Line divider
    draw.rectangle([10, 10, W - 10, H - 10], outline=(188, 152, 90), width=4)
    draw.line([(390, 65), (390, H - 30)], fill=(155, 52, 46), width=8)  # Red Line!

    f_hdr = _load_f(FONT_SERIF, 24)
    f_lbl = _load_f(FONT_SANS, 13)
    f_sm = _load_f(FONT_SANS, 11)

    draw.text((28, 20), f"NAUTICAL CHART — {crew_name.upper()} (SHIP LV.{ship_lv})", font=f_hdr, fill=(235, 210, 145))
    draw.text((348, H - 28), "RED LINE", font=f_sm, fill=(225, 110, 100))

    nodes = [
        ("east_blue", "East Blue", 90, 165, False),
        ("paradise", "Paradise I", 205, 255, False),
        ("little_garden", "Little Garden*", 210, 135, True),
        ("paradise_2", "Water 7 / Sabaody", 320, 325, False),
        ("new_world", "New World I", 465, 250, False),
        ("zou_eleph", "Zou*", 525, 130, True),
        ("new_world_2", "Wano / Egghead", 605, 315, False),
        ("final_sea", "Laugh Tale", 705, 195, False),
    ]
    links = [(0, 1), (1, 2), (1, 3), (3, 4), (4, 5), (4, 6), (6, 7)]
    for a, b_idx in links:
        draw.line([(nodes[a][2], nodes[a][3]), (nodes[b_idx][2], nodes[b_idx][3])], fill=(115, 150, 185), width=2)

    for key, label, x, y, is_secret in nodes:
        if is_secret:
            ok = ship_lv >= 2
            col = (240, 190, 60) if ok else (90, 100, 115)
        elif key == cur_region:
            col = (60, 215, 120)
        elif key in unlocked:
            col = (95, 180, 250)
        else:
            col = (120, 75, 75)

        draw.ellipse([x - 11, y - 11, x + 11, y + 11], fill=col, outline=(255, 255, 255), width=2)
        draw.text((x - 36, y + 16), label, font=f_lbl, fill=(235, 240, 245))

    draw.text((24, H - 30), "*Gold Nodes = Secret Islands unlocked by Crew Ship Lv.2+ | Green = Current Sea", font=f_sm, fill=(180, 195, 215))

    buf = BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()

async def generate_crew_map_bytes(crew_name: str, ship_lv: int, cur_region: str, unlocked: set[str]) -> bytes:
    async with MAP_SEM:
        return await asyncio.to_thread(_render_crew_map_sync, crew_name, ship_lv, cur_region, unlocked)