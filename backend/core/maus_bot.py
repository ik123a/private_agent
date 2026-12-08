"""OpenMausBot / MausBot capabilities: Bot contacts, Departments/Channels, Auto-routing, Permission Broker, Webhook Triggers & Playbooks."""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import re
import secrets
import sqlite3
import time
import uuid
from contextlib import closing
from pathlib import Path
from typing import Any

from backend.core import paths as core_paths
from backend.core.credentials import load_settings
from backend.core.provider_policy import DEFAULT_NVIDIA_CHAT_MODEL

try:
    import yaml  # type: ignore
except ImportError:  # pragma: no cover - lightweight YAML fallback used if PyYAML missing
    yaml = None

DEFAULT_LOCAL_BOT_MODEL = "ollama/qwen2.5:3b"
DEFAULT_DECISION_MODEL = "ollama/qwen2.5:3b"
BUILTIN_BOT_IDS = frozenset({"chief", "coder", "researcher"})
CHANNEL_KINDS = {"dm", "group"}
RESPONDER_RULES = {"lead", "mentions_only", "auto"}
COMPUTER_MODES = {"host_workspace", "isolated_sandbox", "browser_viewport", "none", "local", "docker", "ssh", "cloud"}
ACCESS_MODES = {"ask", "full_access", "read_only"}
RESPONDER_MODES = {"manual", "mention", "auto", "lead", "mentions_only"}
VOICE_PROVIDERS = {"browser", "none", "sapi", "openai", "elevenlabs"}


def load_chief_of_staff_persona() -> str:
    builtin = core_paths.PROJECT_ROOT / "backend" / "bots" / "builtin" / "chief_of_staff.md"
    if builtin.is_file():
        return builtin.read_text(encoding="utf-8").strip()
    return (
        "You are the Chief of Staff (@chief). Plan and delegate unaddressed group tasks to member bots "
        "and return one consolidated answer with a Who did what section."
    )


def _infer_provider(model_id: str | None) -> str:
    raw = (model_id or DEFAULT_LOCAL_BOT_MODEL).strip()
    if "/" in raw:
        return raw.split("/", 1)[0].lower()
    return "ollama"


def _norm_responder_rule(mode: str | None) -> str:
    val = (mode or "auto").strip().lower()
    if val in ("manual", "lead"):
        return "lead"
    if val in ("mention", "mentions_only"):
        return "mentions_only"
    return "auto"


def _legacy_responder_mode(rule: str | None) -> str:
    val = (rule or "auto").strip().lower()
    if val in ("lead", "manual"):
        return "manual"
    if val in ("mentions_only", "mention"):
        return "mention"
    return "auto"

_BOT_PALETTE = [
    "#818cf8",  # indigo
    "#10b981",  # emerald
    "#38bdf8",  # sky
    "#f59e0b",  # amber
    "#ec4899",  # pink
    "#a78bfa",  # violet
    "#2dd4bf",  # teal
]

_SECRET_PATTERNS = [
    re.compile(r"\bnvapi-[A-Za-z0-9_-]{12,}\b"),
    re.compile(r"\bsk-(?:proj-|ant-)?[A-Za-z0-9_-]{16,}\b"),
    re.compile(r"\b(?:ghp|gho|ghu|ghs)_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{12,}\b"),
    re.compile(r"\bmaus_wh_[A-Za-z0-9_-]{12,}\b"),
    re.compile(r"Bearer\s+[A-Za-z0-9._\-]{16,}", re.IGNORECASE),
    re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----"),
]


def scrub_secrets(text: str) -> tuple[str, int]:
    """Redact API keys, tokens, and private key blocks before sharing/importing templates."""
    if not text:
        return "", 0
    redacted_count = 0
    cleaned = text
    for pattern in _SECRET_PATTERNS:
        cleaned, hits = pattern.subn("[REDACTED_SECRET]", cleaned)
        redacted_count += hits
    return cleaned, redacted_count


def _slugify(raw: str, fallback: str = "bot") -> str:
    slug = re.sub(r"[^a-z0-9_-]+", "-", (raw or "").strip().lower()).strip("-_")
    return (slug[:32] or fallback)


def _initials(name: str) -> str:
    parts = [p for p in re.split(r"[\s_-]+", (name or "").strip()) if p]
    if not parts:
        return "MB"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[1][0]).upper()


def _parse_frontmatter(markdown_text: str) -> tuple[dict[str, Any], str]:
    """Parse YAML frontmatter from BotMRR Markdown v2 (`--- ... ---`)."""
    raw = (markdown_text or "").lstrip("\ufeff")
    if not raw.startswith("---"):
        return {}, raw.strip()
    match = re.match(r"^---\s*\r?\n([\s\S]*?)\r?\n---\s*(?:\r?\n([\s\S]*))?$", raw)
    if not match:
        return {}, raw.strip()
    yaml_block, body = match.group(1), (match.group(2) or "").strip()
    if yaml is not None:
        loaded = yaml.safe_load(yaml_block)
        return (loaded if isinstance(loaded, dict) else {}), body
    # Minimal indented key-value fallback when PyYAML is absent
    data: dict[str, Any] = {}
    current_key: str | None = None
    for line in yaml_block.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.startswith("  - ") and current_key:
            data.setdefault(current_key, [])
            if isinstance(data[current_key], list):
                item_text = line[4:].strip()
                if ":" in item_text:
                    k, v = item_text.split(":", 1)
                    data[current_key].append({k.strip(): v.strip().strip("'\"")})
                else:
                    data[current_key].append(item_text.strip("'\""))
        elif ":" in line and not line.startswith(" "):
            k, v = line.split(":", 1)
            key = k.strip()
            val = v.strip().strip("'\"")
            current_key = key
            if val == "":
                data[key] = []
            elif val.lower() in ("true", "false"):
                data[key] = val.lower() == "true"
            else:
                data[key] = val
    return data, body


def _dump_frontmatter(meta: dict[str, Any], body: str) -> str:
    if yaml is not None:
        header = yaml.safe_dump(meta, sort_keys=False, allow_unicode=True).strip()
    else:
        lines = []
        for key, value in meta.items():
            if isinstance(value, list):
                lines.append(f"{key}:")
                for item in value:
                    if isinstance(item, dict):
                        first = True
                        for ik, iv in item.items():
                            prefix = "  - " if first else "    "
                            first = False
                            lines.append(f"{prefix}{ik}: {json.dumps(iv)}")
                    else:
                        lines.append(f"  - {json.dumps(item)}")
            else:
                lines.append(f"{key}: {json.dumps(value)}")
        header = "\n".join(lines)
    return f"---\n{header}\n---\n\n{body.strip()}\n"


class MausBotStore:
    """SQLite persistence for MausBot contacts, departments/channels, approvals, and triggers."""

    def __init__(self, db_path: str | Path | None = None):
        self._explicit_path = Path(db_path) if db_path else None
        self._initialized: set[str] = set()

    def resolved_path(self) -> Path:
        if self._explicit_path is not None:
            return self._explicit_path
        env_dir = os.getenv("PRIVATE_AGENT_DATA_DIR")
        base_dir = Path(env_dir) if env_dir else Path(core_paths.DATA_DIR)
        return base_dir / "mausbot.sqlite3"

    def _connect(self) -> sqlite3.Connection:
        db_file = self.resolved_path()
        db_file.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(db_file), timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        key = str(db_file.resolve())
        if key not in self._initialized:
            self._init_schema(conn)
            self._initialized.add(key)
        return conn

    def _init_schema(self, conn: sqlite3.Connection) -> None:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS contexts (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                icon TEXT NOT NULL DEFAULT '',
                created_at REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS bots (
                id TEXT PRIMARY KEY,
                slug TEXT UNIQUE NOT NULL,
                handle TEXT DEFAULT '',
                name TEXT NOT NULL,
                avatar TEXT DEFAULT '',
                tagline TEXT NOT NULL DEFAULT '',
                color TEXT NOT NULL DEFAULT '#818cf8',
                avatar_initials TEXT NOT NULL DEFAULT 'MB',
                provider TEXT NOT NULL DEFAULT 'ollama',
                model_id TEXT NOT NULL,
                routing_policy TEXT NOT NULL DEFAULT 'local_only',
                instructions TEXT NOT NULL DEFAULT '',
                persona_md TEXT NOT NULL DEFAULT '',
                working_folder TEXT NOT NULL DEFAULT '',
                computer_mode TEXT NOT NULL DEFAULT 'host_workspace',
                computer_backend TEXT NOT NULL DEFAULT 'host_workspace',
                access_mode TEXT NOT NULL DEFAULT 'ask',
                enabled_toolsets TEXT NOT NULL DEFAULT '[]',
                enabled_connectors TEXT NOT NULL DEFAULT '[]',
                voice_provider TEXT NOT NULL DEFAULT 'browser',
                voice_profile TEXT NOT NULL DEFAULT 'browser',
                memory_notes TEXT NOT NULL DEFAULT '',
                pinned INTEGER NOT NULL DEFAULT 0,
                hidden INTEGER NOT NULL DEFAULT 0,
                muted INTEGER NOT NULL DEFAULT 0,
                unread_count INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'idle',
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS channels (
                id TEXT PRIMARY KEY,
                slug TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                kind TEXT NOT NULL DEFAULT 'group',
                context_id TEXT NOT NULL DEFAULT 'work',
                department TEXT NOT NULL DEFAULT 'Workspace',
                instructions TEXT NOT NULL DEFAULT '',
                shared_instructions_md TEXT NOT NULL DEFAULT '',
                working_dir TEXT NOT NULL DEFAULT '',
                working_folder TEXT NOT NULL DEFAULT '',
                member_bot_ids TEXT NOT NULL DEFAULT '[]',
                lead_bot_id TEXT NOT NULL DEFAULT '',
                responder_mode TEXT NOT NULL DEFAULT 'auto',
                responder_rule TEXT NOT NULL DEFAULT 'auto',
                pinned INTEGER NOT NULL DEFAULT 0,
                archived INTEGER NOT NULL DEFAULT 0,
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS channel_members (
                channel_id TEXT NOT NULL,
                bot_id TEXT NOT NULL,
                PRIMARY KEY (channel_id, bot_id)
            );

            CREATE TABLE IF NOT EXISTS channel_messages (
                id TEXT PRIMARY KEY,
                channel_id TEXT NOT NULL,
                author_type TEXT NOT NULL,
                author_id TEXT NOT NULL,
                run_id TEXT DEFAULT NULL,
                body_md TEXT NOT NULL,
                attachments TEXT NOT NULL DEFAULT '[]',
                created_at REAL NOT NULL,
                read_at REAL DEFAULT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_channel_messages_chan
                ON channel_messages(channel_id, created_at);

            CREATE TABLE IF NOT EXISTS maus_messages (
                id TEXT PRIMARY KEY,
                thread_key TEXT NOT NULL,
                role TEXT NOT NULL,
                bot_id TEXT DEFAULT NULL,
                sender_name TEXT NOT NULL,
                sender_color TEXT NOT NULL DEFAULT '#818cf8',
                model_id TEXT DEFAULT NULL,
                content TEXT NOT NULL,
                card_type TEXT DEFAULT NULL,
                card_payload TEXT DEFAULT NULL,
                created_at REAL NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_maus_messages_thread
                ON maus_messages(thread_key, created_at);

            CREATE TABLE IF NOT EXISTS maus_approvals (
                id TEXT PRIMARY KEY,
                bot_id TEXT NOT NULL,
                channel_id TEXT DEFAULT NULL,
                thread_key TEXT NOT NULL,
                action_kind TEXT NOT NULL DEFAULT 'shell',
                action_signature TEXT NOT NULL DEFAULT '',
                title TEXT NOT NULL,
                detail TEXT NOT NULL DEFAULT '',
                payload TEXT NOT NULL DEFAULT '{}',
                status TEXT NOT NULL DEFAULT 'pending',
                answer TEXT DEFAULT NULL,
                created_at REAL NOT NULL,
                resolved_at REAL DEFAULT NULL
            );

            CREATE TABLE IF NOT EXISTS maus_allow_rules (
                bot_id TEXT NOT NULL,
                action_signature TEXT NOT NULL,
                created_at REAL NOT NULL,
                PRIMARY KEY (bot_id, action_signature)
            );

            CREATE TABLE IF NOT EXISTS maus_triggers (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                kind TEXT NOT NULL DEFAULT 'schedule',
                bot_id TEXT NOT NULL,
                channel_id TEXT DEFAULT NULL,
                prompt TEXT NOT NULL,
                interval_minutes INTEGER NOT NULL DEFAULT 60,
                weekdays TEXT NOT NULL DEFAULT '[]',
                enabled INTEGER NOT NULL DEFAULT 1,
                webhook_slug TEXT UNIQUE DEFAULT NULL,
                webhook_secret_hash TEXT DEFAULT NULL,
                last_run_at REAL DEFAULT NULL,
                next_run_at REAL DEFAULT NULL,
                run_count INTEGER NOT NULL DEFAULT 0,
                created_at REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS maus_trigger_runs (
                id TEXT PRIMARY KEY,
                trigger_id TEXT NOT NULL,
                source TEXT NOT NULL,
                status TEXT NOT NULL,
                summary TEXT NOT NULL DEFAULT '',
                payload_excerpt TEXT NOT NULL DEFAULT '',
                created_at REAL NOT NULL
            );
            """
        )
        # Migrate existing v0/v1 databases safely before bumping PRAGMA user_version = 2
        self._migrate_v2(conn)
        if conn.execute("SELECT COUNT(*) FROM contexts").fetchone()[0] == 0:
            now = time.time()
            conn.execute("INSERT OR IGNORE INTO contexts(id, name, icon, created_at) VALUES (?, ?, ?, ?)", ("work", "Work", "briefcase", now))
            conn.execute("INSERT OR IGNORE INTO contexts(id, name, icon, created_at) VALUES (?, ?, ?, ?)", ("personal", "Personal", "user", now))
        # Seed defaults only when bots table is empty
        count = conn.execute("SELECT COUNT(*) FROM bots").fetchone()[0]
        if count == 0:
            self._seed_defaults(conn)
        self._sync_channel_members(conn)
        conn.execute("PRAGMA user_version = 2")
        conn.commit()

    def _migrate_v2(self, conn: sqlite3.Connection) -> None:
        bot_cols = {r[1] for r in conn.execute("PRAGMA table_info(bots)").fetchall()}
        for col, ddl in (
            ("handle", "TEXT DEFAULT ''"),
            ("avatar", "TEXT DEFAULT ''"),
            ("provider", "TEXT NOT NULL DEFAULT 'ollama'"),
            ("routing_policy", "TEXT NOT NULL DEFAULT 'local_only'"),
            ("persona_md", "TEXT NOT NULL DEFAULT ''"),
            ("working_folder", "TEXT NOT NULL DEFAULT ''"),
            ("computer_backend", "TEXT NOT NULL DEFAULT 'host_workspace'"),
            ("enabled_toolsets", "TEXT NOT NULL DEFAULT '[]'"),
            ("enabled_connectors", "TEXT NOT NULL DEFAULT '[]'"),
            ("voice_profile", "TEXT NOT NULL DEFAULT 'browser'"),
            ("hidden", "INTEGER NOT NULL DEFAULT 0"),
        ):
            if col not in bot_cols:
                conn.execute(f"ALTER TABLE bots ADD COLUMN {col} {ddl}")
        conn.execute("UPDATE bots SET handle = slug WHERE COALESCE(handle, '') = ''")
        conn.execute("UPDATE bots SET persona_md = instructions WHERE COALESCE(persona_md, '') = ''")
        conn.execute("UPDATE bots SET computer_backend = computer_mode WHERE COALESCE(computer_backend, '') = ''")
        conn.execute("UPDATE bots SET voice_profile = voice_provider WHERE COALESCE(voice_profile, '') = ''")

        ch_cols = {r[1] for r in conn.execute("PRAGMA table_info(channels)").fetchall()}
        for col, ddl in (
            ("kind", "TEXT NOT NULL DEFAULT 'group'"),
            ("context_id", "TEXT NOT NULL DEFAULT 'work'"),
            ("shared_instructions_md", "TEXT NOT NULL DEFAULT ''"),
            ("working_folder", "TEXT NOT NULL DEFAULT ''"),
            ("responder_rule", "TEXT NOT NULL DEFAULT 'auto'"),
        ):
            if col not in ch_cols:
                conn.execute(f"ALTER TABLE channels ADD COLUMN {col} {ddl}")
        conn.execute("UPDATE channels SET shared_instructions_md = instructions WHERE COALESCE(shared_instructions_md, '') = ''")
        conn.execute("UPDATE channels SET working_folder = working_dir WHERE COALESCE(working_folder, '') = ''")

    def _sync_channel_members(self, conn: sqlite3.Connection) -> None:
        rows = conn.execute("SELECT id, member_bot_ids FROM channels").fetchall()
        for row in rows:
            try:
                members = json.loads(row["member_bot_ids"] or "[]")
            except ValueError:
                members = []
            for bid in members:
                if conn.execute("SELECT 1 FROM bots WHERE id=?", (bid,)).fetchone():
                    conn.execute(
                        "INSERT OR IGNORE INTO channel_members(channel_id, bot_id) VALUES (?, ?)",
                        (row["id"], bid),
                    )

    def _seed_defaults(self, conn: sqlite3.Connection) -> None:
        now = time.time()
        chief_persona = load_chief_of_staff_persona()
        default_bots = [
            (
                "chief",
                "chief",
                "Chief of Staff",
                "Coordinates teammates, plans sprints, and routes questions",
                "#818cf8",
                "CS",
                DEFAULT_LOCAL_BOT_MODEL,
                chief_persona,
                "host_workspace",
                "ask",
                "browser",
                "Role: Workspace coordinator and lead triage responder.",
                1,
            ),
            (
                "coder",
                "coder",
                "Codex Builder",
                "Writes, patches, tests, and debugs workspace code",
                "#10b981",
                "CB",
                DEFAULT_LOCAL_BOT_MODEL,
                "You are Codex Builder, a senior engineer focused on minimal diffs, patch_file edits, and real test verification.",
                "host_workspace",
                "ask",
                "browser",
                "Focus: Python, FastAPI, JS/HTML/CSS, pytest & Playwright verification.",
                1,
            ),
            (
                "researcher",
                "researcher",
                "Deep Analyst",
                "Researches files, benchmarks models, and verifies claims",
                "#38bdf8",
                "DA",
                DEFAULT_LOCAL_BOT_MODEL,
                "You are Deep Analyst. Search files carefully, cite exact evidence, and never guess unverified claims.",
                "isolated_sandbox",
                "read_only",
                "browser",
                "Focus: Read-only evidence gathering and comparative technical research.",
                0,
            ),
        ]
        for row in default_bots:
            conn.execute(
                """
                INSERT INTO bots(
                    id, slug, handle, name, avatar, tagline, color, avatar_initials,
                    provider, model_id, routing_policy, instructions, persona_md,
                    computer_mode, computer_backend, access_mode, voice_provider,
                    voice_profile, memory_notes, pinned, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    row[0], row[1], row[1], row[2], row[5], row[3], row[4], row[5],
                    _infer_provider(row[6]), row[6], "local_only", row[7], row[7],
                    row[8], row[8], row[9], row[10], row[10], row[11], row[12], now, now,
                ),
            )

        default_channels = [
            (
                "general",
                "general",
                "#general",
                "group",
                "work",
                "Workspace",
                "General collaborative room. Auto routing dispatches to @chief, @coder, or @researcher.",
                "",
                json.dumps(["chief", "coder", "researcher"]),
                "chief",
                "auto",
                "auto",
                1,
            ),
            (
                "engineering",
                "engineering",
                "#engineering",
                "group",
                "work",
                "Engineering",
                "Implementation & code review channel. Mention @coder or @researcher for targeted runs.",
                "",
                json.dumps(["coder", "researcher"]),
                "coder",
                "mention",
                "mentions_only",
                0,
            ),
        ]
        for ch in default_channels:
            conn.execute(
                """
                INSERT INTO channels(
                    id, slug, name, kind, context_id, department, instructions,
                    shared_instructions_md, working_dir, working_folder,
                    member_bot_ids, lead_bot_id, responder_mode, responder_rule,
                    pinned, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    ch[0], ch[1], ch[2], ch[3], ch[4], ch[5], ch[6], ch[6],
                    ch[7], ch[7], ch[8], ch[9], ch[10], ch[11], ch[12], now, now,
                ),
            )
            for bid in json.loads(ch[8]):
                conn.execute("INSERT OR IGNORE INTO channel_members(channel_id, bot_id) VALUES (?, ?)", (ch[0], bid))

    @staticmethod
    def _bot_row(row: sqlite3.Row, workspace_routing: str | None) -> dict[str, Any]:
        def _json_list(val: Any) -> list[str]:
            try:
                loaded = json.loads(val or "[]")
                return loaded if isinstance(loaded, list) else []
            except (ValueError, TypeError):
                return []

        model_id = row["model_id"]
        provider = row["provider"] or _infer_provider(model_id)
        routing_policy = row["routing_policy"] or "local_only"
        if (workspace_routing == "nvidia_only" and row["id"] in BUILTIN_BOT_IDS
                and provider == "ollama" and model_id == DEFAULT_LOCAL_BOT_MODEL
                and routing_policy == "local_only"):
            provider, model_id, routing_policy = "nvidia", DEFAULT_NVIDIA_CHAT_MODEL, "nvidia_only"
        return {
            "id": row["id"],
            "slug": row["slug"],
            "handle": row["handle"] or row["slug"],
            "name": row["name"],
            "avatar": row["avatar"] or row["avatar_initials"],
            "tagline": row["tagline"],
            "color": row["color"],
            "avatar_initials": row["avatar_initials"],
            "provider": provider,
            "model_id": model_id,
            "routing_policy": routing_policy,
            "instructions": row["instructions"],
            "persona_md": row["persona_md"] or row["instructions"],
            "working_folder": row["working_folder"] or "",
            "computer_mode": row["computer_mode"],
            "computer_backend": row["computer_backend"] or row["computer_mode"],
            "access_mode": row["access_mode"],
            "enabled_toolsets": _json_list(row["enabled_toolsets"]),
            "enabled_connectors": _json_list(row["enabled_connectors"]),
            "voice_provider": row["voice_provider"],
            "voice_profile": row["voice_profile"] or row["voice_provider"],
            "memory_notes": row["memory_notes"],
            "pinned": bool(row["pinned"]),
            "hidden": bool(row["hidden"]),
            "muted": bool(row["muted"]),
            "unread_count": int(row["unread_count"]),
            "status": row["status"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    @staticmethod
    def _channel_row(row: sqlite3.Row) -> dict[str, Any]:
        try:
            members = json.loads(row["member_bot_ids"] or "[]")
        except ValueError:
            members = []
        rule = row["responder_rule"] or _norm_responder_rule(row["responder_mode"])
        return {
            "id": row["id"],
            "slug": row["slug"],
            "name": row["name"],
            "kind": row["kind"] or "group",
            "context_id": row["context_id"] or "work",
            "department": row["department"],
            "instructions": row["instructions"],
            "shared_instructions_md": row["shared_instructions_md"] or row["instructions"],
            "working_dir": row["working_dir"],
            "working_folder": row["working_folder"] or row["working_dir"],
            "member_bot_ids": members if isinstance(members, list) else [],
            "lead_bot_id": row["lead_bot_id"],
            "responder_mode": row["responder_mode"],
            "responder_rule": rule,
            "pinned": bool(row["pinned"]),
            "archived": bool(row["archived"]),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    # --- Contexts API ---
    def list_contexts(self) -> list[dict[str, Any]]:
        with closing(self._connect()) as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM contexts ORDER BY created_at ASC").fetchall()]

    def create_context(self, name: str, icon: str = "folder") -> dict[str, Any]:
        clean = (name or "").strip()
        if not clean:
            raise ValueError("Context name is required.")
        cid = _slugify(clean, "ctx")
        now = time.time()
        with closing(self._connect()) as conn, conn:
            if conn.execute("SELECT 1 FROM contexts WHERE id=?", (cid,)).fetchone():
                cid = f"{cid}-{uuid.uuid4().hex[:4]}"
            conn.execute("INSERT INTO contexts(id, name, icon, created_at) VALUES (?, ?, ?, ?)", (cid, clean, icon or "folder", now))
            row = conn.execute("SELECT * FROM contexts WHERE id=?", (cid,)).fetchone()
            return dict(row)

    def update_context(self, context_id: str, name: str, icon: str | None = None) -> dict[str, Any]:
        with closing(self._connect()) as conn, conn:
            row = conn.execute("SELECT * FROM contexts WHERE id=?", (context_id,)).fetchone()
            if not row:
                raise KeyError("Context not found.")
            conn.execute(
                "UPDATE contexts SET name = ?, icon = ? WHERE id = ?",
                ((name or row["name"]).strip(), icon if icon is not None else row["icon"], context_id),
            )
            return dict(conn.execute("SELECT * FROM contexts WHERE id=?", (context_id,)).fetchone())

    def delete_context(self, context_id: str) -> bool:
        if context_id == "work":
            raise ValueError("Default Work context cannot be deleted.")
        with closing(self._connect()) as conn, conn:
            conn.execute("UPDATE channels SET context_id = 'work' WHERE context_id = ?", (context_id,))
            cur = conn.execute("DELETE FROM contexts WHERE id = ?", (context_id,))
            return cur.rowcount > 0

    # --- Bots API ---
    def list_bots(self, include_hidden: bool = False) -> list[dict[str, Any]]:
        workspace_routing = load_settings().get("settingRoutingPolicy")
        with closing(self._connect()) as conn:
            sql = "SELECT * FROM bots"
            if not include_hidden:
                sql += " WHERE hidden = 0"
            sql += " ORDER BY pinned DESC, created_at ASC"
            rows = conn.execute(sql).fetchall()
            return [self._bot_row(r, workspace_routing) for r in rows]

    def get_bot(self, bot_id_or_slug: str) -> dict[str, Any] | None:
        key = (bot_id_or_slug or "").strip().lstrip("@").lower()
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM bots WHERE lower(id) = ? OR lower(slug) = ? OR lower(handle) = ?",
                (key, key, key),
            ).fetchone()
            return self._bot_row(row, load_settings().get("settingRoutingPolicy")) if row else None

    def create_bot(
        self,
        *,
        name: str,
        slug: str | None = None,
        handle: str | None = None,
        avatar: str = "",
        tagline: str = "",
        color: str | None = None,
        provider: str | None = None,
        model_id: str | None = None,
        routing_policy: str = "local_only",
        instructions: str = "",
        persona_md: str = "",
        working_folder: str = "",
        computer_mode: str = "host_workspace",
        computer_backend: str | None = None,
        access_mode: str = "ask",
        enabled_toolsets: list[str] | None = None,
        enabled_connectors: list[str] | None = None,
        voice_provider: str = "browser",
        voice_profile: str | None = None,
        memory_notes: str = "",
        pinned: bool = False,
        hidden: bool = False,
    ) -> dict[str, Any]:
        clean_name = (name or "").strip()
        if not clean_name:
            raise ValueError("Bot name is required.")
        chosen_computer = computer_backend or computer_mode
        if chosen_computer not in COMPUTER_MODES:
            raise ValueError(f"Unsupported computer_mode: {chosen_computer}")
        if access_mode not in ACCESS_MODES:
            raise ValueError(f"Unsupported access_mode: {access_mode}")
        chosen_voice = voice_profile or voice_provider
        if chosen_voice not in VOICE_PROVIDERS:
            chosen_voice = "browser"

        if not model_id:
            model_id = (DEFAULT_NVIDIA_CHAT_MODEL if load_settings().get("settingRoutingPolicy") == "nvidia_only"
                        else DEFAULT_LOCAL_BOT_MODEL)
        chosen_model = model_id.strip()
        chosen_provider = (provider or _infer_provider(chosen_model)).strip().lower()
        chosen_policy = (routing_policy or "local_only").strip()
        if chosen_provider != "ollama" and chosen_policy == "local_only":
            chosen_policy = "nvidia_only" if chosen_provider == "nvidia" else "balanced"
        chosen_persona = (persona_md or instructions or "").strip()

        base_slug = _slugify(handle or slug or clean_name, "bot")
        now = time.time()
        with closing(self._connect()) as conn, conn:
            existing_slugs = {
                r[0] for r in conn.execute("SELECT slug FROM bots").fetchall()
            }
            unique_slug = base_slug
            suffix = 2
            while unique_slug in existing_slugs:
                unique_slug = f"{base_slug[:26]}-{suffix}"
                suffix += 1
            bot_id = unique_slug if conn.execute("SELECT 1 FROM bots WHERE id=?", (unique_slug,)).fetchone() is None else f"{unique_slug}-{uuid.uuid4().hex[:4]}"
            chosen_color = color or _BOT_PALETTE[len(existing_slugs) % len(_BOT_PALETTE)]
            initials = _initials(clean_name)
            chosen_avatar = (avatar or initials).strip()
            conn.execute(
                """
                INSERT INTO bots(
                    id, slug, handle, name, avatar, tagline, color, avatar_initials,
                    provider, model_id, routing_policy, instructions, persona_md,
                    working_folder, computer_mode, computer_backend, access_mode,
                    enabled_toolsets, enabled_connectors, voice_provider, voice_profile,
                    memory_notes, pinned, hidden, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    bot_id,
                    unique_slug,
                    unique_slug,
                    clean_name,
                    chosen_avatar,
                    tagline.strip(),
                    chosen_color,
                    initials,
                    chosen_provider,
                    chosen_model,
                    chosen_policy,
                    chosen_persona,
                    chosen_persona,
                    working_folder.strip(),
                    chosen_computer,
                    chosen_computer,
                    access_mode,
                    json.dumps(list(enabled_toolsets or [])),
                    json.dumps(list(enabled_connectors or [])),
                    chosen_voice,
                    chosen_voice,
                    memory_notes.strip(),
                    1 if pinned else 0,
                    1 if hidden else 0,
                    now,
                    now,
                ),
            )
        bot = self.get_bot(bot_id)
        assert bot is not None
        return bot

    def update_bot(self, bot_id: str, patch: dict[str, Any]) -> dict[str, Any]:
        existing = self.get_bot(bot_id)
        if not existing:
            raise KeyError("Bot not found.")
        allowed = {
            "name",
            "avatar",
            "tagline",
            "color",
            "provider",
            "model_id",
            "routing_policy",
            "instructions",
            "persona_md",
            "working_folder",
            "computer_mode",
            "computer_backend",
            "access_mode",
            "enabled_toolsets",
            "enabled_connectors",
            "voice_provider",
            "voice_profile",
            "memory_notes",
            "pinned",
            "hidden",
            "muted",
            "unread_count",
            "status",
        }
        updates: dict[str, Any] = {}
        for k, v in (patch or {}).items():
            if k not in allowed:
                continue
            if k in ("computer_mode", "computer_backend"):
                if v not in COMPUTER_MODES:
                    raise ValueError(f"Unsupported computer_mode: {v}")
                updates["computer_mode"] = v
                updates["computer_backend"] = v
            elif k == "access_mode":
                if v not in ACCESS_MODES:
                    raise ValueError(f"Unsupported access_mode: {v}")
                updates[k] = v
            elif k in ("voice_provider", "voice_profile"):
                if v not in VOICE_PROVIDERS:
                    raise ValueError(f"Unsupported voice_provider: {v}")
                updates["voice_provider"] = v
                updates["voice_profile"] = v
            elif k in ("instructions", "persona_md"):
                updates["instructions"] = str(v)
                updates["persona_md"] = str(v)
            elif k in ("enabled_toolsets", "enabled_connectors"):
                updates[k] = json.dumps(list(v or []))
            elif k in ("pinned", "hidden", "muted"):
                updates[k] = 1 if v else 0
            else:
                updates[k] = v
        if "model_id" in updates and "provider" not in updates:
            updates["provider"] = _infer_provider(str(updates["model_id"]))
        if "model_id" in updates and "routing_policy" not in updates:
            provider = updates["provider"]
            if provider == "nvidia" and existing["routing_policy"] in {"local_only", "nvidia_only"}:
                updates["routing_policy"] = "nvidia_only"
            elif provider != "nvidia" and existing["routing_policy"] == "nvidia_only":
                updates["routing_policy"] = "local_only" if provider == "ollama" else "selected_model"
        if "name" in updates and str(updates["name"]).strip():
            updates["name"] = str(updates["name"]).strip()
            updates["avatar_initials"] = _initials(updates["name"])
            if "avatar" not in updates:
                updates["avatar"] = updates["avatar_initials"]
        if not updates:
            return existing
        updates["updated_at"] = time.time()
        cols = ", ".join(f"{col} = ?" for col in updates.keys())
        vals = list(updates.values()) + [existing["id"]]
        with closing(self._connect()) as conn, conn:
            conn.execute(f"UPDATE bots SET {cols} WHERE id = ?", vals)
        updated = self.get_bot(existing["id"])
        assert updated is not None
        return updated

    def duplicate_bot(self, bot_id: str) -> dict[str, Any]:
        src = self.get_bot(bot_id)
        if not src:
            raise KeyError("Bot not found.")
        return self.create_bot(
            name=f"{src['name']} Copy",
            slug=f"{src['slug']}-copy",
            avatar=src["avatar"],
            tagline=src["tagline"],
            color=src["color"],
            provider=src["provider"],
            model_id=src["model_id"],
            routing_policy=src["routing_policy"],
            persona_md=src["persona_md"],
            working_folder=src["working_folder"],
            computer_mode=src["computer_mode"],
            access_mode=src["access_mode"],
            enabled_toolsets=src["enabled_toolsets"],
            enabled_connectors=src["enabled_connectors"],
            voice_provider=src["voice_provider"],
            memory_notes=src["memory_notes"],
            pinned=False,
        )

    def delete_bot(self, bot_id: str) -> bool:
        existing = self.get_bot(bot_id)
        if not existing:
            return False
        bid = existing["id"]
        with closing(self._connect()) as conn, conn:
            conn.execute("DELETE FROM bots WHERE id = ?", (bid,))
            conn.execute("DELETE FROM channel_members WHERE bot_id = ?", (bid,))
            conn.execute("DELETE FROM maus_allow_rules WHERE bot_id = ?", (bid,))
            conn.execute("DELETE FROM maus_triggers WHERE bot_id = ?", (bid,))
            # Scrub deleted bot from channels
            for ch in conn.execute("SELECT id, member_bot_ids, lead_bot_id FROM channels").fetchall():
                members = [m for m in json.loads(ch["member_bot_ids"] or "[]") if m != bid]
                lead = ch["lead_bot_id"] if ch["lead_bot_id"] != bid else (members[0] if members else "")
                conn.execute(
                    "UPDATE channels SET member_bot_ids = ?, lead_bot_id = ? WHERE id = ?",
                    (json.dumps(members), lead, ch["id"]),
                )
        return True

    def get_bot_workspace_dir(self, bot: dict[str, Any]) -> Path:
        if bot.get("working_folder"):
            wf = Path(bot["working_folder"])
            if wf.exists() and wf.is_dir():
                return wf
        if bot.get("computer_mode") == "isolated_sandbox":
            sb_dir = self.resolved_path().parent / "maus_sandboxes" / bot["id"]
            sb_dir.mkdir(parents=True, exist_ok=True)
            return sb_dir
        return Path(core_paths.workspace_root())

    # --- Departments & Channels ---
    def list_channels(self, include_archived: bool = False, context_id: str | None = None) -> list[dict[str, Any]]:
        with closing(self._connect()) as conn:
            clauses = []
            params: list[Any] = []
            if not include_archived:
                clauses.append("archived = 0")
            if context_id:
                clauses.append("context_id = ?")
                params.append(context_id)
            where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
            sql = f"SELECT * FROM channels{where} ORDER BY pinned DESC, department ASC, created_at ASC"
            return [self._channel_row(r) for r in conn.execute(sql, params).fetchall()]

    def get_channel(self, channel_id_or_slug: str) -> dict[str, Any] | None:
        key = (channel_id_or_slug or "").strip().lstrip("#").lower()
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM channels WHERE lower(id) = ? OR lower(slug) = ?",
                (key, key),
            ).fetchone()
            return self._channel_row(row) if row else None

    def create_channel(
        self,
        *,
        name: str,
        kind: str = "group",
        context_id: str = "work",
        department: str = "Workspace",
        instructions: str = "",
        shared_instructions_md: str = "",
        working_dir: str = "",
        working_folder: str = "",
        member_bot_ids: list[str] | None = None,
        lead_bot_id: str = "",
        responder_mode: str = "auto",
        responder_rule: str | None = None,
        pinned: bool = False,
    ) -> dict[str, Any]:
        raw_name = (name or "").strip()
        if not raw_name:
            raise ValueError("Channel name is required.")
        if kind not in CHANNEL_KINDS:
            raise ValueError(f"Unsupported channel kind: {kind}")
        display_name = raw_name if (raw_name.startswith("#") or kind == "dm") else f"#{raw_name}"
        rule = _norm_responder_rule(responder_rule or responder_mode)
        legacy_mode = _legacy_responder_mode(rule)
        bots = {b["id"]: b for b in self.list_bots(include_hidden=True)}
        members = [bid for bid in (member_bot_ids or []) if bid in bots]
        if not members and bots:
            members = [next(iter(bots.keys()))]
        lead = lead_bot_id if lead_bot_id in members else (members[0] if members else "")
        shared = (shared_instructions_md or instructions or "").strip()
        wdir = (working_folder or working_dir or "").strip()
        base_slug = _slugify(raw_name.lstrip("#"), "channel")
        now = time.time()
        with closing(self._connect()) as conn, conn:
            existing = {r[0] for r in conn.execute("SELECT slug FROM channels").fetchall()}
            unique_slug = base_slug
            idx = 2
            while unique_slug in existing:
                unique_slug = f"{base_slug[:26]}-{idx}"
                idx += 1
            cid = unique_slug
            conn.execute(
                """
                INSERT INTO channels(
                    id, slug, name, kind, context_id, department, instructions,
                    shared_instructions_md, working_dir, working_folder,
                    member_bot_ids, lead_bot_id, responder_mode, responder_rule,
                    pinned, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    cid,
                    unique_slug,
                    display_name,
                    kind,
                    (context_id or "work").strip(),
                    (department or "Workspace").strip(),
                    shared,
                    shared,
                    wdir,
                    wdir,
                    json.dumps(members),
                    lead,
                    legacy_mode,
                    rule,
                    1 if pinned else 0,
                    now,
                    now,
                ),
            )
            for bid in members:
                conn.execute("INSERT OR IGNORE INTO channel_members(channel_id, bot_id) VALUES (?, ?)", (cid, bid))
        ch = self.get_channel(cid)
        assert ch is not None
        return ch

    def update_channel(self, channel_id: str, patch: dict[str, Any]) -> dict[str, Any]:
        existing = self.get_channel(channel_id)
        if not existing:
            raise KeyError("Channel not found.")
        allowed = {
            "name",
            "kind",
            "context_id",
            "department",
            "instructions",
            "shared_instructions_md",
            "working_dir",
            "working_folder",
            "member_bot_ids",
            "lead_bot_id",
            "responder_mode",
            "responder_rule",
            "pinned",
            "archived",
        }
        updates: dict[str, Any] = {}
        new_members: list[str] | None = None
        for k, v in (patch or {}).items():
            if k not in allowed:
                continue
            if k == "kind" and v not in CHANNEL_KINDS:
                raise ValueError(f"Unsupported channel kind: {v}")
            if k in ("responder_mode", "responder_rule"):
                if v not in RESPONDER_MODES:
                    raise ValueError(f"Unsupported responder rule: {v}")
                rule = _norm_responder_rule(v)
                updates["responder_rule"] = rule
                updates["responder_mode"] = _legacy_responder_mode(rule)
            elif k in ("instructions", "shared_instructions_md"):
                updates["instructions"] = str(v)
                updates["shared_instructions_md"] = str(v)
            elif k in ("working_dir", "working_folder"):
                updates["working_dir"] = str(v)
                updates["working_folder"] = str(v)
            elif k == "member_bot_ids":
                new_members = list(v or [])
                updates[k] = json.dumps(new_members)
            elif k in ("pinned", "archived"):
                updates[k] = 1 if v else 0
            elif k == "name" and str(v).strip():
                nm = str(v).strip()
                updates[k] = nm if (nm.startswith("#") or existing["kind"] == "dm") else f"#{nm}"
            else:
                updates[k] = v
        if not updates:
            return existing
        updates["updated_at"] = time.time()
        cols = ", ".join(f"{col} = ?" for col in updates.keys())
        vals = list(updates.values()) + [existing["id"]]
        with closing(self._connect()) as conn, conn:
            conn.execute(f"UPDATE channels SET {cols} WHERE id = ?", vals)
            if new_members is not None:
                conn.execute("DELETE FROM channel_members WHERE channel_id = ?", (existing["id"],))
                for bid in new_members:
                    conn.execute("INSERT OR IGNORE INTO channel_members(channel_id, bot_id) VALUES (?, ?)", (existing["id"], bid))
        updated = self.get_channel(existing["id"])
        assert updated is not None
        return updated

    def delete_channel(self, channel_id: str) -> bool:
        existing = self.get_channel(channel_id)
        if not existing:
            return False
        with closing(self._connect()) as conn, conn:
            conn.execute("DELETE FROM channel_members WHERE channel_id = ?", (existing["id"],))
            conn.execute("DELETE FROM channel_messages WHERE channel_id = ?", (existing["id"],))
            conn.execute("DELETE FROM channels WHERE id = ?", (existing["id"],))
        return True

    def list_channel_members(self, channel_id: str) -> list[dict[str, Any]]:
        ch = self.get_channel(channel_id)
        if not ch:
            raise KeyError("Channel not found.")
        bots = {b["id"]: b for b in self.list_bots(include_hidden=True)}
        return [bots[bid] for bid in ch["member_bot_ids"] if bid in bots]

    def add_channel_member(self, channel_id: str, bot_id: str) -> dict[str, Any]:
        ch = self.get_channel(channel_id)
        if not ch:
            raise KeyError("Channel not found.")
        bot = self.get_bot(bot_id)
        if not bot:
            raise KeyError("Bot not found.")
        members = list(ch["member_bot_ids"])
        if bot["id"] not in members:
            members.append(bot["id"])
        return self.update_channel(ch["id"], {"member_bot_ids": members})

    def remove_channel_member(self, channel_id: str, bot_id: str) -> dict[str, Any]:
        ch = self.get_channel(channel_id)
        if not ch:
            raise KeyError("Channel not found.")
        bot = self.get_bot(bot_id)
        bid = bot["id"] if bot else bot_id
        members = [m for m in ch["member_bot_ids"] if m != bid]
        patch: dict[str, Any] = {"member_bot_ids": members}
        if ch["lead_bot_id"] == bid:
            patch["lead_bot_id"] = members[0] if members else ""
        return self.update_channel(ch["id"], patch)

    def add_channel_message(
        self,
        channel_id: str,
        *,
        author_type: str,
        author_id: str,
        body_md: str,
        run_id: str | None = None,
        attachments: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        mid = uuid.uuid4().hex[:12]
        now = time.time()
        atts_json = json.dumps(list(attachments or []))
        with closing(self._connect()) as conn, conn:
            conn.execute(
                """
                INSERT INTO channel_messages(
                    id, channel_id, author_type, author_id, run_id, body_md,
                    attachments, created_at, read_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    mid,
                    channel_id,
                    author_type,
                    author_id,
                    run_id,
                    body_md,
                    atts_json,
                    now,
                    now if author_type == "user" else None,
                ),
            )
        return {
            "id": mid,
            "channel_id": channel_id,
            "author_type": author_type,
            "author_id": author_id,
            "run_id": run_id,
            "body_md": body_md,
            "attachments": list(attachments or []),
            "created_at": now,
            "read_at": now if author_type == "user" else None,
        }

    def list_channel_messages(self, channel_id: str, limit: int = 200) -> list[dict[str, Any]]:
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT * FROM channel_messages WHERE channel_id = ? ORDER BY created_at ASC LIMIT ?",
                (channel_id, max(1, min(int(limit), 500))),
            ).fetchall()
            out = []
            for r in rows:
                try:
                    atts = json.loads(r["attachments"] or "[]")
                except ValueError:
                    atts = []
                out.append(
                    {
                        "id": r["id"],
                        "channel_id": r["channel_id"],
                        "author_type": r["author_type"],
                        "author_id": r["author_id"],
                        "run_id": r["run_id"],
                        "body_md": r["body_md"],
                        "attachments": atts if isinstance(atts, list) else [],
                        "created_at": r["created_at"],
                        "read_at": r["read_at"],
                    }
                )
            return out

    def mark_channel_read(self, channel_id: str) -> None:
        now = time.time()
        with closing(self._connect()) as conn, conn:
            conn.execute(
                "UPDATE channel_messages SET read_at = ? WHERE channel_id = ? AND read_at IS NULL",
                (now, channel_id),
            )

    def list_channel_run_ids(self, channel_id: str) -> list[str]:
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT DISTINCT run_id FROM channel_messages WHERE channel_id = ? AND run_id IS NOT NULL ORDER BY created_at DESC LIMIT 30",
                (channel_id,),
            ).fetchall()
            return [r["run_id"] for r in rows if r["run_id"]]

    async def decide_channel_responder_async(
        self,
        channel_id: str,
        message: str,
        decision_caller=None,
        decision_model: str = DEFAULT_DECISION_MODEL,
        timeout_seconds: float = 0.45,
    ) -> tuple[list[dict[str, Any]], str]:
        """Async channel routing supporting @mentions, mentions_only, lead, and <500ms decision model auto routing."""
        channel = self.get_channel(channel_id)
        if not channel:
            raise KeyError("Channel not found.")
        bots = {b["id"]: b for b in self.list_bots(include_hidden=True)}
        members = [bots[bid] for bid in channel["member_bot_ids"] if bid in bots]
        if not members:
            members = list(bots.values())
        if not members:
            return [], "no_bots"

        # 1. Explicit @handle mentions always win
        mentions = re.findall(r"@([a-zA-Z0-9_-]{2,32})", message or "")
        matched_mentions: list[dict[str, Any]] = []
        seen: set[str] = set()
        for raw_slug in mentions:
            key = raw_slug.lower()
            for bot in bots.values():
                if (bot["slug"].lower() == key or bot["handle"].lower() == key) and bot["id"] not in seen:
                    matched_mentions.append(bot)
                    seen.add(bot["id"])
        if matched_mentions:
            return matched_mentions, "mention"

        rule = channel.get("responder_rule") or _norm_responder_rule(channel.get("responder_mode"))
        if rule == "mentions_only":
            return [], "mentions_only_unaddressed"

        lead = bots.get(channel["lead_bot_id"]) or members[0]
        if rule == "lead":
            return [lead], "lead"

        # 2. Try fast <500ms small decision model if provided
        if decision_caller is not None:
            roster_desc = "\n".join(
                f"- {b['handle']}: {b['tagline'] or b['name']}" for b in members
            )
            prompt = (
                "Pick ONE best bot handle for this message, or 'unsure'. Reply ONLY with JSON "
                '{"handle":"<handle>"}.\nBots:\n'
                f"{roster_desc}\nMessage: {(message or '')[:600]}"
            )
            try:
                raw = await asyncio.wait_for(
                    decision_caller(prompt, model_id=decision_model),
                    timeout=timeout_seconds,
                )
                txt = raw if isinstance(raw, str) else getattr(raw, "final_response", str(raw))
                m = re.search(r'"handle"\s*:\s*"([a-zA-Z0-9_-]+)"', txt or "")
                picked_handle = (m.group(1) if m else (txt or "").strip().lstrip("@")).lower()
                for candidate in members:
                    if candidate["handle"].lower() == picked_handle or candidate["slug"].lower() == picked_handle:
                        return [candidate], "decision_model"
            except (asyncio.TimeoutError, Exception):
                pass

        # 3. Deterministic keyword fallback -> lead fallback
        return self.pick_channel_responders(channel_id, message)

    def pick_channel_responders(
        self, channel_id: str, message: str
    ) -> tuple[list[dict[str, Any]], str]:
        """Select channel bot(s) via explicit @mentions or fast Auto Decision Routing."""
        channel = self.get_channel(channel_id)
        if not channel:
            raise KeyError("Channel not found.")
        bots = {b["id"]: b for b in self.list_bots()}
        members = [bots[bid] for bid in channel["member_bot_ids"] if bid in bots]
        if not members:
            members = list(bots.values())
        if not members:
            return [], "no_bots"

        # 1. Explicit @slug mentions take highest priority
        mentions = re.findall(r"@([a-zA-Z0-9_-]{2,32})", message or "")
        matched_mentions: list[dict[str, Any]] = []
        seen: set[str] = set()
        for raw_slug in mentions:
            key = raw_slug.lower()
            for bot in bots.values():
                if bot["slug"].lower() == key and bot["id"] not in seen:
                    matched_mentions.append(bot)
                    seen.add(bot["id"])
        if matched_mentions:
            return matched_mentions, "mention"

        lead = bots.get(channel["lead_bot_id"]) or members[0]
        if channel["responder_mode"] != "auto":
            return [lead], "lead"

        # 2. Fast local Decision classifier over member roles/taglines/keywords
        words = set(re.findall(r"[a-z0-9]{3,}", (message or "").lower()))
        hint_map = {
            "coder": {"code", "bug", "fix", "patch", "test", "pytest", "python", "javascript", "css", "html", "refactor", "build", "error", "api"},
            "researcher": {"research", "search", "find", "compare", "benchmark", "verify", "docs", "source", "analyze", "summary", "audit"},
            "chief": {"plan", "coordinate", "roadmap", "prioritize", "assign", "delegate", "overview", "sprint"},
        }
        best_bot = lead
        best_score = 0
        for candidate in members:
            profile_tokens = set(
                re.findall(
                    r"[a-z0-9]{3,}",
                    f"{candidate['name']} {candidate['slug']} {candidate['tagline']} {candidate['instructions']}".lower(),
                )
            )
            profile_tokens |= hint_map.get(candidate["slug"], set())
            score = len(words & profile_tokens)
            if score > best_score:
                best_score = score
                best_bot = candidate
        if best_score > 0:
            return [best_bot], f"auto_match(score={best_score})"
        return [lead], "lead_fallback"

    # --- Thread transcripts ---
    def add_message(
        self,
        thread_key: str,
        *,
        role: str,
        sender_name: str,
        content: str,
        bot_id: str | None = None,
        sender_color: str = "#818cf8",
        model_id: str | None = None,
        card_type: str | None = None,
        card_payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        mid = uuid.uuid4().hex[:12]
        now = time.time()
        payload_json = json.dumps(card_payload) if card_payload is not None else None
        with closing(self._connect()) as conn, conn:
            conn.execute(
                """
                INSERT INTO maus_messages(
                    id, thread_key, role, bot_id, sender_name, sender_color,
                    model_id, content, card_type, card_payload, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    mid,
                    thread_key,
                    role,
                    bot_id,
                    sender_name,
                    sender_color,
                    model_id,
                    content,
                    card_type,
                    payload_json,
                    now,
                ),
            )
        return {
            "id": mid,
            "thread_key": thread_key,
            "role": role,
            "bot_id": bot_id,
            "sender_name": sender_name,
            "sender_color": sender_color,
            "model_id": model_id,
            "content": content,
            "card_type": card_type,
            "card_payload": card_payload,
            "created_at": now,
        }

    def list_messages(self, thread_key: str, limit: int = 120) -> list[dict[str, Any]]:
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT * FROM maus_messages WHERE thread_key = ? ORDER BY created_at ASC LIMIT ?",
                (thread_key, max(1, min(int(limit), 500))),
            ).fetchall()
            out = []
            for r in rows:
                payload = None
                if r["card_payload"]:
                    try:
                        payload = json.loads(r["card_payload"])
                    except ValueError:
                        payload = None
                out.append(
                    {
                        "id": r["id"],
                        "thread_key": r["thread_key"],
                        "role": r["role"],
                        "bot_id": r["bot_id"],
                        "sender_name": r["sender_name"],
                        "sender_color": r["sender_color"],
                        "model_id": r["model_id"],
                        "content": r["content"],
                        "card_type": r["card_type"],
                        "card_payload": payload,
                        "created_at": r["created_at"],
                    }
                )
            return out

    def clear_thread(self, thread_key: str) -> None:
        with closing(self._connect()) as conn, conn:
            conn.execute("DELETE FROM maus_messages WHERE thread_key = ?", (thread_key,))

    # --- Permission Broker & Inline Cards ---
    def is_rule_allowed(self, bot_id: str, action_signature: str) -> bool:
        if not action_signature:
            return False
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT 1 FROM maus_allow_rules WHERE bot_id = ? AND action_signature = ?",
                (bot_id, action_signature),
            ).fetchone()
            return row is not None

    def create_approval(
        self,
        *,
        bot_id: str,
        thread_key: str,
        action_kind: str = "shell",
        title: str,
        detail: str = "",
        action_signature: str = "",
        payload: dict[str, Any] | None = None,
        channel_id: str | None = None,
    ) -> dict[str, Any]:
        bot = self.get_bot(bot_id)
        aid = f"apr_{uuid.uuid4().hex[:10]}"
        now = time.time()
        sig = action_signature or f"{action_kind}:{title[:80]}"
        status = "pending"
        # Respect per-bot access policy or remembered allow rule
        if bot and action_kind != "question":
            if bot["access_mode"] == "read_only" and action_kind in ("shell", "file_write"):
                status = "denied"
            elif bot["access_mode"] == "full_access" or self.is_rule_allowed(bot["id"], sig):
                status = "allowed"

        with closing(self._connect()) as conn, conn:
            conn.execute(
                """
                INSERT INTO maus_approvals(
                    id, bot_id, channel_id, thread_key, action_kind, action_signature,
                    title, detail, payload, status, created_at, resolved_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    aid,
                    bot_id,
                    channel_id,
                    thread_key,
                    action_kind,
                    sig,
                    title,
                    detail,
                    json.dumps(payload or {}),
                    status,
                    now,
                    now if status != "pending" else None,
                ),
            )
            if status == "pending":
                conn.execute("UPDATE bots SET status = 'waiting_approval' WHERE id = ?", (bot_id,))
        item = self.get_approval(aid)
        assert item is not None
        self.add_message(
            thread_key,
            role="system",
            bot_id=bot_id,
            sender_name=bot["name"] if bot else bot_id,
            sender_color=bot["color"] if bot else "#f59e0b",
            content=f"{title}" + (f"\n{detail}" if detail else ""),
            card_type="question" if action_kind == "question" else "approval",
            card_payload=item,
        )
        return item

    def get_approval(self, approval_id: str) -> dict[str, Any] | None:
        with closing(self._connect()) as conn:
            r = conn.execute("SELECT * FROM maus_approvals WHERE id = ?", (approval_id,)).fetchone()
            if not r:
                return None
            return {
                "id": r["id"],
                "bot_id": r["bot_id"],
                "channel_id": r["channel_id"],
                "thread_key": r["thread_key"],
                "action_kind": r["action_kind"],
                "action_signature": r["action_signature"],
                "title": r["title"],
                "detail": r["detail"],
                "payload": json.loads(r["payload"] or "{}"),
                "status": r["status"],
                "answer": r["answer"],
                "created_at": r["created_at"],
                "resolved_at": r["resolved_at"],
            }

    def list_approvals(self, status: str | None = None) -> list[dict[str, Any]]:
        with closing(self._connect()) as conn:
            if status:
                rows = conn.execute(
                    "SELECT * FROM maus_approvals WHERE status = ? ORDER BY created_at DESC",
                    (status,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM maus_approvals ORDER BY created_at DESC LIMIT 100"
                ).fetchall()
            return [
                {
                    "id": r["id"],
                    "bot_id": r["bot_id"],
                    "channel_id": r["channel_id"],
                    "thread_key": r["thread_key"],
                    "action_kind": r["action_kind"],
                    "action_signature": r["action_signature"],
                    "title": r["title"],
                    "detail": r["detail"],
                    "payload": json.loads(r["payload"] or "{}"),
                    "status": r["status"],
                    "answer": r["answer"],
                    "created_at": r["created_at"],
                    "resolved_at": r["resolved_at"],
                }
                for r in rows
            ]

    def decide_approval(
        self, approval_id: str, decision: str, answer: str | None = None
    ) -> dict[str, Any]:
        item = self.get_approval(approval_id)
        if not item:
            raise KeyError("Approval item not found.")
        norm = (decision or "").strip().lower()
        if norm not in ("allow", "always_allow", "deny", "answer"):
            raise ValueError("Decision must be allow, always_allow, deny, or answer.")
        new_status = {
            "allow": "allowed",
            "always_allow": "always_allowed",
            "deny": "denied",
            "answer": "answered",
        }[norm]
        now = time.time()
        with closing(self._connect()) as conn, conn:
            conn.execute(
                "UPDATE maus_approvals SET status = ?, answer = ?, resolved_at = ? WHERE id = ?",
                (new_status, answer, now, approval_id),
            )
            if norm == "always_allow" and item["action_signature"]:
                conn.execute(
                    "INSERT OR REPLACE INTO maus_allow_rules(bot_id, action_signature, created_at) VALUES (?, ?, ?)",
                    (item["bot_id"], item["action_signature"], now),
                )
            conn.execute("UPDATE bots SET status = 'idle' WHERE id = ?", (item["bot_id"],))
            # Update embedded card snapshot on the transcript message
            updated = dict(item, status=new_status, answer=answer, resolved_at=now)
            rows = conn.execute(
                "SELECT id, card_payload FROM maus_messages WHERE thread_key = ? AND card_type IN ('approval','question')",
                (item["thread_key"],),
            ).fetchall()
            for row in rows:
                try:
                    cp = json.loads(row["card_payload"] or "{}")
                except ValueError:
                    continue
                if cp.get("id") == approval_id:
                    conn.execute(
                        "UPDATE maus_messages SET card_payload = ? WHERE id = ?",
                        (json.dumps(updated), row["id"]),
                    )
        return self.get_approval(approval_id)  # type: ignore[return-value]

    # --- Unified Triggers: Schedules + Webhooks ---
    @staticmethod
    def _public_trigger_row(r: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": r["id"],
            "name": r["name"],
            "kind": r["kind"],
            "bot_id": r["bot_id"],
            "channel_id": r["channel_id"],
            "prompt": r["prompt"],
            "interval_minutes": int(r["interval_minutes"]),
            "weekdays": json.loads(r["weekdays"] or "[]"),
            "enabled": bool(r["enabled"]),
            "webhook_slug": r["webhook_slug"],
            "has_webhook_secret": bool(r["webhook_secret_hash"]),
            "last_run_at": r["last_run_at"],
            "next_run_at": r["next_run_at"],
            "run_count": int(r["run_count"]),
            "created_at": r["created_at"],
        }

    def create_trigger(
        self,
        *,
        name: str,
        kind: str = "schedule",
        bot_id: str = "chief",
        channel_id: str | None = None,
        prompt: str,
        interval_minutes: int = 60,
        weekdays: list[str] | None = None,
        enabled: bool = True,
    ) -> dict[str, Any]:
        if kind not in ("schedule", "webhook"):
            raise ValueError("Trigger kind must be 'schedule' or 'webhook'.")
        bot = self.get_bot(bot_id)
        if not bot:
            raise ValueError(f"Unknown bot: {bot_id}")
        tid = f"trg_{uuid.uuid4().hex[:10]}"
        now = time.time()
        interval = max(5, min(int(interval_minutes or 60), 1440))
        next_run = (now + interval * 60) if (kind == "schedule" and enabled) else None
        webhook_slug = f"{_slugify(name, 'hook')}-{uuid.uuid4().hex[:6]}" if kind == "webhook" else None
        raw_secret = f"maus_wh_{secrets.token_urlsafe(20)}" if kind == "webhook" else None
        secret_hash = hashlib.sha256(raw_secret.encode("utf-8")).hexdigest() if raw_secret else None

        with closing(self._connect()) as conn, conn:
            conn.execute(
                """
                INSERT INTO maus_triggers(
                    id, name, kind, bot_id, channel_id, prompt, interval_minutes,
                    weekdays, enabled, webhook_slug, webhook_secret_hash,
                    last_run_at, next_run_at, run_count, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, 0, ?)
                """,
                (
                    tid,
                    (name or "Trigger").strip(),
                    kind,
                    bot["id"],
                    channel_id,
                    (prompt or "").strip(),
                    interval,
                    json.dumps(list(weekdays or [])),
                    1 if enabled else 0,
                    webhook_slug,
                    secret_hash,
                    next_run,
                    now,
                ),
            )
        item = self.get_trigger(tid)
        assert item is not None
        if raw_secret:
            # One-time secret reveal on creation; never persisted in plaintext
            item["one_time_secret"] = raw_secret
        return item

    def list_triggers(self) -> list[dict[str, Any]]:
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT * FROM maus_triggers ORDER BY created_at DESC"
            ).fetchall()
            return [self._public_trigger_row(r) for r in rows]

    def get_trigger(self, trigger_id: str) -> dict[str, Any] | None:
        with closing(self._connect()) as conn:
            r = conn.execute("SELECT * FROM maus_triggers WHERE id = ?", (trigger_id,)).fetchone()
            return self._public_trigger_row(r) if r else None

    def set_trigger_enabled(self, trigger_id: str, enabled: bool) -> dict[str, Any]:
        existing = self.get_trigger(trigger_id)
        if not existing:
            raise KeyError("Trigger not found.")
        now = time.time()
        next_run = (
            (now + existing["interval_minutes"] * 60)
            if (existing["kind"] == "schedule" and enabled)
            else None
        )
        with closing(self._connect()) as conn, conn:
            conn.execute(
                "UPDATE maus_triggers SET enabled = ?, next_run_at = ? WHERE id = ?",
                (1 if enabled else 0, next_run, trigger_id),
            )
        return self.get_trigger(trigger_id)  # type: ignore[return-value]

    def rotate_webhook_secret(self, trigger_id: str) -> dict[str, Any]:
        existing = self.get_trigger(trigger_id)
        if not existing or existing["kind"] != "webhook":
            raise KeyError("Webhook trigger not found.")
        raw_secret = f"maus_wh_{secrets.token_urlsafe(20)}"
        secret_hash = hashlib.sha256(raw_secret.encode("utf-8")).hexdigest()
        with closing(self._connect()) as conn, conn:
            conn.execute(
                "UPDATE maus_triggers SET webhook_secret_hash = ? WHERE id = ?",
                (secret_hash, trigger_id),
            )
        updated = self.get_trigger(trigger_id)
        assert updated is not None
        updated["one_time_secret"] = raw_secret
        return updated

    def delete_trigger(self, trigger_id: str) -> bool:
        with closing(self._connect()) as conn, conn:
            cur = conn.execute("DELETE FROM maus_triggers WHERE id = ?", (trigger_id,))
            conn.execute("DELETE FROM maus_trigger_runs WHERE trigger_id = ?", (trigger_id,))
            return cur.rowcount > 0

    def verify_webhook(self, slug: str, presented_secret: str) -> dict[str, Any] | None:
        if not slug or not presented_secret:
            return None
        presented_hash = hashlib.sha256(presented_secret.encode("utf-8")).hexdigest()
        with closing(self._connect()) as conn:
            r = conn.execute(
                "SELECT * FROM maus_triggers WHERE webhook_slug = ? AND kind = 'webhook'",
                (slug,),
            ).fetchone()
            if not r or not r["webhook_secret_hash"]:
                return None
            if not secrets.compare_digest(r["webhook_secret_hash"], presented_hash):
                return None
            return self._public_trigger_row(r)

    def record_trigger_run(
        self,
        trigger_id: str,
        *,
        source: str,
        status: str,
        summary: str,
        payload_excerpt: str = "",
    ) -> dict[str, Any]:
        trig = self.get_trigger(trigger_id)
        if not trig:
            raise KeyError("Trigger not found.")
        rid = f"trun_{uuid.uuid4().hex[:10]}"
        now = time.time()
        next_run = (
            (now + trig["interval_minutes"] * 60)
            if (trig["kind"] == "schedule" and trig["enabled"])
            else None
        )
        with closing(self._connect()) as conn, conn:
            conn.execute(
                """
                INSERT INTO maus_trigger_runs(
                    id, trigger_id, source, status, summary, payload_excerpt, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (rid, trigger_id, source, status, summary[:1200], payload_excerpt[:500], now),
            )
            conn.execute(
                "UPDATE maus_triggers SET last_run_at = ?, next_run_at = ?, run_count = run_count + 1 WHERE id = ?",
                (now, next_run, trigger_id),
            )
        return {
            "id": rid,
            "trigger_id": trigger_id,
            "source": source,
            "status": status,
            "summary": summary,
            "payload_excerpt": payload_excerpt[:500],
            "created_at": now,
        }

    def list_trigger_runs(self, trigger_id: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
        with closing(self._connect()) as conn:
            if trigger_id:
                rows = conn.execute(
                    "SELECT * FROM maus_trigger_runs WHERE trigger_id = ? ORDER BY created_at DESC LIMIT ?",
                    (trigger_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM maus_trigger_runs ORDER BY created_at DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            return [dict(r) for r in rows]

    # --- Portable BotMRR Markdown v2 Playbooks ---
    def export_bot_markdown(self, bot_id: str) -> dict[str, Any]:
        bot = self.get_bot(bot_id)
        if not bot:
            raise KeyError("Bot not found.")
        clean_tagline, hits1 = scrub_secrets(bot["tagline"])
        clean_instructions, hits2 = scrub_secrets(bot["instructions"])
        clean_memory, hits3 = scrub_secrets(bot["memory_notes"])
        triggers = [t for t in self.list_triggers() if t["bot_id"] == bot["id"]]
        safe_routines = []
        for t in triggers:
            clean_prompt, _ = scrub_secrets(t["prompt"])
            safe_routines.append(
                {
                    "name": t["name"],
                    "kind": t["kind"],
                    "interval_minutes": t["interval_minutes"],
                    "prompt": clean_prompt,
                    "paused": True,
                }
            )
        meta = {
            "format": "botmrr-markdown-v2",
            "kind": "bot",
            "name": bot["name"],
            "slug": bot["slug"],
            "tagline": clean_tagline,
            "color": bot["color"],
            "model": bot["model_id"],
            "computer": bot["computer_mode"],
            "access": bot["access_mode"],
            "routines": safe_routines,
            "left_out": ["conversations", "keys", "approvals", "webhook_secrets"],
        }
        body = (
            f"# {bot['name']} (`@{bot['slug']}`)\n\n"
            f"{clean_tagline}\n\n"
            f"## Instructions\n{clean_instructions or 'Follow user requests cleanly and safely.'}\n\n"
            f"## Notes\n{clean_memory or '_None_'}\n"
        )
        return {
            "filename": f"{bot['slug']}.bot.md",
            "markdown": _dump_frontmatter(meta, body),
            "secrets_redacted": hits1 + hits2 + hits3,
            "left_out": meta["left_out"],
        }

    def export_channel_markdown(self, channel_id: str) -> dict[str, Any]:
        channel = self.get_channel(channel_id)
        if not channel:
            raise KeyError("Channel not found.")
        bots = {b["id"]: b for b in self.list_bots()}
        members = [bots[bid] for bid in channel["member_bot_ids"] if bid in bots]
        redacted = 0
        bot_entries = []
        for b in members:
            clean_inst, h = scrub_secrets(b["instructions"])
            clean_tag, h2 = scrub_secrets(b["tagline"])
            redacted += h + h2
            bot_entries.append(
                {
                    "slug": b["slug"],
                    "name": b["name"],
                    "tagline": clean_tag,
                    "color": b["color"],
                    "instructions": clean_inst,
                    "computer_mode": b["computer_mode"],
                }
            )
        clean_ch_inst, h3 = scrub_secrets(channel["instructions"])
        redacted += h3
        routines = []
        for t in self.list_triggers():
            if t.get("channel_id") == channel["id"] or t["bot_id"] in channel["member_bot_ids"]:
                cp, hr = scrub_secrets(t["prompt"])
                redacted += hr
                routines.append(
                    {
                        "name": t["name"],
                        "bot": t["bot_id"],
                        "kind": t["kind"],
                        "interval_minutes": t["interval_minutes"],
                        "prompt": cp,
                        "paused": True,
                    }
                )
        meta = {
            "format": "botmrr-markdown-v2",
            "kind": "team",
            "name": channel["name"].lstrip("#"),
            "department": channel["department"],
            "chief": channel["lead_bot_id"],
            "responder_mode": channel["responder_mode"],
            "bots": bot_entries,
            "routines": routines,
            "left_out": ["conversations", "keys", "approvals", "webhook_secrets"],
        }
        body = (
            f"# {channel['name']} ({channel['department']})\n\n"
            f"## Channel Playbook\n{clean_ch_inst or 'Collaborate cleanly with explicit handoffs.'}\n\n"
            f"## Roster\n"
            + "\n".join(f"- **@{b['slug']}** — {b['name']}: {b['tagline']}" for b in bot_entries)
        )
        return {
            "filename": f"{channel['slug']}.team.md",
            "markdown": _dump_frontmatter(meta, body),
            "secrets_redacted": redacted,
            "left_out": meta["left_out"],
        }

    def preview_playbook_markdown(self, markdown_text: str) -> dict[str, Any]:
        clean_text, redacted = scrub_secrets(markdown_text)
        meta, body = _parse_frontmatter(clean_text)
        kind = str(meta.get("kind") or ("team" if isinstance(meta.get("bots"), list) else "bot")).lower()
        name = str(meta.get("name") or "Imported Playbook").strip()
        department = str(meta.get("department") or "Imported").strip()
        raw_bots = meta.get("bots") if isinstance(meta.get("bots"), list) else []
        if not raw_bots and kind == "bot":
            raw_bots = [
                {
                    "slug": meta.get("slug") or _slugify(name),
                    "name": name,
                    "tagline": meta.get("tagline") or "",
                    "color": meta.get("color") or _BOT_PALETTE[0],
                    "instructions": meta.get("instructions") or body[:2000],
                    "computer_mode": meta.get("computer") if meta.get("computer") in COMPUTER_MODES else "host_workspace",
                    "access_mode": meta.get("access") if meta.get("access") in ACCESS_MODES else "ask",
                    "model_id": str(meta.get("model_id") or DEFAULT_LOCAL_BOT_MODEL).strip(),
                    "routing_policy": str(meta.get("routing_policy") or "local_only").strip(),
                    "enabled_toolsets": meta.get("enabled_toolsets") if isinstance(meta.get("enabled_toolsets"), list) else [],
                }
            ]
        parsed_bots = []
        for idx, entry in enumerate(raw_bots):
            if isinstance(entry, str):
                entry = {"name": entry, "slug": _slugify(entry)}
            if not isinstance(entry, dict):
                continue
            bname = str(entry.get("name") or entry.get("slug") or f"Bot {idx + 1}").strip()
            cmode = str(entry.get("computer_mode") or entry.get("computer") or "host_workspace")
            amode = str(entry.get("access_mode") or entry.get("access") or "ask")
            chosen_model = str(entry.get("model_id") or meta.get("model_id") or DEFAULT_LOCAL_BOT_MODEL).strip() or DEFAULT_LOCAL_BOT_MODEL
            chosen_policy = str(entry.get("routing_policy") or meta.get("routing_policy") or "local_only").strip() or "local_only"
            toolsets = [str(t).strip() for t in (entry.get("enabled_toolsets") or []) if str(t).strip()] if isinstance(entry.get("enabled_toolsets"), list) else []
            parsed_bots.append(
                {
                    "name": bname,
                    "slug": _slugify(str(entry.get("slug") or bname)),
                    "tagline": str(entry.get("tagline") or "").strip(),
                    "color": str(entry.get("color") or _BOT_PALETTE[idx % len(_BOT_PALETTE)]),
                    "instructions": str(entry.get("instructions") or body[:1500]).strip(),
                    "computer_mode": cmode if cmode in COMPUTER_MODES else "host_workspace",
                    "access_mode": amode if amode in ACCESS_MODES else "ask",
                    "model_id": chosen_model,
                    "routing_policy": chosen_policy,
                    "enabled_toolsets": toolsets,
                }
            )
        raw_routines = meta.get("routines") if isinstance(meta.get("routines"), list) else []
        parsed_routines = []
        for idx, r in enumerate(raw_routines):
            if not isinstance(r, dict):
                continue
            parsed_routines.append(
                {
                    "name": str(r.get("name") or f"Routine {idx + 1}").strip(),
                    "kind": "webhook" if r.get("kind") == "webhook" else "schedule",
                    "bot": str(r.get("bot") or (parsed_bots[0]["slug"] if parsed_bots else "chief")),
                    "interval_minutes": int(r.get("interval_minutes") or 60),
                    "prompt": str(r.get("prompt") or name).strip(),
                    "paused": True,  # OpenMausBot invariant: imported routines always arrive paused
                }
            )
        return {
            "kind": kind,
            "name": name,
            "department": department,
            "chief": str(meta.get("chief") or (parsed_bots[0]["slug"] if parsed_bots else "chief")),
            "responder_mode": str(meta.get("responder_mode") if meta.get("responder_mode") in RESPONDER_MODES else "auto"),
            "bots": parsed_bots,
            "routines": parsed_routines,
            "playbook_body": body,
            "secrets_redacted": redacted,
            "safety_notes": [
                "Routines arrive paused until explicitly enabled.",
                "Credentials, API keys, and transcripts are never imported.",
            ],
        }

    def import_playbook_markdown(self, markdown_text: str) -> dict[str, Any]:
        preview = self.preview_playbook_markdown(markdown_text)
        created_bots: list[dict[str, Any]] = []
        slug_to_id: dict[str, str] = {}
        for b in preview["bots"]:
            bot = self.create_bot(
                name=b["name"],
                slug=b["slug"],
                tagline=b["tagline"],
                color=b["color"],
                instructions=b["instructions"],
                computer_mode=b["computer_mode"],
                access_mode=b["access_mode"],
                model_id=b.get("model_id") or DEFAULT_LOCAL_BOT_MODEL,
                routing_policy=b.get("routing_policy") or "local_only",
                enabled_toolsets=b.get("enabled_toolsets") or [],
            )
            created_bots.append(bot)
            slug_to_id[b["slug"]] = bot["id"]

        created_channel = None
        if preview["kind"] == "team" or len(created_bots) > 1:
            member_ids = [b["id"] for b in created_bots]
            lead_id = slug_to_id.get(preview["chief"]) or (member_ids[0] if member_ids else "chief")
            created_channel = self.create_channel(
                name=preview["name"],
                department=preview["department"],
                instructions=preview["playbook_body"][:2500],
                member_bot_ids=member_ids,
                lead_bot_id=lead_id,
                responder_mode=preview["responder_mode"],
            )

        created_triggers: list[dict[str, Any]] = []
        for r in preview["routines"]:
            target_bot_id = slug_to_id.get(r["bot"]) or (created_bots[0]["id"] if created_bots else "chief")
            trig = self.create_trigger(
                name=r["name"],
                kind=r["kind"],
                bot_id=target_bot_id,
                channel_id=created_channel["id"] if created_channel else None,
                prompt=r["prompt"],
                interval_minutes=r["interval_minutes"],
                enabled=False,
            )
            created_triggers.append(trig)

        return {
            "preview": preview,
            "created_bots": created_bots,
            "created_channel": created_channel,
            "created_triggers": created_triggers,
        }


maus_store = MausBotStore()
