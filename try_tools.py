"""Call every tool the way Claude would. Start booking_api.py first."""
import asyncio
import json
from datetime import date, timedelta

from mcp import Client
from server import mcp


async def main():
    day = (date.today() + timedelta(days=1)).isoformat()
    async with Client(mcp) as client:
        for t in (await client.list_tools()).tools:
            print("tool:", t.name, "| read only:", t.annotations.read_only_hint,
                  "| destructive:", t.annotations.destructive_hint)

        async def call(name, **args):
            r = await client.call_tool(name, args)
            text = " ".join(c.text for c in r.content)
            print(f"\n{name}({args})\n  {'ERROR' if r.is_error else 'ok'}: {text}")
            return None if r.is_error else json.loads(text)

        await call("find_available_rooms", day=day, hour=14, people=5)
        await call("book_room", room_id=3, day=day, hour=14)
        await call("find_available_rooms", day=day, hour=14, people=5)
        await call("book_room", room_id=3, day=day, hour=14)   # already taken
        await call("book_room", room_id=99, day=day, hour=14)  # no such room
        await call("find_available_rooms", day=day, hour=25)   # invalid hour

        # Find the 14:00 booking for Room 215, cancel it, then try again.
        found = await call("find_bookings", day=day)
        booking_id = next(b["booking_id"] for b in found["bookings"]
                          if b["room"] == "Room 215" and b["hour"] == 14)
        await call("cancel_booking", booking_id=booking_id)
        await call("cancel_booking", booking_id=booking_id)    # already cancelled
        await call("find_bookings", day=day)


asyncio.run(main())
