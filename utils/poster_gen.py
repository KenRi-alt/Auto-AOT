import asyncio
from io import BytesIO
from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps
from aiogram import Bot

RENDER_SEM = asyncio.Semaphore(2)
FONT_SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
FONT_SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

def load_font(path: str, size: int):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()

def center_text(draw: ImageDraw.ImageDraw, text: str, y: int, width: int, font, fill):
    bbox = draw.textbbox((0, 0), text, font=font)
    x = (width - (bbox[2] - bbox[0])) // 2
    draw.text((x, y), text, font=font, fill=fill)

def draw_berry_symbol(draw: ImageDraw.ImageDraw, x: int, y: int, font, fill):
    draw.text((x, y), "B", font=font, fill=fill)
    bbox = draw.textbbox((x, y), "B", font=font)
    cx = (bbox[0] + bbox[2]) // 2
    draw.line([(cx - 4, bbox[1] - 4), (cx - 4, bbox[3] + 4)], fill=fill, width=3)
    draw.line([(cx + 3, bbox[1] - 4), (cx + 3, bbox[3] + 4)], fill=fill, width=3)

def draw_scroll_flourish(draw: ImageDraw.ImageDraw, x: int, y_top: int, y_bot: int, color, flip: bool = False):
    """Draws authentic One Piece side-scroll curls instead of curly braces."""
    mid_y = (y_top + y_bot) // 2
    r = 16
    dir_x = -1 if flip else 1
    draw.arc([x - r, y_top, x + r, y_top + 2 * r], start=180 if not flip else 0, end=360 if not flip else 180, fill=color, width=5)
    draw.line([(x + dir_x * 4, y_top + r), (x - dir_x * 4, mid_y - 10)], fill=color, width=5)
    draw.ellipse([x - 5, mid_y - 5, x + 5, mid_y + 5], fill=color)
    draw.line([(x - dir_x * 4, mid_y + 10), (x + dir_x * 4, y_bot - r)], fill=color, width=5)
    draw.arc([x - r, y_bot - 2 * r, x + r, y_bot], start=0 if not flip else 180, end=180 if not flip else 360, fill=color, width=5)

def _render_poster_sync(player: dict, pfp_bytes: bytes | None, crew_name: str | None) -> bytes:
    W, H = 640, 900
    is_marine = player["faction"] == "marine"

    if is_marine:
        base = Image.new("RGB", (W, H), (20, 32, 54))
        border_col = (212, 175, 55)
        ink = (242, 245, 248)
        accent = (212, 175, 55)
    else:
        base = Image.new("RGB", (W, H), (222, 200, 160))
        noise = Image.effect_noise((W, H), 16).convert("RGB")
        base = Image.blend(base, noise, 0.09)
        border_col = (68, 44, 24)
        ink = (52, 32, 18)
        accent = (88, 52, 28)

    draw = ImageDraw.Draw(base)
    draw.rectangle([14, 14, W - 14, H - 14], outline=border_col, width=5)
    draw.rectangle([24, 24, W - 24, H - 24], outline=border_col, width=2)

    f_wanted = load_font(FONT_SERIF, 84 if not is_marine else 46)
    f_dead = load_font(FONT_SERIF, 34)
    f_name = load_font(FONT_SERIF, 48)
    f_bounty = load_font(FONT_SANS, 38)
    f_micro = load_font(FONT_SANS, 10)
    f_marine = load_font(FONT_SERIF, 28)

    if is_marine:
        center_text(draw, "MARINE JUSTICE", 42, W, f_wanted, accent)
        center_text(draw, "WORLD GOVERNMENT OFFICIAL DOSSIER", 104, W, load_font(FONT_SANS, 17), ink)
    else:
        center_text(draw, "WANTED", 32, W, f_wanted, ink)
        draw.line([(48, 128), (W - 48, 128)], fill=border_col, width=3)

    # Portrait Box
    px0, py0, px1, py1 = 76, 148, W - 76, 515
    draw.rectangle([px0 - 5, py0 - 5, px1 + 5, py1 + 5], outline=border_col, width=5)

    if pfp_bytes:
        try:
            pfp = Image.open(BytesIO(pfp_bytes)).convert("RGB")
            pfp = ImageOps.fit(pfp, (px1 - px0, py1 - py0), method=Image.Resampling.LANCZOS)
            if not is_marine:
                pfp = ImageEnhance.Color(pfp).enhance(0.72)
                pfp = ImageEnhance.Contrast(pfp).enhance(1.10)
            base.paste(pfp, (px0, py0))
        except Exception:
            draw.rectangle([px0, py0, px1, py1], fill=(55, 65, 81))
    else:
        draw.rectangle([px0, py0, px1, py1], fill=(52, 58, 68))
        center_text(draw, player["race"].upper(), 310, W, f_dead, (220, 220, 220))

    # Ornate S-scroll flourishes (Zero code brackets!)
    if not is_marine:
        draw_scroll_flourish(draw, 54, 540, 725, accent, flip=False)
        draw_scroll_flourish(draw, W - 54, 540, 725, accent, flip=True)

    center_text(draw, "JUSTICE OFFICER" if is_marine else "DEAD OR ALIVE", 542, W, f_dead, accent if is_marine else ink)

    char_name = player["character_name"].upper()
    if len(char_name) > 15:
        f_name = load_font(FONT_SERIF, 34)
    center_text(draw, char_name, 598, W, f_name, ink)

    bounty_str = f"{player['bounty']:,} -"
    if is_marine:
        center_text(draw, f"INFAMY CLEARED: {player['bounty']:,}", 675, W, load_font(FONT_SANS, 28), accent)
    else:
        bbox = draw.textbbox((0, 0), bounty_str, font=f_bounty)
        num_w = bbox[2] - bbox[0]
        start_x = (W - (num_w + 46)) // 2
        draw_berry_symbol(draw, start_x, 672, f_bounty, ink)
        draw.text((start_x + 42, 672), bounty_str, font=f_bounty, fill=ink)

    if crew_name:
        affil = f"{'FLEET' if is_marine else 'CREW'}: {crew_name.upper()}"
        center_text(draw, affil, 742, W, load_font(FONT_SANS, 19), accent)

    # Fine print strictly left-bounded (never overlaps MARINE stamp!)
    draw.text((46, H - 78), "KONO SAKUHIN HA FICTION DETHUNODE", font=f_micro, fill=accent)
    draw.text((46, H - 64), "JITSUZAISURU JINBUTSU DANTAI SONOTA NO", font=f_micro, fill=accent)
    draw.text((46, H - 50), "SOSHIKI TO DOITSU NO MEISHOU GA GEKICHU.", font=f_micro, fill=accent)

    stamp = "WORLD GOVT" if is_marine else "MARINE"
    sbbox = draw.textbbox((0, 0), stamp, font=f_marine)
    draw.text((W - 46 - (sbbox[2] - sbbox[0]), H - 78), stamp, font=f_marine, fill=ink)

    if player.get("jail_level", 0) > 0:
        f_jail = load_font(FONT_SANS, 42)
        draw.rectangle([76, 300, W - 76, 376], fill=(165, 22, 22), outline=(255, 255, 255), width=4)
        center_text(draw, f"IMPEL DOWN LV.{player['jail_level']}", 316, W, f_jail, (255, 255, 255))

    out = BytesIO()
    base.save(out, format="PNG", optimize=True)
    return out.getvalue()

async def generate_poster_bytes(bot: Bot, player: dict, crew_name: str | None = None) -> bytes:
    pfp_bytes = None
    try:
        photos = await bot.get_user_profile_photos(player["user_id"], limit=1)
        if photos.total_count > 0:
            file_info = await bot.get_file(photos.photos[0][-1].file_id)
            buf = BytesIO()
            await bot.download_file(file_info.file_path, destination=buf)
            pfp_bytes = buf.getvalue()
    except Exception:
        pfp_bytes = None

    async with RENDER_SEM:
        return await asyncio.to_thread(_render_poster_sync, player, pfp_bytes, crew_name)