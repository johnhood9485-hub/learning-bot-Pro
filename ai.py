"""Gemini over plain REST (no heavy SDK) with automatic multi-key rotation."""
import asyncio, base64, time
import aiohttp
from config import GEMINI_KEYS, MODEL

URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"

SUBJECTS = {
    "general": "a helpful teacher of all subjects",
    "math": "a Mathematics teacher",
    "physics": "a Physics teacher",
    "chemistry": "a Chemistry teacher",
    "biology": "a Biology teacher",
    "coding": "a Computer Science teacher",
}
PERSONAS = {
    "friendly": "Warm, patient and encouraging.",
    "strict": "Concise and exam-focused. No small talk.",
    "simple": "Explain in very simple words, like to a 12-year-old.",
}
RULES = ("Format: Given, Formula/Theory, Steps, Final Answer. "
         "Keep it under 1800 characters. Plain text math, no LaTeX.")


class KeyPool:
    def __init__(self, keys):
        self.keys, self.i = keys, 0
        self.cool = {k: 0.0 for k in keys}

    def order(self):
        n, now = len(self.keys), time.time()
        ks = [self.keys[(self.i + j) % n] for j in range(n)]
        self.i = (self.i + 1) % n          # round-robin spreads the load
        return [k for k in ks if self.cool[k] <= now]

    def penalize(self, key, seconds):
        self.cool[key] = time.time() + seconds

    def available(self):
        now = time.time()
        return sum(1 for k in self.keys if self.cool[k] <= now)


pool = KeyPool(GEMINI_KEYS)
_session = None

def session():
    global _session
    if _session is None or _session.closed:
        _session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=60))
    return _session

async def close():
    if _session and not _session.closed:
        await _session.close()

def status():
    return len(pool.keys), pool.available()


async def generate(system, text, image=None, max_tokens=1500):
    parts = []
    if image:
        data, media = image
        parts.append({"inline_data": {"mime_type": media, "data": data}})
    parts.append({"text": text})
    body = {
        "system_instruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {"maxOutputTokens": max_tokens, "temperature": 0.4},
    }
    tried = pool.order()
    if not tried:
        raise RuntimeError("all keys cooling down")
    for key in tried:
        try:
            async with session().post(URL, json=body, headers={"x-goog-api-key": key}) as r:
                status_code, data = r.status, await r.json(content_type=None)
        except (aiohttp.ClientError, asyncio.TimeoutError):
            pool.penalize(key, 10)
            continue
        if status_code == 200:
            cands = data.get("candidates") or []
            content = (cands[0].get("content") or {}) if cands else {}
            if "parts" not in content:
                raise ValueError("The AI couldn't answer that (blocked or empty). Try rephrasing.")
            out = "".join(p.get("text", "") for p in content["parts"]).strip()
            return out or "(empty answer)", data.get("usageMetadata", {}).get("totalTokenCount", 0)
        msg = (data.get("error") or {}).get("message", "") if isinstance(data, dict) else ""
        if status_code == 429:
            pool.penalize(key, 60)             # rate limit: try the next key
        elif status_code in (401, 403) or "API key" in msg:
            pool.penalize(key, 3600)           # bad/disabled key
        elif status_code >= 500:
            pool.penalize(key, 10)
        else:
            raise ValueError("The AI rejected this request. Try a clearer question or image.")
    raise RuntimeError("all keys failed")


async def ask(subject, persona, text, image=None):
    system = f"You are {SUBJECTS[subject]}. Style: {PERSONAS[persona]} {RULES}"
    return await generate(system, text, image, max_tokens=1500)