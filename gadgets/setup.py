"""One-command server setup: roles, channels, rules, registration panel."""
import discord
from discord import app_commands
from discord.ext import commands
from db import queries as q
from config import BOT_NAME
from utils.rules import default_rules, make_rules
from gadgets.panel import RegisterView, panel_embed

DEFAULT_LIMIT = 20

async def ensure_role(g, rid, name, **kw):
    r = (g.get_role(rid) if rid else None) or discord.utils.get(g.roles, name=name)
    return r or await g.create_role(name=name, reason=f"{BOT_NAME} setup", **kw)

async def ensure_category(g, name, ow):
    cat = discord.utils.get(g.categories, name=name)
    if cat:
        await cat.edit(overwrites=ow)
        return cat
    return await g.create_category(name, overwrites=ow, reason=f"{BOT_NAME} setup")

async def ensure_channel(g, cid, name, cat, ow, topic):
    ch = (g.get_channel(cid) if cid else None) or discord.utils.get(cat.text_channels, name=name)
    if ch:
        await ch.edit(overwrites=ow, category=cat, topic=topic)
        return ch
    return await g.create_text_channel(name, category=cat, overwrites=ow, topic=topic, reason=f"{BOT_NAME} setup")

async def upsert_message(ch, msg_id, **kw):
    if msg_id:
        try:
            m = await ch.fetch_message(msg_id)
            await m.edit(**kw)
            return m.id
        except discord.NotFound:
            pass
    return (await ch.send(**kw)).id

def rules_embed(text):
    emb = discord.Embed(title="📜 Rules", description=text, colour=discord.Colour.orange())
    emb.set_footer(text=BOT_NAME)
    return emb


class SetupCog(commands.Cog):
    """Admin commands that build and maintain the server layout."""

    @app_commands.command(name="setup", description="Auto-create roles, channels, rules and the registration panel")
    @app_commands.guild_only()
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(ai_rules="Let the AI write the rules (falls back to a template)",
                           install_emojis="Upload the starter study emoji pack")
    async def setup_server(self, inter: discord.Interaction, ai_rules: bool = True, install_emojis: bool = True):
        await inter.response.defer(ephemeral=True, thinking=True)
        g = inter.guild
        s = dict(await q.get_guild(g.id) or {})
        try:
            teacher = await ensure_role(g, s.get("teacher_role"), "Teacher", colour=discord.Colour.blue(),
                                        hoist=True, permissions=discord.Permissions(manage_messages=True))
            student = await ensure_role(g, s.get("student_role"), "Student", colour=discord.Colour.green(), hoist=True)
            mod = await ensure_role(g, s.get("mod_role"), "Moderator", colour=discord.Colour.orange(), hoist=True,
                                    permissions=discord.Permissions(manage_messages=True, kick_members=True,
                                                                    moderate_members=True, manage_roles=True))
            ev, me = g.default_role, g.me
            bot_ow = discord.PermissionOverwrite(view_channel=True, send_messages=True, embed_links=True,
                                                 read_message_history=True, manage_messages=True)
            ov = discord.PermissionOverwrite
            public_ro = {ev: ov(view_channel=True, send_messages=False, read_message_history=True), me: bot_ow}
            study = {ev: ov(view_channel=False),
                     student: ov(view_channel=True, send_messages=True, attach_files=True, read_message_history=True),
                     teacher: ov(view_channel=True, send_messages=True, attach_files=True, read_message_history=True),
                     mod: ov(view_channel=True, send_messages=True, attach_files=True, read_message_history=True),
                     me: bot_ow}
            announce = {ev: ov(view_channel=False),
                        student: ov(view_channel=True, send_messages=False, read_message_history=True),
                        teacher: ov(view_channel=True, send_messages=True),
                        mod: ov(view_channel=True, send_messages=True), me: bot_ow}
            staff = {ev: ov(view_channel=False),
                     teacher: ov(view_channel=True, send_messages=True),
                     mod: ov(view_channel=True, send_messages=True), me: bot_ow}

            welcome = await ensure_category(g, "👋 WELCOME", public_ro)
            studyc = await ensure_category(g, "📚 STUDY", study)
            staffc = await ensure_category(g, "🛠 STAFF", staff)
            rules_ch = await ensure_channel(g, s.get("rules_ch"), "rules", welcome, public_ro, "Server rules")
            reg_ch = await ensure_channel(g, s.get("register_ch"), "register", welcome, public_ro, "Press a button to register")
            ann_ch = await ensure_channel(g, s.get("announce_ch"), "announcements", studyc, announce, "Teacher announcements")
            ask_ch = await ensure_channel(g, s.get("ask_ch"), "ask-questions", studyc, study, f"Use /ask and /solve. {BOT_NAME} answers.")
            await ensure_channel(g, None, "study-chat", studyc, study, "Chat with classmates")
            await ensure_channel(g, None, "teachers-lounge", staffc, staff, "Teachers only")
            staff_ch = await ensure_channel(g, s.get("staff_ch"), "registration-log", staffc, staff, "Registrations and teacher applications")
        except discord.Forbidden:
            return await inter.followup.send(
                "❌ I'm missing permissions. Give me **Manage Roles, Manage Channels, Manage Messages** "
                "and make sure my role is high in the role list, then run /setup again.")

        emoji_note = "skipped"
        if install_emojis:
            from gadgets.emojis import install_pack
            added, there, err = await install_pack(g)
            emoji_note = f"{len(added)} added, {there} already there" + (f" ({err})" if err else "")

        limit = s.get("daily_limit") or DEFAULT_LIMIT
        used_ai = False
        try:
            if not ai_rules:
                raise ValueError
            text = await make_rules(g.name, limit)
            used_ai = True
        except Exception:
            text = default_rules(g.name, limit)

        rules_msg = await upsert_message(rules_ch, s.get("rules_msg"), embed=rules_embed(text))
        panel_msg = await upsert_message(reg_ch, s.get("panel_msg"), embed=panel_embed(), view=RegisterView())
        await q.upsert_guild(g.id, student_role=student.id, teacher_role=teacher.id, mod_role=mod.id,
                             rules_ch=rules_ch.id, register_ch=reg_ch.id, ask_ch=ask_ch.id,
                             announce_ch=ann_ch.id, staff_ch=staff_ch.id, rules_msg=rules_msg,
                             panel_msg=panel_msg, rules_text=text, daily_limit=limit)
        await inter.followup.send(
            f"✅ **Setup complete**\n"
            f"Roles: {teacher.mention} {student.mention} {mod.mention}\n"
            f"Channels: {rules_ch.mention} {reg_ch.mention} {ask_ch.mention} {ann_ch.mention}\n"
            f"Rules written by: {'AI' if used_ai else 'template'}\n"
            f"Emojis: {emoji_note}\n"
            f"Tip: give yourself the Moderator role if you want to approve teacher applications.")

    @app_commands.command(description="Regenerate the server rules (optionally with your own instruction)")
    @app_commands.guild_only()
    @app_commands.default_permissions(administrator=True)
    async def rules(self, inter: discord.Interaction, instruction: str = ""):
        await inter.response.defer(ephemeral=True, thinking=True)
        s = await q.get_guild(inter.guild.id)
        if not s:
            return await inter.followup.send("Run /setup first.")
        try:
            text = await make_rules(inter.guild.name, s["daily_limit"], instruction[:300])
        except Exception:
            text = default_rules(inter.guild.name, s["daily_limit"])
        ch = inter.guild.get_channel(s["rules_ch"])
        msg_id = await upsert_message(ch, s["rules_msg"], embed=rules_embed(text))
        await q.upsert_guild(inter.guild.id, rules_text=text, rules_msg=msg_id)
        await inter.followup.send(f"Rules updated in {ch.mention}.")

    @app_commands.command(description="Repost or refresh the registration panel")
    @app_commands.guild_only()
    @app_commands.default_permissions(administrator=True)
    async def panel(self, inter: discord.Interaction):
        s = await q.get_guild(inter.guild.id)
        if not s:
            return await inter.response.send_message("Run /setup first.", ephemeral=True)
        await inter.response.defer(ephemeral=True)
        ch = inter.guild.get_channel(s["register_ch"])
        msg_id = await upsert_message(ch, s["panel_msg"], embed=panel_embed(), view=RegisterView())
        await q.upsert_guild(inter.guild.id, panel_msg=msg_id)
        await inter.followup.send(f"Panel refreshed in {ch.mention}.")

    @app_commands.command(description="Set the daily AI request limit per user")
    @app_commands.guild_only()
    @app_commands.default_permissions(administrator=True)
    async def limit(self, inter: discord.Interaction, per_day: app_commands.Range[int, 1, 200]):
        await q.upsert_guild(inter.guild.id, daily_limit=per_day)
        await inter.response.send_message(f"Daily limit set to {per_day}.", ephemeral=True)

    teacher = app_commands.Group(name="teacher", description="Manage teachers", guild_only=True,
                                 default_permissions=discord.Permissions(manage_roles=True))

    @teacher.command(name="add", description="Give someone the Teacher role")
    async def teacher_add(self, inter: discord.Interaction, member: discord.Member):
        await self._toggle(inter, member, True)

    @teacher.command(name="remove", description="Remove the Teacher role")
    async def teacher_remove(self, inter: discord.Interaction, member: discord.Member):
        await self._toggle(inter, member, False)

    async def _toggle(self, inter, member, add):
        s = await q.get_guild(inter.guild.id)
        role = inter.guild.get_role(s["teacher_role"]) if s else None
        if not role:
            return await inter.response.send_message("Run /setup first.", ephemeral=True)
        try:
            await (member.add_roles if add else member.remove_roles)(role, reason=f"By {inter.user}")
        except discord.Forbidden:
            return await inter.response.send_message("Move my bot role above the Teacher role.", ephemeral=True)
        await inter.response.send_message(f"{'Added' if add else 'Removed'} Teacher for {member.display_name}.", ephemeral=True)


async def setup(bot):
    await bot.add_cog(SetupCog())
