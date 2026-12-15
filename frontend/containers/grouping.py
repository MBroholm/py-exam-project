def group_containers(containers):
    groups = {
        "needs_attention": [],
        "web_ready": [],
        "exited": [],
        "other": [],
    }

    for container in containers:
        status = container["status"]
        if status == "running" and container.get("web_port_source") == "ambiguous":
            groups["needs_attention"].append(container)
        elif status == "running" and container.get("published_port"):
            groups["web_ready"].append(container)
        elif status == "exited":
            groups["exited"].append(container)
        else:
            groups["other"].append(container)

    return groups
