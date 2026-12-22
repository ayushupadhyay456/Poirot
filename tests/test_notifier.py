from notifier import SlackNotifier, build_message

INCIDENT = {
    "fingerprint": "abc123def456",
    "log_group": "/demo/incident-app",
    "sample": "ERROR bad <input> & more",
    "first_seen": 1_000_000_000_000,
    "last_seen": 1_000_000_060_000,
    "total_count": 3,
}


class FakeClient:
    def __init__(self):
        self.opened = 0
        self.posts = []

    def conversations_open(self, users):
        self.opened += 1
        return {"channel": {"id": "D123"}}

    def chat_postMessage(self, **kwargs):
        self.posts.append(kwargs)


def test_message_contains_key_facts_and_escapes_special_characters():
    title, blocks = build_message(INCIDENT)
    text = str(blocks)
    assert "/demo/incident-app" in title
    assert "abc123def456" in text
    assert "3" in text
    assert "&lt;input&gt; &amp; more" in text  # Slack-safe


def test_slack_notifier_opens_dm_once_and_posts_to_it():
    client = FakeClient()
    notifier = SlackNotifier(user_id="U1", client=client)
    notifier.send_incident(INCIDENT)
    notifier.send_incident(INCIDENT)
    assert client.opened == 1
    assert len(client.posts) == 2
    assert client.posts[0]["channel"] == "D123"
    assert client.posts[0]["blocks"]
