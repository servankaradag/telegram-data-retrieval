import os
import sys
from dotenv import load_dotenv

# Load environment variables (if local .env exists)
load_dotenv()

# --- Configuration ---
# Try to get from environment first, otherwise fallback to placeholder or error
BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    print("Error: BOT_TOKEN not found. Please set it in .env file or environment variables.")
    # For safety in public repo, we do NOT hardcode it here.
    sys.exit(1)

URL = "https://www.brebau.de/wohnungsangebote/"
CHECK_INTERVAL = 3600  # 1 hour in seconds
DATA_FILE = "seen_listings.json"
CHAT_ID_FILE = "chat_id.txt"

def load_seen_listings():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r") as f:
                return set(json.load(f))
        except json.JSONDecodeError:
            return set()
    return set()

def save_seen_listings(seen_ids):
    with open(DATA_FILE, "w") as f:
        json.dump(list(seen_ids), f)

def get_chat_id():
    """Tries to fetch the chat ID from a file or asks the user to provide it/message the bot."""
    if os.path.exists(CHAT_ID_FILE):
        with open(CHAT_ID_FILE, "r") as f:
            chat_id = f.read().strip()
            if chat_id:
                return chat_id
    
    print(f"I need your Telegram Chat ID to send notifications.")
    print(f"Please send a message (e.g., 'start') to your bot using this link: https://t.me/kimliksizdevlett") 
    # Note: User didn't provide bot username, but they have the token so they know which bot.
    print("Then press Enter here so I can try to fetch the Chat ID from the latest updates...")
    input("Press Enter after sending a message to the bot...")
    
    try:
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/getUpdates"
        response = requests.get(url)
        data = response.json()
        
        if data["ok"] and data["result"]:
            # Get the chat ID from the most recent message
            chat_id = str(data["result"][-1]["message"]["chat"]["id"])
            print(f"Found Chat ID: {chat_id}")
            with open(CHAT_ID_FILE, "w") as f:
                f.write(chat_id)
            return chat_id
        else:
            print("Could not find any messages. Make sure you messaged the bot.")
            sys.exit(1)
    except Exception as e:
        print(f"Error fetching updates: {e}")
        sys.exit(1)

def send_telegram_message(chat_id, message):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": message,
        "parse_mode": "HTML"
    }
    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()
        print("Notification sent!")
    except Exception as e:
        print(f"Failed to send notification: {e}")

def check_for_listings(seen_ids, chat_id):
    print(f"Checking {URL} ...")
    try:
        response = requests.get(URL)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, "html.parser")
        
        # Determine current listings
        current_ids = set()
        new_listings_found = False

        # Find the table containing listings
        # Based on previous analysis: listings are in a table, rows have a "view=expose" link
        
        # More robust selector: look for any 'a' tag with 'view=expose' in href
        listing_links = soup.find_all("a", href=lambda href: href and "view=expose" in href)
        
        # We might get duplicate links for the same listing (e.g. mobile vs desktop view, or multiple links in row)
        # So we process unique IDs
        
        processed_ids_this_run = set()

        for link in listing_links:
            href = link.get("href")
            # Extract ID from href (e.g., "?view=expose&id=2262")
            if "id=" in href:
                listing_id = href.split("id=")[1].split("&")[0]
                
                if listing_id in processed_ids_this_run:
                    continue
                processed_ids_this_run.add(listing_id)
                current_ids.add(listing_id)

                if listing_id not in seen_ids:
                    # New listing found!
                    new_listings_found = True
                    print(f"New listing found: ID {listing_id}")
                    
                    # Try to extract details from the same row if possible
                    # The link is usually deep inside a table structure.
                    # Let's try to find the row (tr)
                    
                    row = link.find_parent("tr")
                    details_msg = f"<b>New Listing Found on Brebau!</b>\n\n"
                    
                    if row:
                        # Extract parsed text from columns nicely
                        cols = row.find_all("td")
                        # Row structure based on HTML analysis:
                        # col 0: Image
                        # col 1: Mobile Details (hidden on desktop)
                        # col 2: Rooms (large-screen)
                        # col 3: Area (large-screen)
                        # col 4: Price (large-screen)
                        # col 5: Available (large-screen)
                        # col 6: District (large-screen)
                        # col 7: Link (large-screen)
                        
                        if len(cols) >= 7:
                            rooms = cols[2].get_text(strip=True)
                            area = cols[3].get_text(strip=True)
                            price = cols[4].get_text(strip=True)
                            district = cols[6].get_text(strip=True)
                            available = cols[5].get_text(strip=True)
                            
                            details_msg += f"📍 <b>Location:</b> {district}\n"
                            details_msg += f"💰 <b>Price:</b> {price}\n"
                            details_msg += f"🏠 <b>Rooms:</b> {rooms} | <b>Area:</b> {area}\n"
                            details_msg += f"📅 <b>Available:</b> {available}\n"
                    
                    # Fallback or additional info
                    full_link = f"https://www.brebau.de/wohnungsangebote/{href}"
                    details_msg += f"\n🔗 <a href='{full_link}'>View Listing</a>"
                    
                    send_telegram_message(chat_id, details_msg)
                    seen_ids.add(listing_id)
        
        if not new_listings_found:
            print("No new listings.")
            
        save_seen_listings(seen_ids)

    except Exception as e:
        print(f"Error checking website: {e}")

def main():
    print("Starting Brebau Monitor...")
    
    # Get Chat ID (interactive on first run)
    chat_id = get_chat_id()
    print(f"Using Chat ID: {chat_id}")
    
    seen_ids = load_seen_listings()
    print(f"Loaded {len(seen_ids)} previously seen listings.")
    
    last_alive_date = None
    
    # Check immediately on start
    check_for_listings(seen_ids, chat_id)
    
    # Send an initial startup message so we know it's working
    send_telegram_message(chat_id, "🤖 <b>System Started</b>\nBrebau monitor is now active.")
    
    while True:
        # Check for 9 AM status message
        current_time = time.localtime()
        current_date = time.strftime("%Y-%m-%d", current_time)
        
        # If it's 9 AM (hour 9) and we haven't sent the message today yet
        if current_time.tm_hour == 9 and last_alive_date != current_date:
            send_telegram_message(chat_id, "✅ <b>Daily Status Check</b>\nSystem is active and monitoring.")
            last_alive_date = current_date
            
        print(f"Sleeping for {CHECK_INTERVAL} seconds...")
        time.sleep(CHECK_INTERVAL)
        check_for_listings(seen_ids, chat_id)

if __name__ == "__main__":
    main()
