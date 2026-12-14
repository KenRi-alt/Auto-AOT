import asyncio
from io import BytesIO
from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps
from aiogram import Bot
from utils.media_cache import get_media_file_id

RENDER_SEM = asyncio.Semaphore(2)
TPL_BYTES_CACHE: dict[str, bytes] = {}
FONT_SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
FONT_SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

def load_font(path: str, size: int):
    try: return ImageFont.truetype(path, size)
    except Exception: return ImageFont.load_default()

def center_text(draw: ImageDraw.ImageDraw, text: str, y: int, width: int, font, fill):
    bbox = draw.textbbox((0, 0), text, font=font)
    draw.text(((width - (bbox[2] - bbox[0])) // 2, y), text, font=font, fill=fill)

def draw_berry_symbol(draw: ImageDraw.ImageDraw, x: int, y: int, font, fill):
    draw.text((x, y), "B", font=font, fill=fill)
    bbox = draw.textbbox((x, y), "B", font=font)
    cx = (bbox[0] + bbox[2]) // 2
    draw.line([(cx - 4, bbox[1] - 4), (cx - 4, bbox[3] + 4)], fill=fill, width=3)
    draw.line([(cx + 3, bbox[1] - 4), (cx + 3, bbox[3] + 4)], fill=fill, width=3)

async def warm_poster_templates(bot: Bot):
    """Preloads wanted/marine poster templates into RAM once at startup for 0ms template reads."""
    for tpl_key in ("tpl_wanted_poster", "tpl_marine_dossier"):
        try:
            fid, _ = await get_media_file_id(bot, tpl_key)
            if fid:
                fi = await bot.get_file(fid)
                buf = BytesIO()
                await bot.download_file(fi.file_path, destination=buf)
                TPL_BYTES_CACHE[tpl_key] = buf.getvalue()
        except Exception:
            pass

def _render_poster_sync(player: dict, pfp_bytes: bytes | None, tpl_bytes: bytes | None, crew_name: str | None) -> bytes:
    W, H = 640, 900
    is_marine = player["faction"] == "marine"

    if tpl_bytes:
        base = ImageOps.fit(Image.open(BytesIO(tpl_bytes)).convert("RGB"), (W, H), method=Image.Resampling.BILINEAR)
        ink, accent = ((242, 245, 248), (212, 175, 55)) if is_marine else ((54, 34, 20), (88, 52, 28))
        px0, py0, px1, py1, has_tpl = 72, 195, W - 72, 540, True
    elif is_marine:
        base = Image.new("RGB", (W, H), (18, 30, 52))
        ink, accent = (242, 245, 248), (212, 175, 55)
        px0, py0, px1, py1, has_tpl = 76, 150, W - 76, 515, False
    else:
        base = Image.new("RGB", (W, H), (216, 192, 150))
        noise = Image.effect_noise((W, H), 16).convert("RGB")
        base = Image.blend(base, noise, 0.10)
        ink, accent = (54, 34, 20), (92, 56, 30)
        px0, py0, px1, py1, has_tpl = 76, 150, W - 76, 515, False

    draw = ImageDraw.Draw(base)
    if not has_tpl:
        b_col = accent if is_marine else (72, 46, 26)
        draw.rectangle([12, 12, W - 12, H - 12], outline=b_col, width=6)
        draw.rectangle([22, 22, W - 22, H - 22], outline=b_col, width=2)
        if is_marine:
            center_text(draw, "MARINE JUSTICE", 42, W, load_font(FONT_SERIF, 46), accent)
            center_text(draw, "OFFICIAL WORLD GOVT DOSSIER", 104, W, load_font(FONT_SANS, 17), ink)
        else:
            center_text(draw, "W A N T E D", 34, W, load_font(FONT_SERIF, 68), ink)
            draw.line([(48, 126), (W - 48, 126)], fill=b_col, width=3)

    if not has_tpl:
        draw.rectangle([px0 - 4, py0 - 4, px1 + 4, py1 + 4], outline=accent, width=4)
    if pfp_bytes:
        try:
            pfp = ImageOps.fit(Image.open(BytesIO(pfp_bytes)).convert("RGB"), (px1 - px0, py1 - py0), method=Image.Resampling.BILINEAR)
            if not is_marine:
                pfp = ImageEnhance.Color(pfp).enhance(0.72)
            base.paste(pfp, (px0, py0))
        except Exception:
            draw.rectangle([px0, py0, px1, py1], fill=(55, 65, 81))
    else:
        draw.rectangle([px0, py0, px1, py1], fill=(52, 58, 68))
        center_text(draw, player["race"].upper(), (py0 + py1) // 2 - 18, W, load_font(FONT_SERIF, 32), (220, 220, 220))

    f_dead, f_name, f_bounty = load_font(FONT_SERIF, 30), load_font(FONT_SERIF, 46), load_font(FONT_SANS, 38)
    if not has_tpl:
        center_text(draw, "JUSTICE OFFICER" if is_marine else "D E A D   O R   A L I V E", 542, W, f_dead, accent if is_marine else ink)

    char_name = player["character_name"].upper()
    if len(char_name) > 14: f_name = load_font(FONT_SERIF, 34)
    center_text(draw, char_name, 598 if not has_tpl else 618, W, f_name, ink)

    bounty_str, by = f"{player['bounty']:,} -", (674 if not has_tpl else 694)
    if is_marine:
        center_text(draw, f"INFAMY CLEARED: {player['bounty']:,}", by, W, load_font(FONT_SANS, 26), accent)
    else:
        bbox = draw.textbbox((0, 0), bounty_str, font=f_bounty)
        start_x = (W - ((bbox[2] - bbox[0]) + 46)) // 2
        draw_berry_symbol(draw, start_x, by, f_bounty, ink)
        draw.text((start_x + 42, by), bounty_str, font=f_bounty, fill=ink)

    if crew_name:
        center_text(draw, f"{'FLEET' if is_marine else 'CREW'}: {crew_name.upper()}", by + 66, W, load_font(FONT_SANS, 18), accent)

    if not has_tpl:
        f_micro, f_marine = load_font(FONT_SANS, 10), load_font(FONT_SERIF, 26)
        draw.text((44, H - 76), "KONO SAKUHIN HA FICTION DETHUNODE", font=f_micro, fill=accent)
        draw.text((44, H - 62), "JITSUZAISURU JINBUTSU DANTAI SONOTA NO", font=f_micro, fill=accent)
        draw.text((44, H - 48), "SOSHIKI TO DOITSU NO MEISHOU GA GEKICHU.", font=f_micro, fill=accent)
        stamp = "WORLD GOVT" if is_marine else "MARINE"
        sb = draw.textbbox((0, 0), stamp, font=f_marine)
        draw.text((W - 44 - (sb[2] - sb[0]), H - 76), stamp, font=f_marine, fill=ink)

    if player.get("jail_level", 0) > 0:
        draw.rectangle([76, 300, W - 76, 376], fill=(165, 22, 22), outline=(255, 255, 255), width=4)
        center_text(draw, f"IMPEL DOWN LV.{player['jail_level']}", 316, W, load_font(FONT_SANS, 40), (255, 255, 255))

    out = BytesIO()
    base.save(out, format="JPEG", quality=88)  # 5x faster than PNG optimize=True!
    return out.getvalue()

async def generate_poster_bytes(bot: Bot, player: dict, crew_name: str | None = None) -> bytes:
    pfp_bytes = None
    try:
        photos = await bot.get_user_profile_photos(player["user_id"], limit=1)
        if photos.total_count > 0:
            fi = await bot.get_file(photos.photos[0][-1].file_id)
            buf = BytesIO()
            await bot.download_file(fi.file_path, destination=buf)
            pfp_bytes = buf.getvalue()
    except Exception:
        pass

    tpl_key = "tpl_marine_dossier" if player["faction"] == "marine" else "tpl_wanted_poster"
    tpl_bytes = TPL_BYTES_CACHE.get(tpl_key)
    if not tpl_bytes:
        try:
            fid, _ = await get_media_file_id(bot, tpl_key)
            if fid:
                fi = await bot.get_file(fid)
                buf = BytesIO()
                await bot.download_file(fi.file_path, destination=buf)
                tpl_bytes = buf.getvalue()
                TPL_BYTES_CACHE[tpl_key] = tpl_bytes
        except Exception:
            pass

    async with RENDER_SEM:
        return await asyncio.to_thread(_render_poster_sync, player, pfp_bytes, tpl_bytes, crew_name)