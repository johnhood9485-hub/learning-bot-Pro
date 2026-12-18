import discord
from discord import app_commands
from discord.ext import commands
import ai, config
from db import pool, queries as q
from gadgets.panel import RegisterView, ReviewView

class Autoset(commands.Bot):
    async def setup_hook(self):
        await pool.init()
        self.add_view(RegisterView())     # keeps old panel buttons working after restart
        self.add_view(ReviewView())
        for ext in ("gadgets.setup", "gadgets.emojis", "gadgets.learning", "gadgets.admin"):
            await self.load_extension(ext)
        await self.tree.sync()

    async def close(self):
        await ai.close()
        await pool.close()
        await super().close()

intents = discord.Intents.none()
intents.guilds = True                      # no privileged intents needed
bot = Autoset(command_prefix="!", intents=intents, allowed_mentions=discord.AllowedMentions.none())

@bot.event
async def on_ready():
    print(f"{config.BOT_NAME} ready as {bot.user} | AI keys: {len(config.GEMINI_KEYS)}")

@bot.event
async def on_guild_remove(guild):
    await q.delete_guild(guild.id)         # keep the database clean

@bot.tree.error
async def on_error(inter: discord.Interaction, err: app_commands.AppCommandError):
    if isinstance(err, app_commands.CommandOnCooldown):
        msg = f"Slow down! Try again in {err.retry_after:.0f}s."
    elif isinstance(err, app_commands.MissingPermissions):
        msg = "You don't have permission for that."
    else:
        print("command error:", repr(err))
        msg = "Something went wrong."
    if inter.response.is_done():
        await inter.followup.send(msg, ephemeral=True)
    else:
        await inter.response.send_message(msg, ephemeral=True)

bot.run(config.DISCORD_TOKEN)