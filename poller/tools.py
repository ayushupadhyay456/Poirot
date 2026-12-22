"""
Read-only tools for the agent. They read a local scenario file instead of AWS.
Later, you can swap the insides for boto3 calls without changing the agent.
"""
import json

SCENARIO_FILE = "sim_scenario.json"


def _load():
    with open(SCENARIO_FILE) as f:
        return json.load(f)


def get_recent_logs(log_group: str, limit: int = 20) -> list:
    """Latest log lines of one log group, oldest first."""
    limit = max(1, min(limit, 50))  # the model must not ask for too much
    return _load()["logs"].get(log_group, [])[-limit:]


def get_function_config(log_group: str) -> dict:
    """Current settings (timeout, memory) of the service that writes this log group."""
    return _load()["config"].get(log_group, {})


def get_deployments(log_group: str) -> list:
    """Recent deployments of the service, oldest first."""
    return _load()["deployments"].get(log_group, [])
