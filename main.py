import os
import requests
from datetime import datetime, timezone

STEAM_ID = "76561199836326073"
CHANNEL = "@rizzuntilnow"

STEAM_KEY = os.environ["STEAM_API_KEY"]
BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
MESSAGE_ID = os.getenv("MESSAGE_ID", "").strip()

steam_url = "https://api.steampowered.com/ISteamUser/GetPlayerSummaries/v2/"

response = requests.get(
    steam_url,
    params={"key": STEAM_KEY, "steamids": STEAM_ID},
    timeout=20
)
response.raise_for_status()

players = response.json()["response"]["players"]

if not players:
    raise RuntimeError("Steam profile not found")

player = players[0]

if player.get("communityvisibilitystate") != 3:
    raise RuntimeError("Steam profile is not public")

game = player.get("gameextrainfo")
state = player.get("personastate", 0)

if game:
    status = f"🎮 Currently Playing\n\n🕹️ {game}\n\n🟢 Playing on Steam"
elif state == 0:
    status = "⚫ Currently Offline\n\nNo game detected."
else:
    status = "🟢 Online on Steam\n\nNot currently playing a game."

updated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

message = (
    "🎮 STEAM LIVE STATUS\n"
    "━━━━━━━━━━━━━━━━\n\n"
    f"{status}\n\n"
    f"https://steamcommunity.com/profiles/{STEAM_ID}/\n"
    f"🕒 Last update: {updated}"
)

api = f"https://api.telegram.org/bot{BOT_TOKEN}/"

if MESSAGE_ID:
    result = requests.post(
        api + "editMessageText",
        json={
            "chat_id": CHANNEL,
            "message_id": int(MESSAGE_ID),
            "text": message
        },
        timeout=20
    )
else:
    if os.getenv("GITHUB_EVENT_NAME") != "workflow_dispatch":
        print("Waiting for MESSAGE_ID secret.")
        raise SystemExit(0)

    result = requests.post(
        api + "sendMessage",
        json={"chat_id": CHANNEL, "text": message},
        timeout=20
    )

result.raise_for_status()
data = result.json()

if not data.get("ok"):
    raise RuntimeError(data)

if not MESSAGE_ID:
    print("FIRST_MESSAGE_ID:", data["result"]["message_id"])

print("Steam status updated successfully!")
