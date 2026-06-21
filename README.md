# Weather CLI Assistant

This is a small CLI based weather assistant application backed by a REST API server.
It uses an LLM to understand natural language questions and fetches weather data from open meteo and streams responses back to the client.

## Tech Decisions

- I built backend as REST API so other clients can be added later (web/mobile/desktop).
- I kept it stateless for simplicity, so there is no conversation history yet.
- I used FastAPI because it is lightweight and has good async/streaming support.
- I used official OpenAI Python SDK with Responses API for LLM plus tool flow.
- For multiple cities, tool calls are executed in parallel using async concurrency.
- Project structure follows clear separation: API controller, services, and infra.
- This structure is easy to extend in future (for example, add repository layer if DB/Redis is needed).

## Configuration

The app reads environment variables from `.env.local`.

For a fresh clone, the reviewer should first create the local environment with `uv sync`. That command creates the project `.venv` from `uv.lock`

Required values:

- `OPENAI_API_KEY`: API key for LLM provider
- `OPENAI_API_URL`: OpenAI API base URL
- `OPEN_METEO_BASE_URL`: Open-Meteo weather API base URL
- `OPEN_METEO_GEOCODE_BASE_URL`: Open-Meteo geocoding API base URL

Example `.env.local`:

```env
OPENAI_API_KEY=your_api_key
OPENAI_API_URL=https://api.openai.com/v1
OPEN_METEO_BASE_URL=https://api.open-meteo.com/v1
OPEN_METEO_GEOCODE_BASE_URL=https://geocoding-api.open-meteo.com/v1
```

## Fresh Clone Setup

1. Clone the repository.
2. To setup the env and install dependencies:

```bash
uv sync
```

3. Create `.env.local` and add the required values, especially `OPENAI_API_KEY`.

## How to Run Locally

After `uv sync` has created `.venv`, use the below command to run API server locally

```bash
.venv/bin/python -m fastapi dev app/main.py
```

To run CLI client, open terminal and run:

```bash
.venv/bin/python app/client/weather_cli.py
```

To run tests:

```bash
.venv/bin/pytest -q
```

Type `exit` or `quit` to close the CLI.

If you ever recreate the environment, just run `uv sync` again before using the `.venv/bin/...` commands.

## API Endpoint

- `POST /api/v1/chat`
- Request body:

```json
{
	"message": "weather in london"
}
```

- Response is streamed text.

## Architecture Overview

- **CLI**: takes user input and prints streamed response
- **CLI loop**: async input loop to avoid blocking the event loop
- **API controller**: accepts `/api/v1/chat` request
- **Chat service**: calls LLM service
- **LLM service**: uses OpenAI SDK Responses API, handles tool-calling flow
- **Weather service**: calls open meteo geocoding and weather APIs
- **Parallel calls**: multiple city tool calls run concurrently
- **Streaming**: tokens are sent to client as they are generated

## Error Handling

The app handles:

- geocoding failures
- weather API failures
- LLM tool-call issues

Errors are returned with proper status code and message.

## Current Limitation

- No conversation memory (stateless design)
- Follow up question may need location input again

## Future Improvements

- Add conversation memory (Redis or in-memory conversationId)
- Add more weather tools (10-day forecast, air quality, sunrise/sunset etc)
- Add retries/backoff for external API calls
- Add more unit tests
- Dockerize the application

## Notes

I used Copilot mainly for brainstorming and debugging support.
Final implementation and design decisions were reviewed and made by me.
