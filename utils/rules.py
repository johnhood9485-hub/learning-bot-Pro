import ai

def default_rules(server: str, limit: int) -> str:
    return f"""**Welcome to {server}!**

**📜 Server Rules**
1. Register first in the register channel to unlock the server.
2. Be respectful. No bullying, hate or harassment.
3. No spam, ads or unrelated links.
4. Use the right channel for the right topic.
5. Keep content safe for all ages.
6. Follow teachers and moderators.

**❓ Rules for Asking Questions**
1. Try first, then share what you tried.
2. One problem per message.
3. For photos use /solve: straight, bright, readable.
4. Use /ask, /formula or /theory and pick the correct subject.
5. No cheating: don't post live exam or test questions.
6. AI can be wrong. Confirm important answers with a teacher.
7. Daily limit: {limit} AI requests per person."""

async def make_rules(server: str, limit: int, extra: str = "") -> str:
    prompt = (
        f"Write Discord server rules for a school/teaching server named '{server}'. "
        "Two sections: 'Server Rules' (6-8 short numbered rules) and 'Rules for Asking Questions' "
        "(6-8 short numbered rules). Mention: register first, use /ask and /solve with a clear photo, "
        "show your own attempt, one problem per message, no exam cheating, AI can make mistakes so "
        f"confirm with a teacher, daily limit of {limit} AI requests. {extra} "
        "Use Discord markdown with emojis in headings, under 1800 characters. Output only the rules.")
    text, _ = await ai.generate("You write clear, friendly, fair community rules.", prompt, max_tokens=1500)
    return text[:3900]