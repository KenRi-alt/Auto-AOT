import html
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
from game.abil_fruits import format_fruit_ledger
from game.characters import RACES
from game.fruits import DEVIL_FRUITS
from game.haki import HAKI_BRANCHES
from game.pets import PETS
from game.weapons import WEAPONS
from utils.ui_helpers import btn, smart_edit

router = Router()
PER_PAGE = 6

def info_hub_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [btn("🍇 Devil Fruits", callback_data="info:list:fruit:0"), btn("🗡️ Weapons", callback_data="info:list:weapon:0")],
        [btn("⚡ Haki Arts", callback_data="info:list:haki:0"), btn("🧬 Races", callback_data="info:list:race:0")],
        [btn("🐾 Companions", callback_data="info:list:pet:0")],
    ])

def format_weapon_card(wid: str) -> str:
    w = WEAPONS[wid]
    bb = "✅ Eligible at Lv.80+ (500 Kills)" if w.get("black_blade_eligible") else ("🖤 Permanent Kokuto" if "Kokuto" in w["grade"] else "❌ Ineligible")
    seastone = "\n(i) <b>Kairoseki Tip:</b> Pierces Logia immunity & suppresses DF 1 round." if w["seastone"] else ""
    curse = "\n(i) <b>Cursed Hunger:</b> Drains 12% Energy per swing (or 12% HP if empty)." if w.get("curse") else ""
    return (
        f"🗡️ <b>{w['name'].upper()}</b>\n"
        f"<blockquote><i>{w['desc']}</i></blockquote>\n"
        f"▸ Shape: <b>{w['shape']}</b> • Grade: <b>{w['grade']}</b>\n"
        f"▸ ATK: <code>+{w['atk_bonus']}</code> • Max Durability: <code>{w['durability_max']}</code>\n"
        f"▸ Black Blade: {bb}\n\n"
        f"⚔️ <b>Art — {w['skill_name']}</b> (<code>{w['skill_mult']}x</code> • <code>{w['energy_cost']} ⚡</code>)"
        f"{seastone}{curse}"
    )

def format_haki_card(hid: str) -> str:
    h = HAKI_BRANCHES[hid]
    t_lines = "\n".join(f"({t}) <b>Lv.{h['req_lv'][t]}+</b> [<code>{h['cost'][t]:,} ฿</code>]: {desc}" for t, desc in h["tiers"].items())
    extra = "\n\n<blockquote>👑 <i>Fruitless Path grants 100% Conqueror's Unlock & 25% Haki Discount.</i></blockquote>" if hid == "conqueror" else ""
    return f"{h['emoji']} <b>{h['name'].upper()}</b>\n▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁\n{t_lines}{extra}"

def format_race_card(rid: str) -> str:
    r = RACES[rid]
    b = " • ".join(f"{k.replace('_stat','').upper()} {'+' if v>=0 else ''}{v}" for k, v in r["stat_bonus"].items() if v != 0)
    return (
        f"{r['emoji']} <b>{r['name'].upper()}</b> — <i>{r['title']}</i>\n"
        f"<blockquote expandable>{r['lore']}</blockquote>\n"
        f"▸ <b>Passive:</b> {r['passive']}\n"
        f"▸ <b>Bonuses:</b> <code>{b}</code>"
    )

def format_pet_card(pid: str) -> str:
    p = PETS[pid]
    buffs = "\n".join(f"• {k.replace('_',' ').title()}: <code>{v}</code>" for k, v in p["base_buffs"].items())
    return (
        f"🐾 <b>{p['name'].upper()}</b> [{p['rarity']}]\n"
        f"<blockquote><i>{p['desc']}</i></blockquote>\n"
        f"▸ Catch Base: <code>{int(p['catch_rate']*100)}%</code>\n{buffs}"
    )

def search_category_key(cat: str, query: str) -> str | None:
    clean = query.lower().replace("fruit", "").replace("no mi", "").strip()
    q_slug = clean.replace(" ", "_").replace("-", "_")
    sources = {"fruit": DEVIL_FRUITS, "weapon": WEAPONS, "haki": HAKI_BRANCHES, "race": RACES, "pet": PETS}
    data = sources.get(cat, {})
    if q_slug in data:
        return q_slug
    for k, v in data.items():
        haystack = f"{k} {v['name']} {v.get('alias', '')} {v.get('shape', '')}".lower().replace("-", " ")
        if clean and (clean in haystack or q_slug in haystack):
            return k
    return None

def list_page_kb(cat: str, page: int) -> tuple[str, InlineKeyboardMarkup]:
    sources = {"fruit": DEVIL_FRUITS, "weapon": WEAPONS, "haki": HAKI_BRANCHES, "race": RACES, "pet": PETS}
    items = list(sources[cat].items())
    total_pages = max(1, (len(items) + PER_PAGE - 1) // PER_PAGE)
    page = max(0, min(page, total_pages - 1))
    chunk = items[page * PER_PAGE : (page + 1) * PER_PAGE]
    rows = [[btn(v["name"][:20], callback_data=f"info:view:{cat}:{k}") for k, v in chunk[i:i+2]] for i in range(0, len(chunk), 2)]
    nav = []
    if page > 0:
        nav.append(btn("◀️ Prev", callback_data=f"info:list:{cat}:{page-1}"))
    nav.append(btn("📚 Categories", callback_data="info:hub"))
    if page < total_pages - 1:
        nav.append(btn("Next ▶️", callback_data=f"info:list:{cat}:{page+1}"))
    rows.append(nav)
    return f"📚 <b>GRAND LINE ARCHIVE — {cat.upper()}S</b> ({page+1}/{total_pages})", InlineKeyboardMarkup(inline_keyboard=rows)

@router.message(Command("info"))
async def cmd_info(message: Message):
    parts = message.text.split(maxsplit=2)
    if len(parts) == 1:
        return await message.answer(
            "📚 <b>GRAND LINE ENCYCLOPEDIA</b>\n"
            "<blockquote><i>Inspect any Devil Fruit, Named Blade, Haki Art, Race, or Companion before obtaining it.</i></blockquote>\n"
            "▸ <code>/info fruit ice</code> • <code>/info weapon enma</code> • <code>/info haki</code>",
            reply_markup=info_hub_kb(),
        )

    cat_alias = {
        "fruit": "fruit", "fruits": "fruit",
        "weapon": "weapon", "sword": "weapon", "swords": "weapon", "weapons": "weapon",
        "haki": "haki", "race": "race", "races": "race", "pet": "pet", "pets": "pet",
    }
    cat = cat_alias.get(parts[1].lower())
    if not cat:
        return await message.reply("Categories: <code>fruit, weapon, haki, race, pet</code>")

    if len(parts) == 2:
        text, kb = list_page_kb(cat, 0)
        return await message.answer(text, reply_markup=kb)

    match_key = search_category_key(cat, parts[2])
    if not match_key:
        return await message.reply(f"❌ No {cat} matching <code>{html.escape(parts[2])}</code>.")

    kb = InlineKeyboardMarkup(inline_keyboard=[[btn(f"🔙 All {cat.title()}s", callback_data=f"info:list:{cat}:0")]])
    text = (
        format_fruit_ledger(match_key, 5) if cat == "fruit"
        else format_weapon_card(match_key) if cat == "weapon"
        else format_haki_card(match_key) if cat == "haki"
        else format_race_card(match_key) if cat == "race"
        else format_pet_card(match_key)
    )
    await message.answer(text, reply_markup=kb)

@router.callback_query(F.data == "info:hub")
async def cb_info_hub(callback: CallbackQuery):
    await smart_edit(callback, "📚 <b>GRAND LINE ENCYCLOPEDIA</b>\nSelect a category:", reply_markup=info_hub_kb())
    await callback.answer()

@router.callback_query(F.data.startswith("info:list:"))
async def cb_info_list(callback: CallbackQuery):
    _, _, cat, page_s = callback.data.split(":")
    text, kb = list_page_kb(cat, int(page_s))
    await smart_edit(callback, text, reply_markup=kb)
    await callback.answer()

@router.callback_query(F.data.startswith("info:view:"))
async def cb_info_view(callback: CallbackQuery):
    _, _, cat, key = callback.data.split(":")
    kb = InlineKeyboardMarkup(inline_keyboard=[[btn(f"🔙 Back to {cat.title()}s", callback_data=f"info:list:{cat}:0")]])
    text = (
        format_fruit_ledger(key, 5) if cat == "fruit"
        else format_weapon_card(key) if cat == "weapon"
        else format_haki_card(key) if cat == "haki"
        else format_race_card(key) if cat == "race"
        else format_pet_card(key)
    )
    await smart_edit(callback, text, reply_markup=kb)
    await callback.answer()