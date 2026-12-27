from __future__ import annotations

import hashlib
import json
import re

from poe_bulk_export.cleanup import split_thinking_block, strip_thinking_block
from poe_bulk_export.json_export import chat_to_normalized_v1, write_jsonl
from poe_bulk_export.markdown import render_archive, render_export_chat, render_markdown, render_obsidian
from poe_bulk_export.models import Attachment, Chat, Message

VALID_ROLES = {"user", "assistant", "system", "tool"}


def _sample_chat() -> Chat:
    return Chat(
        chat_id=99,
        chat_code="xyz789",
        title="SQLite FTS5 & Thinking Test",
        bot="Claude-Fable-5",
        complete=True,
        source="raw",
        messages=[
            Message(
                author="human",
                text="Show me an SQLite FTS5 example.",
                message_id=1,
                creation_time_us=1705312200000000,
            ),
            Message(
                author="bot",
                author_name="Claude-Fable-5",
                text=(
                    "*Thinking...*\n\n"
                    "> Plan the FTS5 virtual table.\n\n"
                    "Here is the SQL:\n\n"
                    "```sql\n"
                    "CREATE VIRTUAL TABLE t USING fts5(content);\n"
                    "```"
                ),
                message_id=2,
                creation_time_us=1705312205000000,
                attachments=[
                    Attachment(url="https://pfst.cf2.poecdn.net/diagram.png", name="diagram.png", kind="image")
                ],
            ),
            Message(
                author="chat_break",
                text="",
                message_id=3,
                creation_time_us=1705312210000000,
            ),
        ],
    )


def test_split_thinking_block_preserves_strip_behavior():
    raw = "*Thinking...*\n\n> step 1\n> step 2\n\nFinal answer."
    thinking, answer = split_thinking_block(raw)
    assert thinking == "step 1\nstep 2"
    assert answer == "Final answer."
    assert strip_thinking_block(raw) == answer


def test_render_obsidian_emits_canonical_frontmatter():
    chat = _sample_chat()
    out = render_obsidian(chat, exported_at="2026-12-26T00:00:00Z")
    assert render_markdown(chat, "obsidian", exported_at="2026-12-26T00:00:00Z") == out
    assert out.startswith("---\n")
    for expected in (
        "schema_version: 1",
        'note_type: "ai-chat"',
        'chat_uid: "poe:xyz789"',
        'platform: "poe"',
        'source_id: "xyz789"',
        'capture_method: "cli-export"',
        'primary_model: "Claude-Fable-5"',
        'para_bucket: "00_Inbox"',
        'folder: "00_Inbox"',
        'quality_tier: "archive_searchable"',
        "turn_count: 3",
        "has_code: true",
        'created_at: "2024-01-15T09:50:00Z"',
        'updated_at: "2024-01-15T09:50:10Z"',
        'synced_at: "2026-12-26T00:00:00Z"',
        "# SQLite FTS5 & Thinking Test",
        "[Open in Poe](https://poe.com/chat/xyz789)",
        "## Turn 1 — User",
        "### Claude-Fable-5",
    ):
        assert expected in out


def test_chat_to_normalized_v1_and_write_jsonl(tmp_path):
    chat = _sample_chat()
    record = chat_to_normalized_v1(chat, exported_at="2026-12-26T00:00:00Z")

    assert record["schema_version"] == 1
    assert record["chat_uid"] == "poe:xyz789"
    assert record["source"] == "poe"
    assert record["source_id"] == "xyz789"
    assert record["primary_model"] == "Claude-Fable-5"
    assert record["metadata"]["capture_method"] == "cli-export"
    assert len(record["turns"]) == 3

    for turn in record["turns"]:
        assert turn["role"] in VALID_ROLES

    # Assistant turn separates thinking_md from content_md and extracts code_blocks
    t1 = record["turns"][1]
    assert t1["role"] == "assistant"
    assert t1["thinking_md"] == "Plan the FTS5 virtual table."
    assert "*Thinking...*" not in t1["content_md"]
    assert t1["code_blocks"] == [{"language": "sql", "line_count": 1}]
    assert t1["media_urls"] == ["https://pfst.cf2.poecdn.net/diagram.png"]

    # Deterministic content_hash matches NormalizedChat.compute_content_hash()
    expected_payload = "\n---\n".join(
        f"{t['role']}:{re.sub(r'\s+', ' ', t['content_md']).strip()}" for t in record["turns"]
    )
    assert record["content_hash"] == hashlib.sha256(expected_payload.encode("utf-8")).hexdigest()

    # write_jsonl produces a single valid JSON line
    jsonl_path = write_jsonl(chat, tmp_path, exported_at="2026-12-26T00:00:00Z")
    lines = jsonl_path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    parsed = json.loads(lines[0])
    assert parsed["chat_uid"] == "poe:xyz789"


def test_legacy_styles_unchanged():
    chat = _sample_chat()
    assert render_export_chat(chat).startswith("User:\n\nShow me an SQLite FTS5 example.")
    assert render_archive(chat).startswith("---\ntitle:")
