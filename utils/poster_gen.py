import asyncio
from io import BytesIO
from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps
from aiogram import Bot

# Strict RAM guard on Render 512MB container (max 2 Pillow renders at once)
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
    tw = bbox[2] - bbox[0]
    x = (width - tw) // 2
    draw.text((x, y), text, font=font, fill=fill)

def _render_poster_sync(player: dict, pfp_bytes: bytes | None, crew_name: str | None) -> bytes:
    W, H = 640, 880
    is_marine = player["faction"] == "marine"

    if is_marine:
        bg_color = (22, 34, 56)       # Navy Justice Blue
        border_color = (212, 175, 55) # Gold trim
        ink = (240, 244, 248)
        sub_ink = (212, 175, 55)
    else:
        bg_color = (219, 198, 158)    # Aged Parchment
        border_color = (72, 48, 28)   # Dark Sepia Ink
        ink = (48, 30, 18)
        sub_ink = (96, 56, 32)

    img = Image.new("RGB", (W, H), bg_color)
    draw = ImageDraw.Draw(img)

    # Outer ornate frames
    draw.rectangle([16, 16, W - 16, H - 16], outline=border_color, width=6)
    draw.rectangle([28, 28, W - 28, H - 28], outline=border_color, width=2)

    f_title = load_font(FONT_SERIF, 74 if not is_marine else 52)
    f_sub = load_font(FONT_SERIF, 34)
    f_name = load_font(FONT_SERIF, 42)
    f_bounty = load_font(FONT_SANS, 38)
    f_small = load_font(FONT_SANS, 20)

    if is_marine:
        center_text(draw, "MARINE JUSTICE", 48, W, f_title, sub_ink)
        center_text(draw, "OFFICIAL FLEET DOSSIER", 118, W, f_small, ink)
    else:
        center_text(draw, "WANTED", 42, W, f_title, ink)

    # Portrait Frame (480 x 360)
    px0, py0, px1, py1 = 80, 155, W - 80, 515
    draw.rectangle([px0 - 4, py0 - 4, px1 + 4, py1 + 4], outline=border_color, width=4)

    if pfp_bytes:
        try:
            pfp = Image.open(BytesIO(pfp_bytes)).convert("RGB")
            pfp = ImageOps.fit(pfp, (px1 - px0, py1 - py0), method=Image.Resampling.LANCZOS)
            if not is_marine:
                # Warm vintage parchment blend
                pfp = ImageEnhance.Color(pfp).enhance(0.65)
                pfp = ImageEnhance.Contrast(pfp).enhance(1.12)
            img.paste(pfp, (px0, py0))
        except Exception:
            draw.rectangle([px0, py0, px1, py1], fill=(55, 65, 81))
    else:
        draw.rectangle([px0, py0, px1, py1], fill=(45, 52, 64))
        center_text(draw, f"RACE: {player['race'].upper()}", 315, W, f_sub, (210, 210, 210))

    # Below Portrait
    if is_marine:
        center_text(draw, "JUSTICE OFFICER", 538, W, f_sub, sub_ink)
    else:
        center_text(draw, "DEAD OR ALIVE", 538, W, f_sub, ink)

    full_name = f"{player['epithet']} {player['character_name']}".upper()
    if len(full_name) > 20:
        f_name = load_font(FONT_SERIF, 30)
    center_text(draw, full_name, 592, W, f_name, ink)

    if is_marine:
        val_line = f"INFAMY HUNTED: B {player['bounty']:,}"
    else:
        val_line = f"B {player['bounty']:,}-"
    center_text(draw, val_line, 665, W, f_bounty, sub_ink if is_marine else ink)

    crew_line = f"{'FLEET' if is_marine else 'CREW'}: {crew_name.upper()}" if crew_name else "NO AFFILIATION"
    center_text(draw, crew_line, 735, W, f_small, ink)

    footer_right = "WORLD GOVT" if is_marine else "MARINE"
    draw.text((48, H - 72), f"LV.{player['level']} • {player['race'].upper()}", font=f_small, fill=sub_ink)
    bbox = draw.textbbox((0, 0), footer_right, font=f_small)
    draw.text((W - 48 - (bbox[2] - bbox[0]), H - 72), footer_right, font=f_small, fill=ink)

    # Impel Down Captured Stamp!
    if player.get("jail_level", 0) > 0:
        stamp_font = load_font(FONT_SANS, 44)
        draw.rectangle([90, 300, W - 90, 380], fill=(165, 22, 22), outline=(255, 255, 255), width=4)
        center_text(draw, f"IMPEL DOWN LV.{player['jail_level']}", 316, W, stamp_font, (255, 255, 255))

    out = BytesIO()
    img.save(out, format="PNG", optimize=True)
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