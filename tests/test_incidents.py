import pytest

from incidents import FileIncidentStore, group_errors, make_processor, register

HOUR = 3600 * 1000


def err(message, ts, group="/g"):
    return {"log_group": group, "message": message, "timestamp": ts}


class Recorder:
    def __init__(self):
        self.sent = []

    def send_incident(self, incident):
        self.sent.append(dict(incident))


class FailingNotifier:
    def send_incident(self, incident):
        raise RuntimeError("Slack is down")


def test_group_errors_counts_and_times():
    errors = [err("ERROR t after 30s", 300), err("ERROR t after 45s", 100), err("ERROR db refused", 200)]
    groups = group_errors(errors)
    assert len(groups) == 2
    payment = next(g for g in groups.values() if g["count"] == 2)
    assert payment["first_seen"] == 100 and payment["last_seen"] == 300


def test_new_incident_is_messaged_once_then_only_counted(tmp_path):
    store = FileIncidentStore(str(tmp_path / "i.json"))
    notifier = Recorder()
    process = make_processor(store, notifier, quiet_ms=6 * HOUR)

    process([err("ERROR t after 30s", 1000), err("ERROR t after 31s", 2000)])
    assert len(notifier.sent) == 1
    assert notifier.sent[0]["total_count"] == 2

    process([err("ERROR t after 40s", 3000)])  # same incident, later window
    assert len(notifier.sent) == 1  # no second message
    saved = next(iter(store.load().values()))
    assert saved["total_count"] == 3 and saved["last_seen"] == 3000


def test_incident_that_comes_back_after_quiet_period_is_new_again(tmp_path):
    store = FileIncidentStore(str(tmp_path / "i.json"))
    notifier = Recorder()
    process = make_processor(store, notifier, quiet_ms=6 * HOUR)

    process([err("ERROR t", 0)])
    process([err("ERROR t", 7 * HOUR)])
    assert len(notifier.sent) == 2


def test_state_not_saved_when_slack_fails(tmp_path):
    store = FileIncidentStore(str(tmp_path / "i.json"))
    process = make_processor(store, FailingNotifier(), quiet_ms=6 * HOUR)
    with pytest.raises(RuntimeError):
        process([err("ERROR t", 1000)])
    assert store.load() == {}  # nothing saved, so the next run treats it as new and tries again


def test_read_only_store_never_writes(tmp_path):
    path = tmp_path / "i.json"
    store = FileIncidentStore(str(path), read_only=True)
    make_processor(store, Recorder(), quiet_ms=6 * HOUR)([err("ERROR t", 1000)])
    assert not path.exists()


def test_register_returns_only_new_incidents():
    state = {}
    first = register(state, group_errors([err("ERROR a", 1), err("ERROR b", 2)]), 6 * HOUR)
    second = register(state, group_errors([err("ERROR a", 3), err("ERROR c", 4)]), 6 * HOUR)
    assert len(first) == 2 and len(second) == 1
