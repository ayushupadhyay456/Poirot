"""
Phase 2: group errors into incidents and decide which ones need a Slack message.

Rules:
  - Same fingerprint = same incident.
  - A NEW incident sends one Slack message.
  - An incident we already know only gets its counter increased (no spam).
  - If an incident was quiet for QUIET_HOURS (default 6) and then comes back, it counts as new again.
  - Incident state is saved ONLY after every message was sent. If Slack fails, nothing is saved,
    the checkpoint does not move, and the next run tries again (so an alert is never lost;
    in rare cases an alert may be sent twice).
"""
import json
import logging
import os

from fingerprint import fingerprint

logger = logging.getLogger(__name__)


def default_quiet_ms():
    return int(float(os.environ.get("QUIET_HOURS", "6")) * 3600 * 1000)


def group_errors(errors):
    """List of error events -> {fingerprint: group info with count, first_seen, last_seen}."""
    groups = {}
    for err in errors:
        fp, pattern = fingerprint(err["log_group"], err["message"])
        group = groups.get(fp)
        if group is None:
            groups[fp] = {
                "fingerprint": fp,
                "log_group": err["log_group"],
                "pattern": pattern,
                "sample": err["message"],
                "count": 1,
                "first_seen": err["timestamp"],
                "last_seen": err["timestamp"],
            }
        else:
            group["count"] += 1
            group["first_seen"] = min(group["first_seen"], err["timestamp"])
            group["last_seen"] = max(group["last_seen"], err["timestamp"])
    return groups


def register(state, groups, quiet_ms):
    """Update the incident state. Returns the list of incidents that are NEW (need a message)."""
    new_incidents = []
    for fp, group in groups.items():
        record = state.get(fp)
        came_back = record is not None and group["first_seen"] - record["last_seen"] > quiet_ms
        if record is None or came_back:
            record = {
                "fingerprint": fp,
                "log_group": group["log_group"],
                "pattern": group["pattern"],
                "sample": group["sample"],
                "first_seen": group["first_seen"],
                "last_seen": group["last_seen"],
                "total_count": group["count"],
            }
            state[fp] = record
            new_incidents.append(record)
        else:
            record["last_seen"] = max(record["last_seen"], group["last_seen"])
            record["total_count"] += group["count"]
    return new_incidents


class FileIncidentStore:
    """Keeps incident state in a local JSON file. (Phase 3 moves this to Postgres.)"""

    def __init__(self, path="incidents.json", read_only=False):
        self.path = path
        self.read_only = read_only  # read_only = dry run: look, but never write

    def load(self):
        try:
            with open(self.path) as f:
                return json.load(f)
        except FileNotFoundError:
            return {}

    def save(self, state):
        if self.read_only:
            return
        tmp_path = self.path + ".tmp"
        with open(tmp_path, "w") as f:
            json.dump(state, f, indent=2)
        os.replace(tmp_path, self.path)


def make_processor(incident_store, notifier, quiet_ms=None):
    """Build the function that run_once() calls with the new errors."""
    quiet_ms = default_quiet_ms() if quiet_ms is None else quiet_ms

    def process(errors):
        if not errors:
            return
        groups = group_errors(errors)
        state = incident_store.load()
        new_incidents = register(state, groups, quiet_ms)
        for incident in new_incidents:
            notifier.send_incident(incident)
        incident_store.save(state)  # only reached if every message was sent
        logger.info(
            "%d error(s) -> %d incident group(s), %d new (messaged), %d already known",
            len(errors), len(groups), len(new_incidents), len(groups) - len(new_incidents),
        )

    return process
