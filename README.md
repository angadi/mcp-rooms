# mcp-rooms

An MCP server that lets Claude find, book and cancel meeting rooms. It comes with a small booking API and a web page, so everything runs on your own computer.

This is a learning project based on lessons 2 and 3 of the Claude Academy course [Build an MCP server](https://academy.claude.com/courses/build-an-mcp-server/turn-an-apis-operations-into-tools), built with help from Claude. The booking API in the course is fictional, so `booking_api.py` stands in for it.

**Contents:** [Architecture](#architecture) | [Files](#files) | [Run it](#run-it) | [Test in the Inspector](#test-it-in-the-mcp-inspector) | [Use it from Claude](#use-it-from-claude) | [How it was built](#how-it-was-built-step-by-step) | [Concepts](#concepts-to-understand) | [Production](#what-production-would-need)

## Architecture

![Claude, the Inspector and try_tools.py call server.py, which calls booking_api.py over HTTP. The booking page calls the same API.](docs/architecture-local.png)

What happens when you ask Claude for a room:

1. Claude reads the tool names, descriptions and inputs from `server.py`.
2. It calls `find_available_rooms` with a day, an hour and a number of people.
3. `server.py` checks the inputs, then sends `GET /rooms` and `GET /bookings` to the API.
4. It removes rooms that are booked or too small, and returns the rest.
5. Claude picks a room and calls `book_room`.
6. `server.py` sends `POST /bookings`. The API checks the rules and saves the booking.
7. Claude tells you the result, and the booking page shows it within about 3 seconds.

## Files

| File | Purpose |
|---|---|
| `server.py` | The MCP server. Each tool is a function marked with `@mcp.tool` |
| `booking_api.py` | The local booking API. It holds the data and rules, and serves the page |
| `index.html` | The booking page |
| `try_tools.py` | Calls every tool, including the error cases |
| `requirements.txt` | The Python packages to install |
| `docs/` | The images in this README |

### Tools in `server.py`

| Tool | API calls it makes | Changes data? |
|---|---|---|
| `find_available_rooms` | `GET /rooms` and `GET /bookings` | No |
| `book_room` | `POST /bookings` | Yes |
| `find_bookings` | `GET /rooms` and `GET /bookings` | No |
| `cancel_booking` | `DELETE /bookings/{id}` | Yes, marked destructive |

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

### The booking page

![Booking page with three rooms and their free and booked hours](docs/booking-page.png)

- Click a free hour, then **Book room**.
- Click a booked hour, then **Cancel booking**.
- Enter the number of people to rule out rooms that are too small.

The page checks the API every 3 seconds, so bookings made by Claude appear without a refresh.

## Test it in the MCP Inspector

The Inspector lets you call the tools yourself, without Claude. You need a recent [Node.js](https://nodejs.org) (Inspector 2.21.0 asks for 22.23.4+, 24.22.1+ or 26.12.1+). Keep the API running and the virtual environment active:

```bash
npx @modelcontextprotocol/inspector python server.py
```

In the **Tools** tab, try these:

| Tool | Inputs | Expected result |
|---|---|---|
| `find_available_rooms` | A day, hour `14`, people `4` | The free rooms with 4 or more seats |
| `book_room` | room_id `2`, the same day and hour | A booking ID |
| `book_room` | The same again | Error: the room is already taken |
| `book_room` | room_id `7` | Error: no room has that ID |
| `cancel_booking` | The booking ID from above | The booking is cancelled |

## Use it from Claude

The Claude desktop app can start `server.py` and use its tools in a chat.

1. In the app, go to **Settings > Desktop app**, click **Manage** next to Extensions, and scroll to **Local MCP servers**.
2. Click **Edit config** and add this to `claude_desktop_config.json`, inside the outer braces. Keep what is already in the file, and use the full paths on your computer:

   ```json
   "mcpServers": {
     "rooms": {
       "command": "/full/path/to/mcp-rooms/.venv/bin/python",
       "args": ["/full/path/to/mcp-rooms/server.py"]
     }
   }
   ```

   `command` is the Python inside the virtual environment, because that is where the MCP SDK is installed. `args` is the server file to run.

3. Start the API with `python booking_api.py` and leave it running. Claude starts `server.py`, but not the API.
4. Quit the app with Cmd+Q and reopen it. `rooms` should show as running.
5. Ask something like "Book a room for 4 people on 1 January 2027 from 2 to 3 PM".

If `rooms` shows as failed, select it to see the error and logs. The usual cause is a wrong path or a missing comma.

## How it was built, step by step

1. **Created the first four files.** `server.py` had two tools, `find_available_rooms` and `book_room`. `booking_api.py`, `try_tools.py` and `requirements.txt` made it possible to run and test them.
2. **Fixed the Python version.** The Mac had Python 3.9, so 3.13 was installed next to it with `brew install python@3.13`. The virtual environment was then created again with `python3.13 -m venv .venv`, because an environment keeps the version it was made with.
3. **Ran the API and tested the tools** with `python booking_api.py` and `python try_tools.py`.
4. **Put the project on GitHub**, with a `.gitignore` that keeps `.venv` and Python's cache files out.
5. **Added the booking page.** `index.html` is new, and `booking_api.py` got a route that serves it at `/`. `server.py` did not change.
6. **Added two more tools.** `find_bookings` gives Claude the booking IDs that `cancel_booking` needs. The API already had the cancel endpoint. `try_tools.py` was extended to cover both.
7. **Connected the server to Claude** by adding `rooms` to `claude_desktop_config.json` and restarting the app.
8. **Booked rooms from a chat.** Claude searched for a free room, chose one and booked it.

## Concepts to understand

**MCP basics**

- **Client and server.** The MCP server offers tools. The client, such as the Claude app, connects to it and passes Claude's tool calls along.
- **An API is not a tool.** A tool is a function in the MCP server that calls the API. The API doesn't know Claude exists.
- **How Claude understands a tool.** The function name, docstring and type hints become the tool's name, description and input schema. Claude never sees the code.
- **One tool per task, not per endpoint.** `find_available_rooms` calls two endpoints, but Claude makes one tool call.
- **Annotations are hints, not security.** `read_only_hint` and `destructive_hint` help an app decide when to ask the user first. Real permission checks belong in the API.
- **stdio and logging.** The app starts `server.py` and talks to it through standard input and output. A stray `print()` could break the messages, so logs go to standard error.

**Making tools reliable**

- **Check inputs.** `Field(ge=0, le=23)` rejects hour 25 before the function runs.
- **Write errors for the model.** Say what happened, whether anything changed, and what to do next.
- **Unknown outcomes.** After a timeout, a booking may or may not exist, so `book_room` tells Claude not to retry.
- **Idempotency.** Cancelling the same booking twice changes nothing more. Creating something twice can make a duplicate.
- **Keep rules next to the data.** The double-booking check is in the API, so neither Claude nor the page can skip it.
- **Async calls.** `asyncio.gather` sends two requests at the same time instead of one after the other.

## What production would need

![Production design with an API gateway, login service, database and monitoring added](docs/architecture-production.png)

This part is a design, not something the project does today.

| Area | Now | Production |
|---|---|---|
| Connection | stdio, one user | Streamable HTTP over HTTPS |
| Identity | None | OAuth sign-in, with a token on every request |
| Permissions | Anyone can cancel any booking | The API checks who owns the booking |
| Data | In memory | A database |
| Double booking | A check in code | A unique rule in the database on room, day and hour |
| Scale | One process | Several copies behind a load balancer |
| Visibility | Terminal logs | Central logs, metrics, alerts and an audit trail |

## Limits

The API has no sign-in and doesn't record who booked a room, so keep it on your own computer. To use another address for the API, set `BOOKING_API_URL`. The default is `http://127.0.0.1:8900`.
