import asyncio
from pathlib import Path

import aiohttp

BASE = "https://adventofai.techwolf.ai/p/5e4e62a3cf59673f/tiles/4"
TILES = Path(__file__).parent / "tiles"


async def download(session, x, y):
    path = TILES / f"{x}_{y}.jpg"
    if path.exists() and path.read_bytes().endswith(b"\xff\xd9"):
        return
    for attempt in range(4):
        try:
            async with session.get(f"{BASE}/{path.name}") as response:
                response.raise_for_status()
                data = await response.read()
                if not data.startswith(b"\xff\xd8") or not data.endswith(b"\xff\xd9"):
                    raise ValueError(f"Incomplete JPEG: {path.name}")
                path.write_bytes(data)
                return
        except (aiohttp.ClientError, TimeoutError, ValueError):
            if attempt == 3:
                raise
            await asyncio.sleep(2**attempt)


async def main():
    TILES.mkdir(exist_ok=True)
    async with aiohttp.ClientSession(
        connector=aiohttp.TCPConnector(limit=32),
        timeout=aiohttp.ClientTimeout(total=60),
    ) as session:
        await asyncio.gather(*(download(session, x, y) for y in range(16) for x in range(8)))


if __name__ == "__main__":
    asyncio.run(main())
