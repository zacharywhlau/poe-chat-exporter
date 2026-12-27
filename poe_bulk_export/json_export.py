from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

from poe_bulk_export import __version__
from poe_bulk_export.cleanup import split_thinking_block
from poe_bulk_export.markdown import speaker_label
from poe_bulk_export.models import Chat
from poe_bulk_export.util import epoch_us_to_iso, epoch_us_to_iso_z, now_iso_z
from poe_bulk_export.writer import chat_output_path, write_text_file

_CODE_FENCE_RE = re.compile(r"```([a-zA-Z0-9_+-]*)\n([\s\S]*?)```")


def _extract_code_blocks(markdown: str) -> list[dict[str, object]]:
    blocks: list[dict[str, object]] = []
    for match in _CODE_FENCE_RE.finditer(markdown or ""):
        lang = (match.group(1) or "").strip()
        body = match.group(2)
        line_count = len(body.splitlines()) if body else 0
        blocks.append({"language": lang, "line_count": line_count})
    return blocks


def _normalize_role(author: str) -> str:
    lower = (author or "").strip().lower()
    if lower in ("human", "user"):
        return "user"
    if lower in ("system", "chat_break"):
        return "system"
    if lower == "tool":
        return "tool"
    return "assistant"


def _compute_content_hash(turns: list[dict[str, Any]]) -> str:
    parts: list[str] = []
    for turn in turns:
        norm_role = str(turn["role"]).strip().lower()
        norm_text = re.sub(r"\s+", " ", str(turn.get("content_md") or "")).strip()
        parts.append(f"{norm_role}:{norm_text}")
    return hashlib.sha256("\n---\n".join(parts).encode("utf-8")).hexdigest()


def chat_to_normalized_v1(
    chat: Chat,
    *,
    exported_at: str | None = None,
    source_folder: str = "00_Inbox",
    source_path: str = "",
) -> dict[str, Any]:
    """Convert a Poe Chat into the canonical NormalizedChat v1 dictionary."""
    times = [m.creation_time_us for m in chat.messages if m.creation_time_us is not None]
    source_id = chat.chat_code or (str(chat.chat_id) if chat.chat_id is not None else "unknown")
    chat_uid = f"poe:{source_id}"

    turns: list[dict[str, Any]] = []
    for idx, msg in enumerate(chat.messages):
        role = _normalize_role(msg.author)
        raw_text = msg.text or ""
        if role != "user":
            thinking_md, content_md = split_thinking_block(raw_text)
        else:
            thinking_md, content_md = "", raw_text

        media_urls = [att.local_path or att.url for att in msg.attachments if (att.local_path or att.url)]
        turns.append(
            {
                "turn_index": idx,
                "role": role,
                "speaker": speaker_label(msg, chat),
                "content_md": content_md,
                "thinking_md": thinking_md,
                "created_at": epoch_us_to_iso_z(msg.creation_time_us) or None,
                "code_blocks": _extract_code_blocks(content_md),
                "media_urls": media_urls,
            }
        )

    return {
        "schema_version": 1,
        "chat_uid": chat_uid,
        "source": "poe",
        "source_id": source_id,
        "title": chat.title or "Untitled",
        "primary_model": chat.bot or "unknown",
        "created_at": epoch_us_to_iso_z(min(times)) if times else None,
        "updated_at": epoch_us_to_iso_z(max(times)) if times else None,
        "source_folder": source_folder,
        "source_path": source_path,
        "content_hash": _compute_content_hash(turns),
        "metadata": {
            "url": chat.url,
            "capture_method": "cli-export",
            "para_bucket": source_folder,
            "quality_tier": "archive_searchable",
            "complete": chat.complete,
            "chat_id": chat.chat_id,
            "exporter": f"poe-bulk-export {__version__}",
            "exported_at": exported_at or now_iso_z(),
        },
        "turns": turns,
    }


def write_jsonl(
    chat: Chat,
    output_dir: Path,
    *,
    exported_at: str | None = None,
    source_folder: str = "00_Inbox",
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    path = chat_output_path(output_dir, chat, ".jsonl")
    record = chat_to_normalized_v1(
        chat,
        exported_at=exported_at,
        source_folder=source_folder,
        source_path=path.name,
    )
    content = json.dumps(record, ensure_ascii=False)
    return write_text_file(path, content + "\n")


def chat_to_export_dict(chat: Chat, *, exported_at: str | None = None) -> dict:
    return {
        "chatId": chat.chat_id,
        "chatCode": chat.chat_code,
        "nodeId": chat.node_id or None,
        "title": chat.title,
        "bot": chat.bot,
        "botHandle": chat.bot_handle or None,
        "url": chat.url,
        "complete": chat.complete,
        "source": chat.source,
        "exported_at": exported_at or now_iso_z(),
        "exporter": f"poe-bulk-export {__version__}",
        "messages": [
            {
                "messageId": m.message_id,
                "role": m.author,
                "author": m.author_raw or m.author,
                "authorName": m.author_name,
                "text": m.text,
                "contentType": m.content_type,
                "state": m.state,
                "time": epoch_us_to_iso(m.creation_time_us),
                "time_epoch_us": m.creation_time_us,
                "attachments": [
                    {
                        "url": a.url,
                        "name": a.name,
                        "kind": a.kind,
                        "local_path": a.local_path,
                    }
                    for a in m.attachments
                ],
            }
            for m in chat.messages
        ],
    }


def write_json(chat: Chat, output_dir: Path, *, exported_at: str | None = None) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    path = chat_output_path(output_dir, chat, ".json")
    content = json.dumps(chat_to_export_dict(chat, exported_at=exported_at), indent=2, ensure_ascii=False)
    return write_text_file(path, content + "\n")
