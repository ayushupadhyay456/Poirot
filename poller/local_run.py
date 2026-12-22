"""
Run the poller on your own machine. No Lambda needed.

  python poller/local_run.py --groups /demo/incident-app --dry-run       # preview, sends nothing, saves nothing
  python poller/local_run.py --groups /demo/incident-app                 # real run: Slack DM for new incidents
  python poller/local_run.py --groups /demo/incident-app --every 30      # repeat every 30 minutes

Secrets come from the .env file (see .env.example). AWS access comes from `aws configure`.
"""
import argparse
import logging
import os
import time

from dotenv import load_dotenv

from core import parse_groups, run_once
from incidents import FileIncidentStore, make_processor
from notifier import ConsoleNotifier, SlackNotifier
from stores import FileStore


def build_notifier(dry_run):
    if dry_run:
        return ConsoleNotifier()
    token = os.environ.get("SLACK_BOT_TOKEN")
    user_id = os.environ.get("SLACK_USER_ID")
    if not token or not user_id:
        raise SystemExit(
            "SLACK_BOT_TOKEN and SLACK_USER_ID are not set. "
            "Put them in your .env file (see .env.example), or use --dry-run to only preview."
        )
    return SlackNotifier(user_id=user_id, token=token)


def main():
    load_dotenv()
    parser = argparse.ArgumentParser(description="CloudWatch incident poller (local)")
    parser.add_argument("--groups", required=True, help="comma-separated log group names")
    parser.add_argument("--every", type=int, default=0, help="repeat every N minutes (0 = run once)")
    parser.add_argument("--dry-run", action="store_true", help="print messages instead of sending; save nothing")
    parser.add_argument("--checkpoint-file", default="checkpoint.json")
    parser.add_argument("--incidents-file", default="incidents.json")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    groups = parse_groups(args.groups)
    store = FileStore(args.checkpoint_file, read_only=args.dry_run)
    incident_store = FileIncidentStore(args.incidents_file, read_only=args.dry_run)
    process = make_processor(incident_store, build_notifier(args.dry_run))

    while True:
        try:
            result = run_once(store, groups, process_fn=process)
            logging.info("Result: %s", result)
        except Exception:
            if args.every <= 0:
                raise  # single run: show the error and stop
            logging.exception("Run failed. Checkpoint not moved, will retry next time.")
        if args.every <= 0:
            break
        time.sleep(args.every * 60)


if __name__ == "__main__":
    main()
