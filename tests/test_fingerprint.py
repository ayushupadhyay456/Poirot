from fingerprint import fingerprint


def fp(message, group="/g"):
    return fingerprint(group, message)[0]


def test_numbers_do_not_change_fingerprint():
    assert fp("ERROR payment timeout after 30s (order #4821)") == fp("ERROR payment timeout after 45s (order #9013)")


def test_different_errors_get_different_fingerprints():
    assert fp("ERROR payment timeout") != fp("ERROR database connection refused")


def test_same_error_in_other_log_group_is_a_different_incident():
    assert fp("ERROR x", "/a") != fp("ERROR x", "/b")


def test_uuids_and_timestamps_are_ignored():
    a = "2026-11-12T10:00:01Z ERROR request 3f2504e0-4f89-11d3-9a0c-0305e82c3301 failed"
    b = "2026-11-13T11:22:33Z ERROR request 9b2e1c4a-1111-4222-8333-444455556666 failed"
    assert fp(a) == fp(b)


def test_traceback_uses_the_exception_line():
    a = "Traceback (most recent call last):\n  File \"app.py\", line 10\nValueError: bad input 5"
    b = "Traceback (most recent call last):\n  File \"app.py\", line 99\nValueError: bad input 9"
    c = "Traceback (most recent call last):\n  File \"app.py\", line 10\nKeyError: 'user'"
    assert fp(a) == fp(b)
    assert fp(a) != fp(c)
