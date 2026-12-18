import base64
import discord

def split(text: str, n: int = 1900):
    return [text[i:i + n] for i in range(0, len(text), n)] or ["(empty)"]

async def fetch_image(att: discord.Attachment):
    if not (att.content_type or "").startswith("image/"):
        raise ValueError("Please attach an image (png/jpg/webp).")
    if att.size > 4_000_000:
        raise ValueError("Image too large (max 4 MB).")
    raw = await att.read()
    return base64.b64encode(raw).decode(), att.content_type.split(";")[0]

def level(xp: int) -> int:
    return xp // 100 + 1