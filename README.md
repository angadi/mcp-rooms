# mcp-rooms

An MCP server that lets Claude find, book and cancel meeting rooms. It comes with a small booking API and a web page, so everything runs on your own computer.

Built while working through lessons 2 and 3 of the Claude Academy course [Build an MCP server](https://academy.claude.com/courses/build-an-mcp-server/turn-an-apis-operations-into-tools). The booking API in the course is fictional, so `booking_api.py` stands in for it.

![Booking page with three rooms and their free and booked hours](docs/booking-page.png)

## Tools

| Tool | What it does | Changes data? |
|---|---|---|
| `find_available_rooms` | Finds rooms that are free at an hour and seat enough people | No |
| `book_room` | Books a room for one hour | Yes |
| `find_bookings` | Lists a day's bookings with their IDs | No |
| `cancel_booking` | Cancels a booking by ID | Yes, marked destructive |

## Run it

You need Python 3.11 or later. On macOS, `python3` may be an older version, so check with `python3 --version`.

```bash
git clone https://github.com/angadi/mcp-rooms.git
cd mcp-rooms
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python booking_api.py
```

Open http://127.0.0.1:8900 for the booking page. Bookings are kept in memory, so restarting the API clears them.

With the API running, call every tool from a second terminal:

```bash
source .venv/bin/activate
python try_tools.py
```

Some of the results are errors on purpose, to show the messages Claude gets.

## Test it in the MCP Inspector

You need a recent [Node.js](https://nodejs.org) (Inspector 2.21.0 asks for 22.23.4+, 24.22.1+ or 26.12.1+). Keep the API running and the virtual environment active:

```bash
npx @modelcontextprotocol/inspector python server.py
```

Or call one tool from the command line:

```bash
npx @modelcontextprotocol/inspector --cli python server.py \
  --method tools/call --tool-name find_available_rooms \
  --tool-arg day=2027-03-02 --tool-arg hour=10 --tool-arg people=6
```

## Design choices

- **One tool per task, not per endpoint.** `find_available_rooms` calls two endpoints, but Claude makes one tool call.
- **Tools that read are separate from tools that write**, so a client can allow searches and still ask before booking or cancelling.
- **Errors say what happened and what to do next.** If a booking request times out, the message tells Claude not to retry, because the room may already be booked.
- **Logs go to standard error.** Standard output carries the MCP messages, so the server never uses `print()`.

## Limits

This is a learning project. The API has no sign-in and doesn't record who booked a room, so keep it on your own computer.

## Files

| File | Purpose |
|---|---|
| `server.py` | The MCP server |
| `booking_api.py` | The local booking API, which also serves the page |
| `index.html` | The booking page |
| `try_tools.py` | Calls every tool, including the error cases |

To use another address for the API, set `BOOKING_API_URL`. The default is `http://127.0.0.1:8900`.
