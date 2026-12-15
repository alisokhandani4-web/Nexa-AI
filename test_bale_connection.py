
import os
import requests
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("BALE_BOT_TOKEN")

def test_connection():
    print("\n========== NEXA AI - BALE CONNECTION ==========")

    if not TOKEN:
        print("[ERROR] BALE_BOT_TOKEN not found in .env")
        return

    url = f"https://tapi.bale.ai/bot{TOKEN}/getMe"

    try:
        response = requests.get(url, timeout=20)
        response.raise_for_status()
        data = response.json()

        if data.get("ok"):
            bot = data.get("result", {})
            print("[SUCCESS] Connection established!")
            print("Bot name:", bot.get("first_name", "Unknown"))
            print("Bot username:", bot.get("username", "Unknown"))
            print("Nexa AI is connected to Bale.")
        else:
            print("[ERROR] Bale API rejected the request.")
            print("Description:", data.get("description", "Unknown error"))

    except requests.RequestException as error:
        print("[NETWORK ERROR]", error)
    except ValueError:
        print("[ERROR] Invalid response from Bale API.")

    print("================================================")

if __name__ == "__main__":
    test_connection()
