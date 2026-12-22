"""
Run Poirot without AWS. A local file (sim_logs.jsonl) stands in for CloudWatch.

  python poller/sim_run.py add            # write fake ERROR logs
  python poller/sim_run.py poll           # read new errors, print alerts
  python poller/sim_run.py poll --slack   # read new errors, send Slack DMs
"""
import json
import logging
import os
import random
import sys
import time

os.environ["INGESTION_DELAY_SECONDS"] = "0"  # a local file has no delay (set before importing core)

from dotenv import load_dotenv

from core import run_once
from incidents import FileIncidentStore, make_processor
from notifier import ConsoleNotifier, SlackNotifier
from stores import FileStore

LOG_FILE = "sim_logs.jsonl"
GROUP = "/demo/incident-app"


def add():
    messages = [f"ERROR payment service timeout after {random.randint(20, 60)}s" for _ in range(3)]
    messages.append("ERROR database connection refused host=10.0.3.12 port=5432")
    with open(LOG_FILE, "a") as f:
        for message in messages:
            event = {"log_group": GROUP, "timestamp": int(time.time() * 1000), "message": message}
            f.write(json.dumps(event) + "\n")
    print(f"Added {len(messages)} fake errors")


def fetch(group, start_ms, end_ms):
    """Same job as core.fetch_errors, but reads the local file."""
    if not os.path.exists(LOG_FILE):
        return []
    with open(LOG_FILE) as f:
        events = [json.loads(line) for line in f if line.strip()]
    return [
        e for e in events
        if e["log_group"] == group and start_ms <= e["timestamp"] <= end_ms and "ERROR" in e["message"]
    ]


def poll(use_slack):
    load_dotenv()
    if use_slack:
        notifier = SlackNotifier(user_id=os.environ["SLACK_USER_ID"], token=os.environ["SLACK_BOT_TOKEN"])
    else:
        notifier = ConsoleNotifier()
    process = make_processor(FileIncidentStore("sim_incidents.json"), notifier)
    print(run_once(FileStore("sim_checkpoint.json"), [GROUP], fetch_fn=fetch, process_fn=process))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "add":
        add()
    elif command == "poll":
        poll("--slack" in sys.argv)
    else:
        print(__doc__)