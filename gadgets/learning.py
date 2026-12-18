import discord
from discord import app_commands
from discord.ext import commands
import ai
from db import queries as q
from utils.helpers import split, fetch_image

SUB = [app_commands.Choice(name=k, value=k) for k in ai.SUBJECTS]
PER = [app_commands.Choice(name=k, value=k) for k in ai.PERSONAS]

class Learning(commands.Cog):
    """Teaching commands, only for registered members."""

    async def run(self, inter, kind, subject, text, attachment=None, shown=None):
        await inter.response.defer(thinking=True)
        charged = False
        m = inter.user
        try:
            if not inter.guild:
                raise ValueError("Please use me inside a server.")
            s = await q.get_guild(inter.guild.id)
            if not s:
                raise ValueError("This server isn't set up yet. Admin: run /setup.")
            ids = {s["student_role"], s["teacher_role"], s["mod_role"]}
            if not (m.guild_permissions.manage_guild or any(r.id in ids for r in m.roles)):
                raise ValueError("Please register first in the register channel.")
            img = await fetch_image(attachment) if attachment else None
            if await q.use_quota(m.id, s["daily_limit"]) is None:
                raise ValueError(f"Daily limit of {s['daily_limit']} reached. Try again tomorrow!")
            charged = True
            user = await q.get_user(m.id)
            subject = subject or user["subject"]
            out, tokens = await ai.ask(subject, user["persona"], text, img)
            await q.save_history(m.id, kind, subject, shown or text, out, tokens)
        except ValueError as e:
            if charged:
                await q.refund_quota(m.id)
            return await inter.followup.send(str(e))
        except Exception as e:
            print("learning error:", repr(e))
            if charged:
                await q.refund_quota(m.id)
            return await inter.followup.send("The AI is busy right now. Please try again in a minute.")
        for part in split(out):
            await inter.followup.send(part)

    @app_commands.command(description="Ask a question")
    @app_commands.choices(subject=SUB)
    @app_commands.checks.cooldown(1, 10.0)
    async def ask(self, inter: discord.Interaction, question: str, subject: str = None):
        await self.run(inter, "ask", subject, question)

    @app_commands.command(description="Solve the problem in a photo")
    @app_commands.choices(subject=SUB)
    @app_commands.checks.cooldown(1, 15.0)
    async def solve(self, inter: discord.Interaction, image: discord.Attachment, subject: str = None):
        await self.run(inter, "solve", subject, "Read the problem in this image and solve it.", image, "[image]")

    @app_commands.command(description="Formula sheet for a topic")
    @app_commands.choices(subject=SUB)
    @app_commands.checks.cooldown(1, 10.0)
    async def formula(self, inter: discord.Interaction, topic: str, subject: str = None):
        await self.run(inter, "formula", subject, f"List the key formulas for: {topic}. One line each, explain symbols.")

    @app_commands.command(description="Short theory explanation")
    @app_commands.choices(subject=SUB)
    @app_commands.checks.cooldown(1, 10.0)
    async def theory(self, inter: discord.Interaction, topic: str, subject: str = None):
        await self.run(inter, "theory", subject, f"Explain the theory of: {topic}. Key points and one example.")

    @app_commands.command(description="Set your default subject and teaching style")
    @app_commands.choices(subject=SUB, persona=PER)
    async def prefs(self, inter: discord.Interaction, subject: str = None, persona: str = None):
        await q.set_pref(inter.user.id, persona, subject)
        await inter.response.send_message("Saved!", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Learning())