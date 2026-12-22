"""Write fake ERROR logs into a demo log group (works on Windows too).

Usage:  python scripts/put_test_error.py [log-group-name] [--count N]

It writes N "payment timeout" errors (different numbers each time, so they should group
into ONE incident) and 1 "database connection" error (a second, different incident).
"""
import argparse
import random
import time

import boto3

parser = argparse.ArgumentParser()
parser.add_argument("group", nargs="?", default="/demo/incident-app")
parser.add_argument("--count", type=int, default=3)
args = parser.parse_args()

stream = "test-stream"
client = boto3.client("logs")

for create, kwargs in (
    (client.create_log_group, {"logGroupName": args.group}),
    (client.create_log_stream, {"logGroupName": args.group, "logStreamName": stream}),
):
    try:
        create(**kwargs)
    except client.exceptions.ResourceAlreadyExistsException:
        pass

now = int(time.time() * 1000)
events = [
    {
        "timestamp": now + i,
        "message": f"ERROR payment service timeout after {random.randint(20, 60)}s (order #{random.randint(1000, 9999)})",
    }
    for i in range(args.count)
]
events.append({"timestamp": now + args.count, "message": "ERROR database connection refused host=10.0.3.12 port=5432"})

client.put_log_events(logGroupName=args.group, logStreamName=stream, logEvents=events)
print(f"Wrote {len(events)} ERROR lines to {args.group} ({args.count} payment + 1 database).")
print("Wait ~3 minutes before running the poller.")
