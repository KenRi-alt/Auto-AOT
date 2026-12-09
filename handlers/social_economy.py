import html
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import CopyTextButton, InlineKeyboardButton, InlineKeyboardMarkup, Message
import config
from database import db

router = Router()

# Items players are allowed to trade/gift with /give
GIFTABLE_TYPES = {"consumable", "tool", "material", "shard"}

@router.message(Command("referral"))
async def cmd_referral(message: Message):
    uid = message.from_user.id
    async with db.pool.acquire() as conn:
        row = await conn.fetchrow("SELECT character_name, referral_count FROM players WHERE user_id = $1", uid)

    if not row:
        return
    ref_count = row["referral_count"] or 0
    ref_link = f"https://t.me/{config.BOT_USERNAME}?start=ref_{uid}"

    text = (
        f"📣 <b>GRAND LINE RECRUITMENT (/referral)</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"Recruit allies to set sail! When a new player joins with your link and completes character creation:\n\n"
        f"▸ <b>Your Reward (Per Recruit):</b> <code>+2,500 ฿</code> + <code>1x Beast Lure</code>\n"
        f"▸ <b>Their Welcome Gift:</b> <code>+1,500 ฿</code> + <code>2x Sea-King Meat</code>\n\n"
        f"🏆 <b>MILESTONE BONUSES</b>\n"
        f"• 5 Recruits → <code>2x Prime Bait</code>\n"
        f"• 15 Recruits → <code>1x Sacred Fruit Basket</code>\n"
        f"• 30 Recruits → <code>1x Random Mythical Shard</code>\n\n"
        f"👥 <b>Total Recruits:</b> <code>{ref_count}</code>\n"
        f"🔗 <code>{ref_link}</code>"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📋 Copy Referral Link", copy_text=CopyTextButton(text=ref_link))]
    ])
    await message.answer(text, reply_markup=kb)

@router.message(Command("give"))
async def cmd_player_give(message: Message):
    """
    Player-to-player gifting (Works in Groups by reply, or anywhere by user_id):
    /give <berries|item_id> <amount>  (when replying to someone)
    /give <user_id> <berries|item_id> <amount>
    """
    sender_id = message.from_user.id
    parts = message.text.split()

    if message.reply_to_message and message.reply_to_message.from_user and len(parts) == 3:
        target_id = message.reply_to_message.from_user.id
        what, raw_amt = parts[1].lower(), parts[2]
    elif len(parts) == 4 and parts[1].isdigit():
        target_id = int(parts[1])
        what, raw_amt = parts[2].lower(), parts[3]
    else:
        return await message.reply(
            "🤝 <b>PLAYER TRADE / GIFT (/give)</b>\n"
            "• Reply to a player: <code>/give berries 5000</code>\n"
            "• Or by ID: <code>/give 123456789 sea_meat 2</code>"
        )

    if target_id == sender_id:
        return await message.reply("❌ You can't gift yourself.")
    if not raw_amt.isdigit() or int(raw_amt) <= 0:
        return await message.reply("❌ Amount must be a positive number.")

    amount = int(raw_amt)

    async with db.pool.acquire() as conn:
        sender = await conn.fetchrow("SELECT character_name, level, berries FROM players WHERE user_id = $1", sender_id)
        target = await conn.fetchrow("SELECT character_name, is_banned FROM players WHERE user_id = $1", target_id)

        if not sender or sender["level"] < 10:
            return await message.reply("🔒 Reach <b>Level 10</b> first before using player <code>/give</code> (anti-alt protection).")
        if not target or target["is_banned"]:
            return await message.reply("❌ Target player is not registered in One Piece RPG.")

        if what in ("berries", "berry", "b"):
            if sender["berries"] < amount:
                return await message.reply(f"💰 Not enough pocket Berries! (Have: <code>{sender['berries']:,} ฿</code>)")
            tax = max(1, int(amount * 0.05))
            received = amount - tax
            async with conn.transaction():
                await conn.execute("UPDATE players SET berries = berries - $1 WHERE user_id = $2", amount, sender_id)
                await conn.execute("UPDATE players SET berries = berries + $1 WHERE user_id = $2", received, target_id)

            return await message.reply(
                f"🤝 <b>BERRY TRANSFER COMPLETE</b>\n"
                f"▸ Sent: <code>{amount:,} ฿</code> (5% Courier Tax: <code>{tax:,} ฿</code>)\n"
                f"▸ <b>{html.escape(target['character_name'])}</b> received: <code>+{received:,} ฿</code>"
            )

        # Item Transfer
        item_row = await conn.fetchrow(
            "SELECT item_type, quantity FROM inventory WHERE user_id = $1 AND item_id = $2",
            sender_id, what,
        )
        if not item_row or item_row["quantity"] < amount:
            return await message.reply(f"📦 You don't have <code>{amount}x {what}</code> in your inventory.")
        if item_row["item_type"] not in GIFTABLE_TYPES:
            return await message.reply("🚫 Equipped weapons/special relics cannot be gifted with <code>/give</code>.")

        async with conn.transaction():
            await conn.execute(
                "UPDATE inventory SET quantity = quantity - $1 WHERE user_id = $2 AND item_id = $3",
                amount, sender_id, what,
            )
            await conn.execute(
                """
                INSERT INTO inventory (user_id, item_id, item_type, quantity)
                VALUES ($1, $2, $3, $4)
                ON CONFLICT (user_id, item_id) DO UPDATE SET quantity = inventory.quantity + $4
                """,
                target_id, what, item_row["item_type"], amount,
            )

        await message.reply(
            f"📦 <b>ITEM GIFTED!</b>\n"
            f"▸ <b>{html.escape(sender['character_name'])}</b> → <b>{html.escape(target['character_name'])}</b>\n"
            f"▸ Sent: <code>{amount}x {what.replace('_', ' ').title()}</code>"
        )