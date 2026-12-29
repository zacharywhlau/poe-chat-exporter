# Canonical AI Chat & Knowledge Schema (v1.1)

Shared cross-tool contract for **Poe (`poe-chat-exporter`)**, **Gemini (`gemini-chat-hub`)**, **Cursor (future)**, and **`ai-chat-knowledge-hub`** (unified SQLite FTS5 + Antigravity MCP + Obsidian Personal Wikipedia).

---

## 1. Identity & Provenance

| Field | Type | Required | Values / Format |
| :--- | :--- | :--- | :--- |
| `schema_version` | integer | yes | `1` |
| `note_type` | string | yes | `"ai-chat"` \| `"ai-topic-guide"` \| `"ai-domain-index"` \| `"ai-staged-skill"` \| `"ai-catalog"` |
| `chat_uid` | string | yes | `"<platform>:<source_id>"` (e.g. `poe:91z1xrschrxyu24wqx`, `gemini:c_abc123`, `cursor:comp_01`) |
| `platform` | string | yes | `"poe"` \| `"gemini"` \| `"cursor"` *(maps to `source` in `NormalizedChat v1` JSONL)* |
| `source_id` | string | yes | Platform-native thread ID (`chat_code`, `thread_id`, or `composer_id`) |
| `thread_id` | string | Gemini alias | Equals `source_id` in Gemini notes for two-way `fs.watch` compatibility |
| `capture_method` | string | yes | `"cli-export"` \| `"manual-export"` \| `"extension"` \| `"takeout"` \| `"workspace-db"` \| `"seed"` |
| `primary_model` | string | yes | Main bot/model name (e.g. `"Claude-Opus-4.8"`, `"gemini-2.5-flash"`) |

---

## 2. Shared PARA Lifecycle, Domain & Quality Taxonomy

### Physical Folder & Lifecycle (`para_bucket` & `folder`)
Kept in sync two-way with Obsidian `file.folder`:

- `00_Inbox` — newly synced or low-confidence untriaged chats
- `10_Projects` — active time-bound deliverables, builds, debugging, exam/interview prep
- `20_Areas` — ongoing life/work responsibilities (finance/tax, career, investing, admin)
- `30_Resources` — evergreen reference, tutorials, papers, reusable patterns
- `90_Archive` — completed historical material
- `99_Trash_Staging` — reversible throwaway quarantine (`is_throwaway: true`; remote cleanup preserves local `.md` backup)

### Subject Domain (`domain`)
Matches the 5 compiled Wiki sections in `07_AI_Knowledge/`:

- `10_Quant_and_Finance`
- `20_Python_and_Software_Eng`
- `30_ML_AI_and_Data_Science`
- `40_Career_and_Interview_Prep`
- `50_Personal_Areas_and_Reference`

### Quality & Reversible Cleanup
- `quality_tier`: `distill_wiki` \| `extract_skill` \| `extract_project_code` \| `archive_searchable` \| `ephemeral_noise`
- `quality_score`: `0`–`100` integer heuristic score (maps to `value_score` `1`–`5` via `clamp(1, 5, ceil(quality_score / 20))`)
- `is_throwaway`: boolean (`true` ↔ `para_bucket: "99_Trash_Staging"` ↔ `quality_tier: "ephemeral_noise"`)
- `cleanup_status`: `none` \| `pending_review` \| `kept` \| `approved_for_remote_delete` \| `deleted_remote`

---

## 3. Unified Obsidian `.md` Frontmatter (`note_type: "ai-chat"`)

```yaml
---
schema_version: 1
note_type: "ai-chat"
chat_uid: "gemini:c_abc123def456"
platform: "gemini"
source_id: "c_abc123def456"
thread_id: "c_abc123def456"
capture_method: "extension"
title: "SQLite FTS5 Indexing Guide"
url: "https://gemini.google.com/app/abc123def456"
primary_model: "gemini-2.5-flash"
para_bucket: "30_Resources"
folder: "30_Resources"
domain: "20_Python_and_Software_Eng"
quality_tier: "archive_searchable"
quality_score: 88
is_throwaway: false
cleanup_status: "none"
pinned: false
turn_count: 6
has_code: true
tags:
  - "coding"
  - "sqlite"
created_at: "2026-02-10T09:00:00Z"
updated_at: "2026-02-10T09:10:00Z"
synced_at: "2026-02-10T09:10:05Z"
summary: "Guide to setting up Porter stemming with SQLite FTS5."
---
```

### Zero-Collision Obsidian `.base` Scoping
- **`Gemini Conversations.base`**: `file.ext == "md"` AND `note_type == "ai-chat"` AND `platform == "gemini"`
- **`All AI Chats.base`**: `file.ext == "md"` AND `note_type == "ai-chat"`
- **`Topic_Guides.base`**: `note_type == "ai-topic-guide"` OR `type == "ai-topic-guide"`

---

## 4. `NormalizedChat v1` JSONL Wire Contract

Each line is one UTF-8 JSON object compatible with `chat-hub ingest-jsonl`:

```json
{
  "schema_version": 1,
  "chat_uid": "gemini:c_abc123def456",
  "source": "gemini",
  "source_id": "c_abc123def456",
  "title": "SQLite FTS5 Indexing Guide",
  "primary_model": "gemini-2.5-flash",
  "created_at": "2026-02-10T09:00:00Z",
  "updated_at": "2026-02-10T09:10:00Z",
  "source_folder": "30_Resources",
  "source_path": "30_Resources/2026-02-10 - SQLite FTS5 Indexing Guide [3def456].md",
  "content_hash": "<sha256>",
  "metadata": {
    "url": "https://gemini.google.com/app/abc123def456",
    "capture_method": "extension",
    "para_bucket": "30_Resources",
    "domain": "20_Python_and_Software_Eng",
    "quality_tier": "archive_searchable",
    "quality_score": 88,
    "is_throwaway": false,
    "cleanup_status": "none",
    "pinned": false,
    "tags": ["coding", "sqlite"],
    "summary": "Guide to setting up Porter stemming with SQLite FTS5.",
    "takeaways": []
  },
  "turns": [
    {
      "turn_index": 0,
      "role": "user",
      "speaker": "User",
      "content_md": "How do I enable FTS5?",
      "thinking_md": "",
      "created_at": "2026-02-10T09:00:00Z",
      "code_blocks": [],
      "media_urls": []
    },
    {
      "turn_index": 1,
      "role": "assistant",
      "speaker": "Gemini",
      "content_md": "Create a virtual table using fts5.",
      "thinking_md": "",
      "created_at": "2026-02-10T09:01:00Z",
      "code_blocks": [{"language": "sql", "line_count": 4}],
      "media_urls": []
    }
  ]
}
```

### Normalization Rules
- **Turn `role`**: strictly `"user" | "assistant" | "system" | "tool"` (`"human"` → `"user"`, `"model" | "gemini" | "bot" | "unknown"` → `"assistant"`, `"chat_break"` → `"system"`).
- **Thinking separation**: leading `*Thinking...*` reasoning blocks go in `thinking_md` and are excluded from `content_md` so FTS5 search stays clean.
- **Deterministic `content_hash`**: `sha256` hex of `"\n---\n".join(f"{role}:{re.sub(r'\\s+', ' ', content_md).strip()}")`.
