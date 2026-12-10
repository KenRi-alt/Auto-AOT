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
        [btn("🐾 Grind Pets", callback_data="info:list:pet:0")],
    ])

def format_weapon_card(wid: str) -> str:
    w = WEAPONS[wid]
    bb = "✅ Eligible at Lv.80+" if w.get("black_blade_eligible") else ("🖤 Already Black Blade" if "Kokuto" in w["grade"] else "❌ Not Eligible")
    seastone = "\n💠 <b>SEASTONE:</b> Bypasses Logia intangibility & seals DF briefly!" if w["seastone"] else ""
    curse = "\n🩸 <b>CURSE:</b> Drains 12% Energy/strike (or 12% HP if Energy empty)!" if w.get("curse") else ""
    return (
        f"┏━━ 🗡️ <b>{w['name'].upper()}</b> ━━┓\n"
        f"◈ <b>Grade:</b> {w['grade']}\n"
        f"◈ <b>Base ATK:</b> <code>+{w['atk_bonus']}</code>  |  <b>Black Blade:</b> {bb}\n\n"
        f"▸ <b>SIGNATURE ART: {w['skill_name']}</b>\n"
        f"• Multiplier: <code>{w['skill_mult']}x</code>  |  Energy: <code>{w['energy_cost']} ⚡</code>  |  Posture: <code>{w['posture_dmg']}</code>"
        f"{seastone}{curse}\n\n"
        f"<i>{w['desc']}</i>\n"
        f"┗━━━━━━━━━━━━━━━━━━━━━━┛"
    )

def format_haki_card(hid: str) -> str:
    h = HAKI_BRANCHES[hid]
    t_lines = "\n".join(f"• <b>Tier {t}</b> (Lv.{h['req_lv'][t]}+ • <code>{h['cost'][t]:,} ฿</code>): {desc}" for t, desc in h["tiers"].items())
    extra = "\n👑 <i>Fruitless Path gets 100% Conqueror's Unlock + 25% Discount!</i>" if hid == "conqueror" else ""
    return (
        f"┏━━ {h['emoji']} <b>{h['name'].upper()}</b> ━━┓\n"
        f"{t_lines}{extra}\n"
        f"┗━━━━━━━━━━━━━━━━━━━━━━┛"
    )

def format_race_card(rid: str) -> str:
    r = RACES[rid]
    b = " • ".join(f"{k.replace('_stat','').upper()} {'+' if v>=0 else ''}{v}" for k, v in r["stat_bonus"].items() if v != 0)
    return (
        f"┏━━ {r['emoji']} <b>RACE: {r['name'].upper()}</b> ━━┓\n"
        f"◈ <i>{r['title']}</i>\n\n"
        f"▸ <b>PASSIVE:</b> {r['passive']}\n"
        f"▸ <b>BONUSES:</b> <code>{b}</code>\n"
        f"<blockquote expandable>{r['lore']}</blockquote>\n"
        f"┗━━━━━━━━━━━━━━━━━━━━━━┛"
    )

def format_pet_card(pid: str) -> str:
    p = PETS[pid]
    buffs = "\n".join(f"• {k.replace('_',' ').title()}: <code>{v}</code>" for k, v in p["base_buffs"].items())
    return (
        f"┏━━ 🐾 <b>{p['name'].upper()}</b> [{p['rarity']}] ━━┓\n"
        f"◈ <b>Bait Required:</b> <code>{p['bait_required'].replace('_',' ').title()}</code> (Catch: <code>{int(p['catch_rate']*100)}%</code>)\n"
        f"▸ <b>GRIND BUFFS (Zero Battle Impact)</b>\n{buffs}\n\n"
        f"<i>{p['desc']}</i>\n"
        f"┗━━━━━━━━━━━━━━━━━━━━━━┛"
    )

def search_category_key(cat: str, query: str) -> str | None:
    q = query.lower().replace(" ", "_").replace("-", "_")
    sources = {"fruit": DEVIL_FRUITS, "weapon": WEAPONS, "haki": HAKI_BRANCHES, "race": RACES, "pet": PETS}
    data = sources.get(cat, {})
    if q in data:
        return q
    for k, v in data.items():
        if q in k or q in v["name"].lower().replace(" ", "_"):
            return k
    return None

def list_page_kb(cat: str, page: int) -> tuple[str, InlineKeyboardMarkup]:
    sources = {"fruit": DEVIL_FRUITS, "weapon": WEAPONS, "haki": HAKI_BRANCHES, "race": RACES, "pet": PETS}
    items = list(sources[cat].items())
    total_pages = max(1, (len(items) + PER_PAGE - 1) // PER_PAGE)
    page = max(0, min(page, total_pages - 1))
    chunk = items[page * PER_PAGE : (page + 1) * PER_PAGE]

    rows = []
    for i in range(0, len(chunk), 2):
        row = [btn(v["name"][:20], callback_data=f"info:view:{cat}:{k}") for k, v in chunk[i:i+2]]
        rows.append(row)

    nav = []
    if page > 0:
        nav.append(btn("◀️ Prev", callback_data=f"info:list:{cat}:{page-1}"))
    nav.append(btn("📚 Categories", callback_data="info:hub"))
    if page < total_pages - 1:
        nav.append(btn("Next ▶️", callback_data=f"info:list:{cat}:{page+1}"))
    rows.append(nav)

    text = f"📚 <b>ENCYCLOPEDIA — {cat.upper()}S</b> (Page {page+1}/{total_pages})\n<i>Tap any entry to inspect full mechanics:</i>"
    return text, InlineKeyboardMarkup(inline_keyboard=rows)

@router.message(Command("info"))
async def cmd_info(message: Message):
    parts = message.text.split(maxsplit=2)
    if len(parts) == 1:
        return await message.answer(
            "📚 <b>GRAND LINE ENCYCLOPEDIA (/info)</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━\n"
            "Inspect any Devil Fruit, Named Weapon, Haki, Race, or Pet even before owning it!\n"
            "• <i>Direct search:</i> <code>/info fruit ope</code> • <code>/info weapon enma</code> • <code>/info haki conqueror</code>",
            reply_markup=info_hub_kb(),
        )

    cat_raw = parts[1].lower()
    cat_alias = {"fruit": "fruit", "fruits": "fruit", "weapon": "weapon", "sword": "weapon", "weapons": "weapon", "haki": "haki", "race": "race", "races": "race", "pet": "pet", "pets": "pet"}
    cat = cat_alias.get(cat_raw)
    if not cat:
        return await message.reply("Categories: <code>fruit, weapon, haki, race, pet</code>\nExample: <code>/info fruit ope</code>")

    if len(parts) == 2:
        text, kb = list_page_kb(cat, 0)
        return await message.answer(text, reply_markup=kb)

    match_key = search_category_key(cat, parts[2])
    if not match_key:
        return await message.reply(f"❌ No {cat} matching <code>{parts[2]}</code> found.")

    kb = InlineKeyboardMarkup(inline_keyboard=[[btn(f"🔙 All {cat.title()}s", callback_data=f"info:list:{cat}:0")]])
    if cat == "fruit":
        return await message.answer(format_fruit_ledger(match_key, 5), reply_markup=kb)
    if cat == "weapon":
        return await message.answer(format_weapon_card(match_key), reply_markup=kb)
    if cat == "haki":
        return await message.answer(format_haki_card(match_key), reply_markup=kb)
    if cat == "race":
        return await message.answer(format_race_card(match_key), reply_markup=kb)
    return await message.answer(format_pet_card(match_key), reply_markup=kb)

@router.callback_query(F.data == "info:hub")
async def cb_info_hub(callback: CallbackQuery):
    await smart_edit(callback, "📚 <b>GRAND LINE ENCYCLOPEDIA</b>\nSelect a category to browse:", reply_markup=info_hub_kb())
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
    if cat == "fruit":
        text = format_fruit_ledger(key, 5)
    elif cat == "weapon":
        text = format_weapon_card(key)
    elif cat == "haki":
        text = format_haki_card(key)
    elif cat == "race":
        text = format_race_card(key)
    else:
        text = format_pet_card(key)
    await smart_edit(callback, text, reply_markup=kb)
    await callback.answer()