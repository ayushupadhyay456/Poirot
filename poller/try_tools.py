import tools

GROUP = "/demo/incident-app"
print(tools.get_recent_logs(GROUP, limit=3))
print(tools.get_function_config(GROUP))
print(tools.get_deployments(GROUP))
