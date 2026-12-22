"""Send one sample incident to your Slack DM, to check the connection. Reads nothing from AWS."""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "poller"))

from dotenv import load_dotenv
from notifier import SlackNotifier

load_dotenv()
now = int(time.time() * 1000)
incident = {
    "fingerprint": "demo12345678",
    "log_group": "/demo/incident-app",
    "sample": "ERROR payment service timeout after 31s (order #4821)",
    "first_seen": now - 120_000,
    "last_seen": now,
    "total_count": 3,
}
SlackNotifier(
    user_id=os.environ["SLACK_USER_ID"],
    token=os.environ["SLACK_BOT_TOKEN"],
).send_incident(incident)
print("Sent. Check Slack, under Apps, then Poirot.")