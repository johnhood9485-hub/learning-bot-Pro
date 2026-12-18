"""Registration panel: student registration, teacher application, staff review."""
import discord
from db import queries as q
from config import BOT_NAME

def _can_review(member, s):
    return member.guild_permissions.manage_roles or bool(
        s and s["mod_role"] and any(r.id == s["mod_role"] for r in member.roles))

async def _log(guild, s, **kw):
    ch = guild.get_channel(s["staff_ch"]) if s and s["staff_ch"] else None
    if ch:
        try:
            return await ch.send(**kw)
        except discord.HTTPException:
            return None

def _clean(text):
    return " ".join(text.split())


class RegisterModal(discord.ui.Modal, title="Student Registration"):
    full_name = discord.ui.TextInput(label="Full name", max_length=40)
    class_name = discord.ui.TextInput(label="Class / Grade", max_length=15, placeholder="e.g. 10-A")

    async def on_submit(self, inter: discord.Interaction):
        await inter.response.defer(ephemeral=True)
        g, m = inter.guild, inter.user
        s = await q.get_guild(g.id)
        role = g.get_role(s["student_role"]) if s and s["student_role"] else None
        if not role:
            return await inter.followup.send("This server isn't set up yet. Ask an admin to run /setup.", ephemeral=True)
        teacher = g.get_role(s["teacher_role"]) if s["teacher_role"] else None
        if teacher and teacher in m.roles:
            return await inter.followup.send("You're already a teacher here 🎉", ephemeral=True)
        name, cls = _clean(self.full_name.value), _clean(self.class_name.value)
        try:
            await m.add_roles(role, reason=f"{BOT_NAME} registration")
        except discord.Forbidden:
            return await inter.followup.send(
                "I can't give the Student role. Admin: move my bot role above it.", ephemeral=True)
        try:
            await m.edit(nick=f"{name} | {cls}"[:32])
        except discord.HTTPException:
            pass
        await q.save_student(g.id, m.id, name, cls)
        emb = discord.Embed(title="🎓 New student", colour=discord.Colour.green())
        emb.add_field(name="Name", value=name).add_field(name="Class", value=cls)
        emb.add_field(name="Member", value=m.mention, inline=False)
        await _log(g, s, embed=emb)
        await inter.followup.send(f"✅ Welcome, {name}! The server is now unlocked for you.", ephemeral=True)


class TeacherModal(discord.ui.Modal, title="Teacher Application"):
    full_name = discord.ui.TextInput(label="Full name", max_length=40)
    subjects = discord.ui.TextInput(label="Subjects you teach", max_length=60, placeholder="Math, Physics")

    async def on_submit(self, inter: discord.Interaction):
        await inter.response.defer(ephemeral=True)
        g, m = inter.guild, inter.user
        s = await q.get_guild(g.id)
        if not s or not s["teacher_role"] or not s["staff_ch"]:
            return await inter.followup.send("This server isn't set up yet. Ask an admin to run /setup.", ephemeral=True)
        trole = g.get_role(s["teacher_role"])
        if trole and trole in m.roles:
            return await inter.followup.send("You're already a teacher.", ephemeral=True)
        if await q.has_pending(g.id, m.id):
            return await inter.followup.send("Your application is already waiting for review.", ephemeral=True)
        name, subj = _clean(self.full_name.value), _clean(self.subjects.value)
        emb = discord.Embed(title="🧑‍🏫 Teacher application", colour=discord.Colour.gold())
        emb.add_field(name="Name", value=name).add_field(name="Subjects", value=subj)
        emb.add_field(name="Member", value=f"{m.mention} (`{m.id}`)", inline=False)
        msg = await _log(g, s, embed=emb, view=ReviewView())
        if not msg:
            return await inter.followup.send("I couldn't reach the staff channel. Tell an admin.", ephemeral=True)
        await q.add_request(msg.id, g.id, m.id, name, subj)
        await inter.followup.send("📨 Application sent. A moderator will review it soon.", ephemeral=True)


class RegisterView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Register as Student", emoji="🎓", style=discord.ButtonStyle.success,
                       custom_id="autoset:register")
    async def register(self, inter: discord.Interaction, button: discord.ui.Button):
        await inter.response.send_modal(RegisterModal())

    @discord.ui.button(label="Apply as Teacher", emoji="🧑‍🏫", style=discord.ButtonStyle.primary,
                       custom_id="autoset:teacher")
    async def teacher(self, inter: discord.Interaction, button: discord.ui.Button):
        await inter.response.send_modal(TeacherModal())


class ReviewView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    async def _decide(self, inter: discord.Interaction, approve: bool):
        s = await q.get_guild(inter.guild.id)
        if not _can_review(inter.user, s):
            return await inter.response.send_message("Only moderators/admins can review.", ephemeral=True)
        await inter.response.defer()
        req = await q.get_request(inter.message.id)
        if not req or req["status"] != "pending":
            return await inter.followup.send("Already handled.", ephemeral=True)
        note = ""
        if approve:
            try:
                member = await inter.guild.fetch_member(req["user_id"])
                await member.add_roles(inter.guild.get_role(s["teacher_role"]), reason=f"{BOT_NAME} teacher approved")
            except discord.NotFound:
                approve, note = False, " (user left the server)"
            except discord.Forbidden:
                return await inter.followup.send("I can't give the Teacher role. Move my role higher.", ephemeral=True)
        status = "approved" if approve else "rejected"
        await q.set_request_status(inter.message.id, status)
        emb = inter.message.embeds[0]
        emb.colour = discord.Colour.green() if approve else discord.Colour.red()
        emb.add_field(name="Status", value=f"{status.title()} by {inter.user.mention}{note}", inline=False)
        await inter.message.edit(embed=emb, view=None)
        try:
            user = await inter.client.fetch_user(req["user_id"])
            await user.send(f"Your teacher application in **{inter.guild.name}** was **{status}**.")
        except discord.HTTPException:
            pass

    @discord.ui.button(label="Approve", style=discord.ButtonStyle.success, custom_id="autoset:t_approve")
    async def approve(self, inter: discord.Interaction, button: discord.ui.Button):
        await self._decide(inter, True)

    @discord.ui.button(label="Reject", style=discord.ButtonStyle.danger, custom_id="autoset:t_reject")
    async def reject(self, inter: discord.Interaction, button: discord.ui.Button):
        await self._decide(inter, False)


def panel_embed():
    emb = discord.Embed(
        title="📝 Registration",
        description=("**Students:** press *Register as Student*, enter your name and class, "
                     "and the whole server unlocks instantly.\n\n"
                     "**Teachers:** press *Apply as Teacher*. A moderator will review your request."),
        colour=discord.Colour.blurple())
    emb.set_footer(text=BOT_NAME)
    return emb