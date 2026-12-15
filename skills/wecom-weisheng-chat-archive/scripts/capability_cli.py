#!/usr/bin/env python3
"""Print the current APP KEY's conversation capability matrix."""
from __future__ import annotations

import json

from conversation_client import ConversationClient
from identity_manager import IdentityManager
from utils import SCRMError


def main() -> int:
    try:
        session = ConversationClient()
        identity = IdentityManager(session.client, session.client.user_id).get_identity()
        print(json.dumps({
            "success": True,
            "identity": {
                "user_id": identity.get("user_id"),
                "user_name": identity.get("user_name"),
                "role_description": identity.get("role_description"),
                "team_enum": identity.get("team_enum"),
            },
            "capabilities": session.capability_report(),
        }, ensure_ascii=False, indent=2))
        return 0
    except (SCRMError, ValueError, OSError) as exc:
        print(json.dumps({"success": False, "error": "capability_discovery_failed", "message": str(exc)}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

