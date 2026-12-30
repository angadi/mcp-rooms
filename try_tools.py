"""Call both tools the way Claude would. Start booking_api.py first."""
import asyncio
from datetime import date, timedelta

from mcp import Client
from server import mcp


async def main():
    day = (date.today() + timedelta(days=1)).isoformat()
    async with Client(mcp) as client:
        for t in (await client.list_tools()).tools:
            print("tool:", t.name, "| read only:", t.annotations.read_only_hint)

        async def call(name, **args):
            r = await client.call_tool(name, args)
            text = " ".join(c.text for c in r.content)
            print(f"\n{name}({args})\n  {'ERROR' if r.is_error else 'ok'}: {text}")

        await call("find_available_rooms", day=day, hour=14, people=5)
        await call("book_room", room_id=3, day=day, hour=14)
        await call("find_available_rooms", day=day, hour=14, people=5)
        await call("book_room", room_id=3, day=day, hour=14)   # already taken
        await call("book_room", room_id=99, day=day, hour=14)  # no such room
        await call("find_available_rooms", day=day, hour=25)   # invalid hour


asyncio.run(main())
