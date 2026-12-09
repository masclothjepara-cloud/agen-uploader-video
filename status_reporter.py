import os
import json
from datetime import datetime, timezone, timedelta

STATUS_FILE = "agent_status.json"


def update_agent_status(agent_key, status, short_label, task_desc):
    wib_now = datetime.now(timezone(timedelta(hours=7))).strftime("%d %b %Y, %H:%M WIB")
    data = {}
    if os.path.exists(STATUS_FILE):
        try:
            with open(STATUS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            data = {}

    data[agent_key] = {
        "status": status,
        "short_label": short_label,
        "task": task_desc,
        "updated_at": wib_now,
    }

    with open(STATUS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
