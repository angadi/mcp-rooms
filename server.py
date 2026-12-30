"""MCP server: four tools, one per task, on top of the booking API."""
import asyncio
import logging
import os
from datetime import date
from typing import Annotated

import httpx2
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field

# Never print() in a stdio server: stdout carries the MCP messages.
# logging writes to stderr, which is safe.
logging.basicConfig(level=logging.INFO)
log = logging.getLogger("rooms")

mcp = MCPServer("rooms")
api = httpx2.AsyncClient(
    base_url=os.environ.get("BOOKING_API_URL", "http://127.0.0.1:8900"),
    timeout=10,
)

Hour = Annotated[int, Field(ge=0, le=23, description="Start hour, 24-hour clock")]


@mcp.tool(annotations=ToolAnnotations(read_only_hint=True))
async def find_available_rooms(
    day: date,
    hour: Hour,
    people: Annotated[int, Field(ge=1, description="Seats needed")] = 1,
) -> dict:
    """Find meeting rooms that are free for one hour and seat enough people.

    Use this before book_room to get a room id. It does not book anything.
    """
    try:
        # One task, two endpoints: Claude makes a single tool call.
        rooms_res, bookings_res = await asyncio.gather(
            api.get("/rooms"),
            api.get("/bookings", params={"day": day.isoformat()}),
        )
        rooms_res.raise_for_status()
        bookings_res.raise_for_status()
    except httpx2.HTTPError as exc:
        log.warning("search failed: %s", exc)
        raise ToolError("Couldn't reach the booking system. Nothing was changed; "
                        "it is safe to try again.") from exc

    taken = {b["room_id"] for b in bookings_res.json() if b["hour"] == hour}
    # Return only the fields Claude needs (no floor, no owner).
    return {
        "available_rooms": [
            {"id": r["id"], "name": r["name"], "seats": r["seats"]}
            for r in rooms_res.json()
            if r["id"] not in taken and r["seats"] >= people
        ]
    }


@mcp.tool(annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False))
async def book_room(room_id: int, day: date, hour: Hour) -> dict:
    """Book a room for one hour. Get room_id from find_available_rooms first."""
    unknown = ("The booking may or may not have gone through. Do not retry. "
               "Ask the user to check the booking system.")
    try:
        res = await api.post(
            "/bookings",
            json={"room_id": room_id, "day": day.isoformat(), "hour": hour},
        )
    except httpx2.ConnectError as exc:
        raise ToolError("Couldn't connect to the booking system. "
                        "Nothing was booked.") from exc
    except httpx2.HTTPError as exc:  # e.g. a timeout after the request was sent
        log.warning("booking outcome unknown: %s", exc)
        raise ToolError(unknown) from exc

    if res.status_code == 404:
        raise ToolError(f"No room has id {room_id}. Nothing was booked. "
                        "Get a valid id from find_available_rooms.")
    if res.status_code == 409:
        raise ToolError("That room is already taken at that hour. Nothing was "
                        "booked. Use find_available_rooms to pick another.")
    if res.status_code >= 500:
        raise ToolError(unknown)
    if res.is_error:
        raise ToolError(f"The booking was rejected (HTTP {res.status_code}). "
                        "Nothing was booked.")

    log.info("booked room %s on %s at %s", room_id, day, hour)
    return {"booking_id": res.json()["id"], "room_id": room_id,
            "day": day.isoformat(), "hour": hour}


@mcp.tool(annotations=ToolAnnotations(read_only_hint=True))
async def find_bookings(day: date) -> dict:
    """List the bookings on one day, with each booking's id, room and hour.

    Use this to see what is booked, or to get a booking_id for cancel_booking.
    """
    try:
        rooms_res, bookings_res = await asyncio.gather(
            api.get("/rooms"),
            api.get("/bookings", params={"day": day.isoformat()}),
        )
        rooms_res.raise_for_status()
        bookings_res.raise_for_status()
    except httpx2.HTTPError as exc:
        log.warning("listing bookings failed: %s", exc)
        raise ToolError("Couldn't reach the booking system. Nothing was changed; "
                        "it is safe to try again.") from exc

    names = {r["id"]: r["name"] for r in rooms_res.json()}
    return {
        "bookings": [
            {"booking_id": b["id"], "room": names.get(b["room_id"], "Unknown room"),
             "hour": b["hour"]}
            for b in sorted(bookings_res.json(), key=lambda b: (b["hour"], b["room_id"]))
        ]
    }


# destructive_hint=True: this removes something, so clients should ask first.
# idempotent_hint=True: cancelling the same id twice changes nothing more.
@mcp.tool(annotations=ToolAnnotations(
    read_only_hint=False, destructive_hint=True, idempotent_hint=True))
async def cancel_booking(booking_id: int) -> dict:
    """Cancel one booking. This can't be undone.

    Get booking_id from book_room or find_bookings. It is not a room id.
    """
    unknown = ("The booking may or may not have been cancelled. "
               "Use find_bookings to check before trying again.")
    try:
        res = await api.delete(f"/bookings/{booking_id}")
    except httpx2.ConnectError as exc:
        raise ToolError("Couldn't connect to the booking system. "
                        "Nothing was cancelled.") from exc
    except httpx2.HTTPError as exc:
        log.warning("cancel outcome unknown: %s", exc)
        raise ToolError(unknown) from exc

    if res.status_code == 404:
        raise ToolError(f"No booking has id {booking_id}. It may already be "
                        "cancelled. Use find_bookings to see current bookings.")
    if res.status_code >= 500:
        raise ToolError(unknown)
    if res.is_error:
        raise ToolError(f"The cancellation was rejected (HTTP {res.status_code}). "
                        "Nothing was cancelled.")

    log.info("cancelled booking %s", booking_id)
    return {"cancelled_booking_id": booking_id}


if __name__ == "__main__":
    mcp.run()
