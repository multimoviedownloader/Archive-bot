import os
from pyrogram import Client
from os import mkdir

app_id = int(os.environ.get("API_ID", 12345))
app_key = os.environ.get("API_HASH")
token = os.environ.get("BOT_TOKEN")

app = Client(
    "zipBot",
    app_id,
    app_key,
    bot_token=token,
    plugins=dict(root="bot"),
    max_concurrent_transmissions=8
)

if __name__ == '__main__':
    try:
        mkdir("static")
    except FileExistsError:
        pass

    print("Bot started successfully!")
    app.run()
