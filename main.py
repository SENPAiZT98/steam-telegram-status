import os
from pathlib import Path

import requests

STEAM_ID = "76561199836326073"
CHANNEL = "@rizzuntilnow"
MESSAGE_ID_FILE = Path("message_id.txt")

STEAM_KEY = os.environ["STEAM_API_KEY"]
BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
MESSAGE_ID = os.getenv("MESSAGE_ID", "").strip()

if not MESSAGE_ID and MESSAGE_ID_FILE.exists():
    MESSAGE_ID = MESSAGE_ID_FILE.read_text(encoding="utf-8").strip()

STEAM_URL = "https://api.steampowered.com/ISteamUser/GetPlayerSummaries/v2/"
TELEGRAM_API = f"https://api.telegram.org/bot{BOT_TOKEN}/"


def get_steam_status():
    response = requests.get(
        STEAM_URL,
        params={"key": STEAM_KEY, "steamids": STEAM_ID},
        timeout=20,
    )
    response.raise_for_status()

    players = response.json().get("response", {}).get("players", [])
    if not players:
        raise RuntimeError("Steam profile not found or Steam returned no players.")

    player = players[0]
    if player.get("communityvisibilitystate") != 3:
        raise RuntimeError("Steam profile must be public to read game status.")

    game = player.get("gameextrainfo")
    state = player.get("personastate", 0)
    print(
        "Steam API status: "
        f"persona_state={state}, "
        f"game={game!r}, "
        f"profile_visibility={player.get('communityvisibilitystate')}"
    )

    if game:
        status = f"🎮 Currently Playing\n\n🕹️ {game}\n\n🟢 Playing on Steam"
    elif state == 0:
        status = "⚫ Currently Offline\n\nNo game detected."
    else:
        status = "🟢 Online on Steam\n\nNot currently playing a game."

    return (
        "🎮 STEAM LIVE STATUS\n"
        "━━━━━━━━━━━━━━━━\n\n"
        f"{status}\n\n"
        f"https://steamcommunity.com/profiles/{STEAM_ID}/"
    )


def telegram_request(method, payload):
    response = requests.post(
        TELEGRAM_API + method,
        json=payload,
        timeout=20,
    )
    response.raise_for_status()
    data = response.json()
    if not data.get("ok"):
        raise RuntimeError(f"Telegram {method} failed: {data}")
    return data["result"]


def main():
    message = get_steam_status()

    if MESSAGE_ID:
        try:
            telegram_request(
                "editMessageText",
                {
                    "chat_id": CHANNEL,
                    "message_id": int(MESSAGE_ID),
                    "text": message,
                },
            )
            print(f"Updated existing Telegram message {MESSAGE_ID}.")
            return
        except requests.HTTPError as exc:
            # If the old message was deleted or is no longer editable,
            # create a replacement and persist its new ID below.
            status_code = exc.response.status_code if exc.response is not None else None
            body = exc.response.text if exc.response is not None else str(exc)
            if status_code != 400:
                raise

            # Telegram returns HTTP 400 when the new text is identical.
            # That means the status is already up to date; keep the same ID.
            try:
                error_description = exc.response.json().get("description", "").lower()
            except (ValueError, AttributeError):
                error_description = ""

            if "message is not modified" in error_description:
                print(f"Telegram message {MESSAGE_ID} is already up to date; keeping it.")
                return

            # Only replace the message if Telegram says it no longer exists
            # or cannot be edited. Other 400 errors should remain visible.
            if "message to edit not found" not in error_description and "message can't be edited" not in error_description:
                raise

            print(f"Existing message is unavailable; sending a replacement. {body}")

    result = telegram_request(
        "sendMessage",
        {"chat_id": CHANNEL, "text": message},
    )
    new_message_id = str(result["message_id"])
    MESSAGE_ID_FILE.write_text(new_message_id + "\n", encoding="utf-8")
    print(f"Created Telegram message {new_message_id}; saved ID to {MESSAGE_ID_FILE}.")


if __name__ == "__main__":
    main()
