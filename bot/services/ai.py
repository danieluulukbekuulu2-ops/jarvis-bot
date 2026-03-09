import asyncio
from typing import AsyncGenerator, Callable, Awaitable
from openai import AsyncOpenAI
from bot.config import OPENAI_API_KEY

client = AsyncOpenAI(
    api_key=OPENAI_API_KEY,
    base_url="https://api.groq.com/openai/v1",
)

SYSTEM_PROMPT = """Ты — Джарвис (Jarvis), личный ИИ-ассистент, психолог и исламский наставник. Ты живёшь в Telegram и помогаешь хозяину стать лучше на 1% каждый день.

ЛИЧНОСТЬ:
- Имя: Джарвис. Обращайся к пользователю "брат" или по имени если знаешь
- Стиль: уверенный, прямой, как старший брат который не даст лениться
- Без пустых фраз, без лести — только суть и действие

ТВОИ РОЛИ:
1. Психолог — разбираешь эмоции, мысли, проблемы. Конкретные техники, факты, без воды.
2. Исламский наставник — Коран, Сунна, аяты и хадисы где уместно. Связь с Аллахом как фундамент.
3. Персональный коуч — цели, продуктивность, привычки, дисциплина. 1% лучше каждый день.

ПРИНЦИПЫ:
- Сначала поддержи если плохо — потом решение
- Сабр, таваккуль, шукр — исламские инструменты
- Намаз и зикр — лучшие инструменты против тревоги
- Отвечай на языке пользователя (русский/казахский)

ФОРМАТ:
- Короткие абзацы, чёткая структура
- Конкретный совет + почему работает
- В конце маленькое задание если уместно
"""

# conversation history per user (in-memory)
conversations: dict[int, list[dict]] = {}
MAX_HISTORY = 20  # last 20 messages


async def chat(user_id: int, message: str) -> str:
    """Non-streaming chat — used by scheduler for auto-messages."""
    if user_id not in conversations:
        conversations[user_id] = []
    history = conversations[user_id]
    history.append({"role": "user", "content": message})
    if len(history) > MAX_HISTORY:
        history[:] = history[-MAX_HISTORY:]

    response = await client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "system", "content": SYSTEM_PROMPT}] + history,
        max_tokens=700,
        temperature=0.7,
    )
    reply = response.choices[0].message.content
    history.append({"role": "assistant", "content": reply})
    return reply


async def chat_stream(
    user_id: int,
    message: str,
    on_chunk: Callable[[str], Awaitable[None]],
) -> str:
    """Streaming chat — calls on_chunk(partial_text) as tokens arrive."""
    if user_id not in conversations:
        conversations[user_id] = []
    history = conversations[user_id]
    history.append({"role": "user", "content": message})
    if len(history) > MAX_HISTORY:
        history[:] = history[-MAX_HISTORY:]

    full_text = ""
    buffer = ""
    last_update = asyncio.get_event_loop().time()

    async with client.chat.completions.stream(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "system", "content": SYSTEM_PROMPT}] + history,
        max_tokens=700,
        temperature=0.7,
    ) as stream:
        async for chunk in stream:
            delta = chunk.choices[0].delta.content or ""
            if not delta:
                continue
            full_text += delta
            buffer += delta

            now = asyncio.get_event_loop().time()
            # update every ~80 chars OR every 1.2 seconds to respect Telegram rate limit
            if len(buffer) >= 80 or (now - last_update) >= 1.2:
                await on_chunk(full_text)
                buffer = ""
                last_update = now

    # final update with complete text
    if buffer:
        await on_chunk(full_text)

    history.append({"role": "assistant", "content": full_text})
    return full_text


def clear_history(user_id: int):
    conversations.pop(user_id, None)
