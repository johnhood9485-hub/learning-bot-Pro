import discord
from discord import app_commands
from discord.ext import commands, tasks
import ai
from db import queries as q
from utils import maintenance as m
from utils.helpers import level
from config import OWNER_ID, DB_SOFT_LIMIT_MB, HISTORY_KEEP

class Admin(commands.Cog):
    """Stats and database maintenance."""
    def __init__(self, bot):
        self.bot = bot
        self.nightly.start()

    def cog_unload(self):
        self.nightly.cancel()

    @tasks.loop(hours=24)
    async def nightly(self):
        try:
            keep = HISTORY_KEEP
            if await m.db_size_mb() > DB_SOFT_LIMIT_MB:
                keep = max(5, HISTORY_KEEP // 3)
            await m.cleanup(keep)
        except Exception as e:
            print("cleanup failed:", e)

    @nightly.before_loop
    async def _wait(self):
        await self.bot.wait_until_ready()

    @app_commands.command(description="Your level, XP and usage today")
    async def stats(self, inter: discord.Interaction):
        await inter.response.defer(ephemeral=True)
        u, today = await q.user_stats(inter.user.id)
        s = await q.get_guild(inter.guild.id) if inter.guild else None
        lim = s["daily_limit"] if s else 20
        await inter.followup.send(
            f"Level {level(u['xp'])} | XP {u['xp']} | Today {today}/{lim} | {u['subject']} / {u['persona']}")

    @app_commands.command(description="Your last 5 questions")
    async def history(self, inter: discord.Interaction):
        await inter.response.defer(ephemeral=True)
        rows = await q.recent_history(inter.user.id)
        text = "\n".join(f"[{r['kind']}/{r['subject']}] {r['question'][:70]}" for r in rows) or "No history."
        await inter.followup.send(text)

    @app_commands.command(description="Owner: AI key pool status")
    async def aistatus(self, inter: discord.Interaction):
        if inter.user.id != OWNER_ID:
            return await inter.response.send_message("Owner only.", ephemeral=True)
        total, ok = ai.status()
        await inter.response.send_message(f"Gemini keys: {ok}/{total} ready (others cooling down).", ephemeral=True)

    @app_commands.command(description="Owner: database size and row counts")
    async def dbinfo(self, inter: discord.Interaction):
        if inter.user.id != OWNER_ID:
            return await inter.response.send_message("Owner only.", ephemeral=True)
        await inter.response.defer(ephemeral=True)
        counts = ", ".join(f"{t}:{n}" for t, n in await m.table_counts())
        await inter.followup.send(f"DB {await m.db_size_mb():.1f} MB / 512 MB\n{counts}")

    @app_commands.command(description="Owner: run cleanup now")
    async def cleanup(self, inter: discord.Interaction):
        if inter.user.id != OWNER_ID:
            return await inter.response.send_message("Owner only.", ephemeral=True)
        await inter.response.defer(ephemeral=True)
        await inter.followup.send(f"Cleaned: {await m.cleanup()}")

async def setup(bot):
    await bot.add_cog(Admin(bot))