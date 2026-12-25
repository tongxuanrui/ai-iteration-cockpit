"""Tencent ADP v2 chat. Accept only the final assistant reply, never traces or deltas."""
import json
from uuid import uuid4

from .contracts import DeliveryError


def adp_body(prompt: str, secret: str) -> dict:
    visitor = uuid4().hex
    return {
        "RequestId": uuid4().hex, "ConversationId": uuid4().hex,
        "UserId": visitor, "VisitorId": visitor, "AppKey": secret,
        "Contents": [{"Type": "text", "Text": prompt}],
        "Stream": "enable", "Incremental": False,
    }


def adp_result(raw: bytes) -> str:
    """Use the completed answer. Intermediate event contents may be superseded."""
    final = None
    done = False
    try:
        sse = raw.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
        for block in sse.split("\n\n"):
            parts = [line[5:].lstrip(" ") for line in block.split("\n") if line.startswith("data:")]
            if not parts:
                continue
            data = "\n".join(parts)
            if done:
                raise ValueError
            if data == "[DONE]":
                done = True
                continue
            event = json.loads(data)
            kind = event.get("Type")
            if (not isinstance(kind, str) or kind in {"error", "response.failed", "response.cancelled"}
                    or event.get("Error") or event.get("error")):
                raise ValueError
            if kind != "response.completed":
                continue
            result = event["Response"]
            if (final is not None or result["Role"] != "assistant" or result["Status"] != "success"
                    or result.get("ExtraInfo", {}).get("IsFromSelf")):
                raise ValueError
            replies = [m for m in result["Messages"] if m.get("Type") == "reply"]
            if len(replies) != 1 or replies[0]["Status"] != "success":
                raise ValueError
            final = "".join(c["Text"] for c in replies[0]["Contents"] if c.get("Type") == "text")
        if done and final and final.strip():
            return final
    except (AttributeError, KeyError, TypeError, ValueError, RecursionError):
        pass
    raise DeliveryError("Tencent ADP did not return one complete successful text reply")
