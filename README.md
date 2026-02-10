# Telegram Data Retrieval Bot (Brebau Monitor)

This project is a Python-based monitoring tool designed to track real estate listings on the Brebau website and send instant notifications via Telegram. It is useful for finding new apartment listings as soon as they are published.

## Features
-   **Automated Monitoring:** Checks the target website every hour (configurable).
-   **Smart Parsing:** Extracts key details like Price, Location, Rooms, and Area.
-   **Duplicate Detection:** Only sends notifications for new listings (ids are tracked).
-   **Telegram Integration:** Sends formatted messages to a specified User or Channel.
-   **Daily Status:** Sends a "System Active" message every morning at 09:00.
-   **Robustness:** Includes error handling and retry mechanisms.

## Prerequisites
-   Python 3.x
-   `requests`
-   `beautifulsoup4`
-   `python-dotenv`

## Installation

1.  Clone the repository:
    ```bash
    git clone https://github.com/servankaradag/telegram-data-retrieval.git
    cd telegram-data-retrieval
    ```

2.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```

3.  Set up configuration:
    -   Create a `.env` file in the root directory.
    -   Add your Telegram Bot Token:
        ```bash
        BOT_TOKEN=your_telegram_bot_token_here
        ```
    -   (Optional) Update `chat_id.txt` with your target Chat ID or let the script discover it.

## Usage

Run the monitor script:
```bash
python3 monitor.py
```

The script will:
1.  Read the configuration.
2.  Send a startup notification.
3.  Begin the monitoring loop (default: every 1 hour).
4.  Send a daily status report at 09:00 AM.

## Deployment (VPS)
This project includes a `brebau-monitor.service` file for easy deployment as a `systemd` service on Linux servers.

1.  Copy files to your VPS.
2.  Install requirements.
3.  Move the service file to `/etc/systemd/system/`.
4.  Enable and start the service: `systemctl enable --now brebau-monitor`.

## Disclaimer
This tool is for educational purposes only. Use responsibly and respect the website's terms of service.
