"""Local stand-in for the lesson's fictional booking API (data is in memory).

Run it with:  python booking_api.py
Then open http://127.0.0.1:8900 for the booking page.
"""
from pathlib import Path

import uvicorn
from starlette.applications import Starlette
from starlette.responses import FileResponse, JSONResponse, Response
from starlette.routing import Route

ROOMS = [
    {"id": 1, "name": "Room 101", "seats": 4, "floor": 1, "owner": "facilities"},
    {"id": 2, "name": "Room 120", "seats": 6, "floor": 1, "owner": "facilities"},
    {"id": 3, "name": "Room 215", "seats": 12, "floor": 2, "owner": "facilities"},
]
bookings: list[dict] = []
next_id = 1


async def booking_page(request):
    return FileResponse(Path(__file__).with_name("index.html"),
                        headers={"Cache-Control": "no-cache"})


async def list_rooms(request):
    return JSONResponse(ROOMS)


async def list_bookings(request):
    day = request.query_params.get("day")
    return JSONResponse([b for b in bookings if b["day"] == day])


async def add_booking(request):
    global next_id
    body = await request.json()
    room_id, day, hour = body["room_id"], body["day"], body["hour"]
    if room_id not in {r["id"] for r in ROOMS}:
        return JSONResponse({"error": "no such room"}, status_code=404)
    if any((b["room_id"], b["day"], b["hour"]) == (room_id, day, hour) for b in bookings):
        return JSONResponse({"error": "already booked"}, status_code=409)
    booking = {"id": next_id, "room_id": room_id, "day": day, "hour": hour}
    next_id += 1
    bookings.append(booking)
    return JSONResponse(booking, status_code=201)


async def cancel_booking(request):
    for b in bookings:
        if b["id"] == request.path_params["id"]:
            bookings.remove(b)
            return Response(status_code=204)
    return JSONResponse({"error": "no such booking"}, status_code=404)


app = Starlette(routes=[
    Route("/", booking_page),
    Route("/rooms", list_rooms),
    Route("/bookings", list_bookings),
    Route("/bookings", add_booking, methods=["POST"]),
    Route("/bookings/{id:int}", cancel_booking, methods=["DELETE"]),
])

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8900)
