import asyncio
import httpx

CHAT_API_URL = "http://localhost:8000/api/v1/chat"

def format_markdown(text: str) -> str:
    text = text.replace("**", "")
    text = text.replace("*", "")
    text = text.replace("- ", "• ")
    return text

async def _read_user_input() -> str:
    return await asyncio.to_thread(input, "You: ")


async def main() -> None:
    print("Weather CLI — ask me anything about the weather.")
    print("Type 'exit' or 'quit' to leave.\n")

    while True:
        message = (await _read_user_input()).strip()

        if message.lower() in ("exit", "quit"):
            print("Goodbye!")
            break

        try:
            async with httpx.AsyncClient(timeout=10) as client:
                async with client.stream(
                    "POST",
                    CHAT_API_URL,
                    json={"message": message},
                ) as response:
                    if response.status_code == 200:
                        print("\nAssistant:\n")
                        async for chunk in response.aiter_text():
                            print(chunk, end="", flush=True)
                        print()  # blank line for readability
                    else:
                        body = await response.aread()
                        print("Error:", response.status_code, body.decode())

        except Exception as e:
            print("Unexpected error:", e)


if __name__ == "__main__":
    print("CLI starting...\n")
    asyncio.run(main())
