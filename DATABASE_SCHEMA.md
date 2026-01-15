# MEDFindR Chat Database Schema

This document describes the SQLite schema used by the Chainlit data layer in MEDFindR. It includes table structures, column meanings, and relationships. Use `medfindr/db_setup.py` to (re)create tables for a fresh environment.

## Overview
- Engine: SQLite
- Default file: `database/medfindr_chat.db`
- Managed by: Chainlit SQLAlchemy data layer

## Relationships (high level)
- `users (1) — (M) threads`
- `threads (1) — (M) steps`
- `threads (1) — (M) elements`
- `steps (1) — (M) feedbacks`

---

## Table: users
Stores end-user identities that interact with the app.

Columns:
- `id` TEXT PRIMARY KEY
  - Internal unique identifier for the user.
- `identifier` TEXT UNIQUE NOT NULL
  - Login or external identifier (e.g., username or email). Must be unique.
- `createdAt` TEXT NOT NULL
  - ISO8601 timestamp of when the user was created.
- `metadata` TEXT
  - Optional JSON-encoded metadata about the user.

---

## Table: threads
Represents a chat session (a conversation thread) belonging to a user.

Columns:
- `id` TEXT PRIMARY KEY
  - Unique identifier for the thread.
- `createdAt` TEXT NOT NULL
  - ISO8601 timestamp when the thread was created.
- `userId` TEXT
  - FK → `users.id`. Owner of the thread.
- `name` TEXT
  - Optional display name of the thread.
- `userIdentifier` TEXT
  - Cached user identifier for convenience/reporting.
- `tags` TEXT
  - Optional JSON-encoded tags.
- `metadata` TEXT
  - Optional JSON-encoded metadata.

Foreign Keys:
- `FOREIGN KEY (userId) REFERENCES users (id)`

---

## Table: steps
Represents a single message or step in a thread. Includes both user and assistant messages and their metadata.

Columns:
- `id` TEXT PRIMARY KEY
  - Unique step/message identifier.
- `createdAt` TEXT NOT NULL
  - ISO8601 timestamp when the step was created.
- `threadId` TEXT
  - FK → `threads.id`. The parent thread.
- `type` TEXT
  - Step type (e.g., `user_message`, `assistant_message`, `tool` etc.).
- `name` TEXT
  - Step/display name.
- `output` TEXT
  - Rendered message content for assistant or tool responses.
- `metadata` TEXT
  - Optional JSON-encoded metadata.
- `parentId` TEXT
  - Optional parent step (for threaded/child steps).
- `streaming` BOOLEAN
  - Whether the assistant output was streamed.
- `input` TEXT
  - Raw input payload for steps that accept input (e.g., LLM calls, tools).
- `isError` BOOLEAN
  - Whether the step resulted in an error.
- `start` TEXT
  - ISO8601 start timestamp for the step execution.
- `end` TEXT
  - ISO8601 end timestamp for the step execution.
- `defaultOpen` BOOLEAN
  - UI hint: whether the step should render expanded by default.
- `showInput` TEXT
  - UI hint/flag to display input payload in the UI.
- `generation` TEXT
  - Optional JSON-encoded LLM generation detail.
- `waitForAnswer` BOOLEAN
  - Whether the UI should wait for user input after this step.
- `tags` TEXT
  - Optional JSON-encoded tags.
- `language` TEXT
  - Optional language code for the step content.

Foreign Keys:
- `FOREIGN KEY (threadId) REFERENCES threads (id)`

---

## Table: elements
Stores UI elements (attachments, images, files) associated with a thread or a step.

Columns:
- `id` TEXT PRIMARY KEY
  - Unique element identifier.
- `threadId` TEXT
  - FK → `threads.id`. Associated thread.
- `type` TEXT
  - Element type (e.g., `image`, `file`, etc.).
- `chainlitKey` TEXT
  - Internal Chainlit reference key.
- `url` TEXT
  - URL to the element if applicable.
- `objectKey` TEXT
  - Storage object key where a file is stored.
- `name` TEXT
  - Display name of the element.
- `display` TEXT
  - Display hint for the UI.
- `size` INTEGER
  - Size in bytes if file-like.
- `language` TEXT
  - Optional language code.
- `page` INTEGER
  - Page number for paginated elements (e.g., PDF page).
- `forId` TEXT
  - Optional association to a step.
- `mime` TEXT
  - MIME type.
- `props` TEXT
  - Optional JSON-encoded properties.

Foreign Keys:
- `FOREIGN KEY (threadId) REFERENCES threads (id)`

---

## Table: feedbacks
Stores user feedback on steps (e.g., thumbs up/down or rating).

Columns:
- `id` TEXT PRIMARY KEY
  - Unique feedback entry identifier.
- `forId` TEXT
  - FK → `steps.id`. The step being rated.
- `value` TEXT
  - Feedback value (e.g., `like`, `dislike`, numeric score).
- `comment` TEXT
  - Optional free-text comment.

Foreign Keys:
- `FOREIGN KEY (forId) REFERENCES steps (id)`

---

## Initialization Script
Use Alembic to manage schema. Apply the current schema with:

```bash
alembic upgrade head
```

Environment variables:
- `DATABASE_URL` (optional) — overrides DB path. For async Chainlit runtime: `sqlite+aiosqlite:///database/medfindr_chat.db`. Alembic will convert to a sync URL automatically.

## Notes
- Timestamps are stored as TEXT (ISO8601 strings) for portability.
- JSON fields (`metadata`, `tags`, `generation`, `props`) are stored as TEXT. Applications should parse/serialize JSON at the edges.
- Foreign keys are declared but enforcement depends on SQLite pragma settings. If needed, enable FK checks with `PRAGMA foreign_keys = ON;` after connecting.
