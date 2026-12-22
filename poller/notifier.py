"""Where incident messages go: your terminal (dry run) or a Slack DM."""
import os
from datetime import datetime, timedelta, timezone


def fmt_time(ms):
    """Show times in your own time zone. Default is IST (UTC+5:30). Change with DISPLAY_TZ_MINUTES."""
    offset = int(os.environ.get("DISPLAY_TZ_MINUTES", "330"))
    tz = timezone(timedelta(minutes=offset))
    return datetime.fromtimestamp(ms / 1000, tz=tz).strftime("%Y-%m-%d %H:%M:%S %Z")


def _escape(text):
    """Slack treats & < > as special characters."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def build_message(incident):
    """Returns (plain_text, blocks). The plain text is the notification preview; blocks is the nice layout."""
    title = f"New incident in {incident['log_group']}"
    sample = _escape(incident["sample"].strip()[:1000]).replace("```", "'''")
    blocks = [
        {"type": "header", "text": {"type": "plain_text", "text": "New incident detected"}},
        {
            "type": "section",
            "fields": [
                {"type": "mrkdwn", "text": f"*Log group*\n{_escape(incident['log_group'])}"},
                {"type": "mrkdwn", "text": f"*Occurrences*\n{incident['total_count']}"},
                {"type": "mrkdwn", "text": f"*First seen*\n{fmt_time(incident['first_seen'])}"},
                {"type": "mrkdwn", "text": f"*Last seen*\n{fmt_time(incident['last_seen'])}"},
            ],
        },
        {"type": "section", "text": {"type": "mrkdwn", "text": f"*Example log line*\n```{sample}```"}},
        {"type": "context", "elements": [{"type": "mrkdwn", "text": f"Incident ID `{incident['fingerprint']}`"}]},
    ]
    return title, blocks


class ConsoleNotifier:
    """Dry run: prints what the Slack message would contain."""

    def send_incident(self, incident):
        print("-" * 64)
        print("[DRY RUN] This Slack DM would be sent (nothing was sent):")
        print("  New incident detected")
        print(f"  Log group   : {incident['log_group']}")
        print(f"  Occurrences : {incident['total_count']}")
        print(f"  First seen  : {fmt_time(incident['first_seen'])}")
        print(f"  Last seen   : {fmt_time(incident['last_seen'])}")
        print(f"  Example     : {incident['sample'].strip()[:200]}")
        print(f"  Incident ID : {incident['fingerprint']}")
        print("-" * 64)


class SlackNotifier:
    """Sends the incident as a direct message from your Slack app to you."""

    def __init__(self, user_id, token=None, client=None):
        if client is None:
            from slack_sdk import WebClient

            client = WebClient(token=token)
        self.client = client
        self.user_id = user_id
        self._channel = None

    def _dm_channel(self):
        if self._channel is None:
            response = self.client.conversations_open(users=self.user_id)
            self._channel = response["channel"]["id"]
        return self._channel

    def send_incident(self, incident):
        title, blocks = build_message(incident)
        # If Slack answers with an error, slack_sdk raises an exception. That stops the run
        # before the checkpoint moves, so this alert is retried next time.
        self.client.chat_postMessage(channel=self._dm_channel(), text=title, blocks=blocks)
