"""Create a test case: a bad deployment lowers the timeout, then payments start failing."""
import json

GROUP = "/demo/incident-app"

scenario = {
    "logs": {GROUP: [
        "2026-12-22T09:58:00Z INFO payment completed in 8s",
        "2026-12-22T10:00:00Z INFO deployment v42 started",
        "2026-12-22T10:05:00Z ERROR payment service timeout after 5s",
        "2026-12-22T10:06:00Z ERROR payment service timeout after 5s",
    ]},
    "config": {GROUP: {"timeout_seconds": 5, "memory_mb": 256}},
    "deployments": {GROUP: [
        {"version": "v41", "time": "2026-12-20T09:00:00Z", "change": "timeout_seconds=30"},
        {"version": "v42", "time": "2026-12-22T10:00:00Z", "change": "timeout_seconds changed from 30 to 5"},
    ]},
}

with open("sim_scenario.json", "w") as f:
    json.dump(scenario, f, indent=2)
print("Created sim_scenario.json")
