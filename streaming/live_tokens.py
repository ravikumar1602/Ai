from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import AsyncGenerator, Iterable, List


@dataclass(slots=True)
class TokenPacket:
    index: int
    token: str
    done: bool = False


async def stream_tokens(text: str, delay_ms: int = 22) -> AsyncGenerator[TokenPacket, None]:
    tokens = text.split()
    for index, token in enumerate(tokens):
        await asyncio.sleep(delay_ms / 1000)
        yield TokenPacket(index=index, token=token, done=False)
    yield TokenPacket(index=len(tokens), token="", done=True)


def chunk_tokens(text: str, chunk_size: int = 16) -> List[str]:
    words = text.split()
    return [" ".join(words[i : i + chunk_size]) for i in range(0, len(words), chunk_size)]
