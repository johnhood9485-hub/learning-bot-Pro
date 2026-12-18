"""Emoji pack installer. Drop your own 128x128 PNGs (max 256 KB) into emoji_pack/ to extend it."""
import pathlib
import discord
from discord import app_commands
from discord.ext import commands
from config import BOT_NAME

PACK = pathlib.Path(__file__).resolve().parent.parent / "emoji_pack"

def pack_files():
    return sorted(PACK.glob("*.png"))

async def install_pack(g: discord.Guild):
    """Upload missing pack emojis. Returns (added, already_there, error_or_None)."""
    have = {e.name for e in g.emojis}
    free = max(0, g.emoji_limit - sum(1 for e in g.emojis if not e.animated))
    added, there = [], 0
    for f in pack_files():
        if f.stem in have:
            there += 1
            continue
        if free <= 0:
            return added, there, "no free emoji slots"
        data = f.read_bytes()
        if len(data) > 256_000:
            continue
        try:
            added.append(await g.create_custom_emoji(name=f.stem, image=data, reason=f"{BOT_NAME} emoji pack"))
        except discord.Forbidden:
            return added, there, "I need the Create Expressions permission"
        except discord.HTTPException as e:
            return added, there, f"Discord refused: {str(e.text)[:80]}"
        free -= 1
    return added, there, None


class Emojis(commands.Cog):
    emojis = app_commands.Group(
        name="emojis", description="Study emoji pack", guild_only=True,
        default_permissions=discord.Permissions(manage_emojis_and_stickers=True))

    @emojis.command(description="Install the study emoji pack")
    async def install(self, inter: discord.Interaction):
        await inter.response.defer(ephemeral=True, thinking=True)
        added, there, err = await install_pack(inter.guild)
        text = f"Added {len(added)}, already installed {there}."
        if added:
            text += "\n" + " ".join(str(e) for e in added)
        if err:
            text += f"\n⚠️ Stopped: {err}"
        await inter.followup.send(text)

    @emojis.command(description="Show the pack emojis installed here")
    async def list(self, inter: discord.Interaction):
        names = {f.stem for f in pack_files()}
        mine = [e for e in inter.guild.emojis if e.name in names]
        text = " ".join(f"{e} `:{e.name}:`" for e in mine) or "Nothing installed. Use /emojis install."
        await inter.response.send_message(text, ephemeral=True)

    @emojis.command(description="Remove the pack emojis")
    async def remove(self, inter: discord.Interaction):
        await inter.response.defer(ephemeral=True, thinking=True)
        names = {f.stem for f in pack_files()}
        n = 0
        for e in list(inter.guild.emojis):
            if e.name in names:
                try:
                    await e.delete(reason=f"{BOT_NAME} emoji pack removal")
                    n += 1
                except discord.HTTPException:
                    break
        await inter.followup.send(f"Removed {n} emojis.")

async def setup(bot):
    await bot.add_cog(Emojis())