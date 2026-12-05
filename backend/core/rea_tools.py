"""REA (Reverse-Engineering Agent) evidence-first static inspection tools & SQLite case store.

Strictly workspace-scoped defensive structural analysis (headers, sections, entropy,
strings with byte offsets, Electron ASAR / APK / HAR / firmware container inventories).
Every result carries cryptographic hashes, offsets/evidence, and explicit limitations.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import sqlite3
import struct
import time
import uuid
import zipfile
from collections import Counter
from contextlib import closing
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from backend.core.paths import DATA_DIR

_MAX_HASH_BYTES = 50 * 1024 * 1024
_MAX_SCAN_BYTES = 4 * 1024 * 1024
_SENSITIVE_HEADER_RE = re.compile(r"(authorization|cookie|set-cookie|token|api[-_]?key|secret|password|session)", re.I)

_PE_MACHINES = {
    0x014C: "x86 (i386)",
    0x8664: "x64 (AMD64)",
    0x01C4: "ARMv7 Thumb-2",
    0xAA64: "ARM64 (AArch64)",
    0x0200: "IA-64",
}

_ELF_MACHINES = {
    0x03: "x86",
    0x28: "ARM",
    0x3E: "x86-64",
    0xB7: "AArch64",
    0xF3: "RISC-V",
}


def sha256_file(path: Path) -> tuple[str, int]:
    size = path.stat().st_size
    if size > _MAX_HASH_BYTES:
        raise ValueError(f"File exceeds { _MAX_HASH_BYTES // (1024 * 1024) } MiB analysis bound.")
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest(), int(size)


def shannon_entropy(data: bytes) -> float:
    if not data:
        return 0.0
    counts = Counter(data)
    total = len(data)
    return round(-sum((c / total) * math.log2(c / total) for c in counts.values()), 3)


def _read_bounded(path: Path, limit: int = _MAX_SCAN_BYTES) -> bytes:
    with path.open("rb") as fh:
        return fh.read(limit)


def inspect_binary(path: Path) -> dict[str, Any]:
    """Inspect PE/COFF (.NET CLR), ELF, or Mach-O structural headers without execution."""
    if not path.is_file():
        raise FileNotFoundError(f"Binary not found: {path.name}")
    digest, size = sha256_file(path)
    buf = _read_bounded(path)
    magic_hex = buf[:16].hex()
    evidence: dict[str, Any] = {
        "file": path.name,
        "size_bytes": size,
        "sha256": digest,
        "magic_hex": magic_hex,
        "overall_entropy": shannon_entropy(buf),
        "sections": [],
        "imports": [],
        "dotnet_clr": False,
    }
    limitations = [
        "Static header and bounded section inspection only (first 4 MiB scanned).",
        "No disassembly, decompilation, dynamic execution, or packed payload unpacking performed.",
    ]

    if buf[:2] == b"MZ" and len(buf) >= 0x40:
        pe_offset = struct.unpack_from("<I", buf, 0x3C)[0]
        if pe_offset + 24 <= len(buf) and buf[pe_offset : pe_offset + 4] == b"PE\x00\x00":
            machine, num_sections, ts, _, _, opt_size, chars = struct.unpack_from("<HHIIIHH", buf, pe_offset + 4)
            opt_start = pe_offset + 24
            pe_magic = struct.unpack_from("<H", buf, opt_start)[0] if opt_start + 2 <= len(buf) else 0
            is_pe32_plus = pe_magic == 0x20B
            evidence["format"] = "PE32+" if is_pe32_plus else "PE32"
            evidence["machine"] = _PE_MACHINES.get(machine, f"0x{machine:04x}")
            evidence["section_count"] = int(num_sections)
            evidence["compile_timestamp_unix"] = int(ts)
            evidence["is_dll"] = bool(chars & 0x2000)

            # Data Directory entry #14 (COM Descriptor / .NET CLR metadata)
            dd_offset = opt_start + (112 if is_pe32_plus else 96)
            num_rva_offset = opt_start + (108 if is_pe32_plus else 92)
            num_dd = struct.unpack_from("<I", buf, num_rva_offset)[0] if num_rva_offset + 4 <= len(buf) else 0
            clr_dd_pos = dd_offset + (14 * 8)
            if num_dd > 14 and clr_dd_pos + 8 <= len(buf):
                clr_rva, clr_size = struct.unpack_from("<II", buf, clr_dd_pos)
                if clr_rva and clr_size:
                    evidence["dotnet_clr"] = True
                    evidence["format"] += " (.NET CLR)"

            sec_table = opt_start + opt_size
            for i in range(min(num_sections, 32)):
                off = sec_table + i * 40
                if off + 40 > len(buf):
                    break
                raw_name, v_size, v_addr, raw_sz, raw_ptr = struct.unpack_from("<8sIIII", buf, off)
                sec_name = raw_name.split(b"\x00", 1)[0].decode("ascii", errors="replace")
                sec_slice = buf[raw_ptr : min(len(buf), raw_ptr + min(raw_sz, 262144))] if raw_ptr < len(buf) else b""
                evidence["sections"].append({
                    "name": sec_name,
                    "virtual_address": f"0x{v_addr:x}",
                    "virtual_size": int(v_size),
                    "raw_size": int(raw_sz),
                    "entropy": shannon_entropy(sec_slice),
                })

            dll_hits = sorted(set(re.findall(rb"[A-Za-z0-9_.\-]{3,40}\.(?:dll|DLL)", buf)))
            evidence["imports"] = [d.decode("ascii", errors="replace") for d in dll_hits[:60]]
        else:
            evidence["format"] = "MZ / DOS stub (invalid or truncated PE offset)"

    elif buf[:4] == b"\x7fELF" and len(buf) >= 52:
        ei_class = buf[4]
        ei_data = buf[5]
        endian = "<" if ei_data == 1 else ">"
        e_type, e_machine = struct.unpack_from(f"{endian}HH", buf, 16)
        evidence["format"] = "ELF64" if ei_class == 2 else "ELF32"
        evidence["machine"] = _ELF_MACHINES.get(e_machine, f"0x{e_machine:x}")
        evidence["elf_type"] = {1: "ET_REL", 2: "ET_EXEC", 3: "ET_DYN", 4: "ET_CORE"}.get(e_type, str(e_type))
        so_hits = sorted(set(re.findall(rb"[A-Za-z0-9_.\-]{2,48}\.so(?:\.\d+)*", buf)))
        evidence["imports"] = [s.decode("ascii", errors="replace") for s in so_hits[:60]]

    elif buf[:4] in (b"\xfe\xed\xfa\xce", b"\xce\xfa\xed\xfe", b"\xfe\xed\xfa\xcf", b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe"):
        evidence["format"] = "Mach-O"
        dylibs = sorted(set(re.findall(rb"/[^\x00]{4,96}\.dylib", buf)))
        evidence["imports"] = [d.decode("ascii", errors="replace") for d in dylibs[:60]]
    else:
        evidence["format"] = "unknown_binary"
        limitations.append("Unrecognized binary magic bytes; reported entropy and magic hex only.")

    return {
        "kind": "binary",
        "evidence": evidence,
        "limitations": limitations,
        "verified": True,
    }


def extract_strings(
    path: Path,
    *,
    query: str = "",
    min_len: int = 5,
    limit: int = 80,
) -> dict[str, Any]:
    """Extract bounded printable ASCII & UTF-16LE strings with exact file byte offsets."""
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path.name}")
    digest, size = sha256_file(path)
    buf = _read_bounded(path)
    n = max(4, min(32, int(min_len)))
    cap = max(1, min(200, int(limit)))
    needle = (query or "").strip().lower()

    ascii_re = re.compile(rb"[\x20-\x7e]{" + str(n).encode() + rb",200}")
    utf16_re = re.compile(rb"(?:[\x20-\x7e]\x00){" + str(n).encode() + rb",120}")

    matches: list[dict[str, Any]] = []
    seen_texts: set[str] = set()
    for m in ascii_re.finditer(buf):
        text = m.group(0).decode("ascii", errors="replace")
        if needle and needle not in text.lower():
            continue
        if text in seen_texts:
            continue
        seen_texts.add(text)
        matches.append({"offset": f"0x{m.start():x}", "encoding": "ascii", "value": text})
        if len(matches) >= cap:
            break

    if len(matches) < cap:
        for m in utf16_re.finditer(buf):
            text = m.group(0).decode("utf-16le", errors="replace")
            if needle and needle not in text.lower():
                continue
            if text in seen_texts:
                continue
            seen_texts.add(text)
            matches.append({"offset": f"0x{m.start():x}", "encoding": "utf-16le", "value": text})
            if len(matches) >= cap:
                break

    limitations = [
        f"Scanned first {len(buf):,} bytes of {size:,} byte file.",
        "Compressed/encrypted strings are not decoded statically.",
    ]
    if size > len(buf):
        limitations.append("File truncated at 4 MiB string scan boundary.")

    return {
        "kind": "strings",
        "evidence": {
            "file": path.name,
            "sha256": digest,
            "size_bytes": size,
            "query": query,
            "count": len(matches),
            "strings": matches,
        },
        "limitations": limitations,
        "verified": True,
    }


def _inspect_asar(path: Path) -> dict[str, Any]:
    with path.open("rb") as fh:
        hdr = fh.read(16)
        if len(hdr) < 16:
            raise ValueError("Truncated ASAR header.")
        _, header_size, _, json_len = struct.unpack("<IIII", hdr)
        if json_len <= 0 or json_len > 8 * 1024 * 1024:
            raise ValueError(f"Suspicious ASAR header length ({json_len}).")
        raw_json = fh.read(json_len).decode("utf-8", errors="replace").rstrip("\x00")
    tree = json.loads(raw_json)
    files: list[dict[str, Any]] = []

    def walk(node: dict[str, Any], prefix: str = "") -> None:
        if len(files) >= 200:
            return
        for name, val in (node.get("files") or {}).items():
            full = f"{prefix}/{name}" if prefix else name
            if isinstance(val, dict) and "files" in val:
                walk(val, full)
            elif isinstance(val, dict):
                files.append({"path": full, "size": int(val.get("size") or 0)})
                if len(files) >= 200:
                    return

    walk(tree)
    return {
        "format": "Electron ASAR",
        "header_size": int(header_size),
        "entry_count_shown": len(files),
        "entries": files,
    }


def inspect_package(path: Path) -> dict[str, Any]:
    """Inspect APK/ZIP/JAR archives, Electron ASAR bundles, JS/package.json, or firmware blobs."""
    if not path.exists():
        raise FileNotFoundError(f"Target not found: {path.name}")
    digest, size = sha256_file(path) if path.is_file() else ("directory", 0)
    evidence: dict[str, Any] = {"file": path.name, "sha256": digest, "size_bytes": size}
    limitations = ["Static structure inventory only; bundled code/binaries are not executed."]

    suf = path.suffix.lower()
    if path.is_file() and suf == ".asar":
        evidence.update(_inspect_asar(path))
    elif path.is_file() and (suf in {".zip", ".apk", ".jar", ".whl"} or _read_bounded(path, 4) == b"PK\x03\x04"):
        with zipfile.ZipFile(path, "r") as zf:
            infos = zf.infolist()
            names = [i.filename for i in infos]
            evidence["format"] = "Android APK" if "AndroidManifest.xml" in names else "ZIP Archive"
            evidence["total_entries"] = len(infos)
            evidence["has_android_manifest"] = "AndroidManifest.xml" in names
            evidence["has_dex"] = any(n.endswith(".dex") for n in names)
            evidence["native_libs"] = sorted([n for n in names if n.startswith("lib/") and n.endswith(".so")])[:40]
            evidence["entries"] = [
                {"path": i.filename, "size": i.file_size, "compressed": i.compress_size}
                for i in infos[:150]
            ]
    elif path.is_file() and suf in {".json", ".js", ".mjs", ".cjs", ".ts"}:
        text = path.read_text(encoding="utf-8", errors="replace")[:512_000]
        if path.name.lower() == "package.json":
            pkg = json.loads(text)
            evidence["format"] = "NPM/Node package.json"
            evidence["name"] = pkg.get("name", "")
            evidence["version"] = pkg.get("version", "")
            evidence["main"] = pkg.get("main", "")
            evidence["dependencies"] = sorted((pkg.get("dependencies") or {}).keys())[:80]
            evidence["scripts"] = sorted((pkg.get("scripts") or {}).keys())[:30]
        else:
            evidence["format"] = "JavaScript/TypeScript source"
            evidence["has_source_map_ref"] = "sourceMappingURL=" in text
            urls = sorted(set(re.findall(r"https?://[A-Za-z0-9.\-:]{3,120}", text)))
            evidence["referenced_origins"] = urls[:50]
            imports = sorted(set(re.findall(r"(?:require\(['\"]([^'\"]+)['\"]\)|from\s+['\"]([^'\"]+)['\"])", text)))
            evidence["imports"] = sorted({a or b for a, b in imports if (a or b)})[:60]
    else:
        # Firmware / unknown blob entropy & container signature scan
        buf = _read_bounded(path)
        sigs = {
            "gzip": b"\x1f\x8b\x08",
            "zip": b"PK\x03\x04",
            "elf": b"\x7fELF",
            "squashfs_le": b"hsqs",
            "squashfs_be": b"sqsh",
            "lzma_xz": b"\xfd7zXZ\x00",
        }
        embedded: list[dict[str, Any]] = []
        for label, sig in sigs.items():
            pos = buf.find(sig)
            while pos != -1 and len(embedded) < 40:
                embedded.append({"kind": label, "offset": f"0x{pos:x}"})
                pos = buf.find(sig, pos + len(sig))
        block_size = 1024
        entropies = [
            shannon_entropy(buf[i : i + block_size])
            for i in range(0, min(len(buf), 65536), block_size)
        ]
        evidence["format"] = "Firmware / Raw Binary Container"
        evidence["overall_entropy"] = shannon_entropy(buf)
        evidence["max_block_entropy"] = max(entropies) if entropies else 0.0
        evidence["embedded_signatures"] = sorted(embedded, key=lambda x: int(x["offset"], 16))
        limitations.append("Embedded signature offsets cover the first 4 MiB only.")

    return {"kind": "package", "evidence": evidence, "limitations": limitations, "verified": True}


def inspect_web_capture(path: Path) -> dict[str, Any]:
    """Inspect recorded local HAR network capture or HTML DOM snapshot with header redaction."""
    if not path.is_file():
        raise FileNotFoundError(f"Capture file not found: {path.name}")
    digest, size = sha256_file(path)
    raw = path.read_text(encoding="utf-8", errors="replace")[:2_000_000]
    evidence: dict[str, Any] = {"file": path.name, "sha256": digest, "size_bytes": size}
    limitations = ["Analyzes recorded local capture artifacts only; no live network requests issued."]

    if path.suffix.lower() == ".har" or '"entries"' in raw[:400]:
        har = json.loads(raw)
        entries = ((har.get("log") or {}).get("entries")) or []
        hosts: Counter[str] = Counter()
        statuses: Counter[str] = Counter()
        mimes: Counter[str] = Counter()
        endpoints: list[dict[str, Any]] = []
        for e in entries[:500]:
            req = e.get("request") or {}
            resp = e.get("response") or {}
            url = str(req.get("url") or "")
            parsed = urlsplit(url)
            if parsed.netloc:
                hosts[parsed.netloc] += 1
            st = str(resp.get("status") or 0)
            statuses[st] += 1
            mime = str(((resp.get("content") or {}).get("mimeType")) or "unknown").split(";")[0]
            mimes[mime] += 1
            if len(endpoints) < 60:
                safe_headers = [
                    {"name": h.get("name"), "value": "[REDACTED]" if _SENSITIVE_HEADER_RE.search(str(h.get("name", ""))) else str(h.get("value", ""))[:120]}
                    for h in (req.get("headers") or [])[:12]
                ]
                endpoints.append({
                    "method": req.get("method", "GET"),
                    "host": parsed.netloc,
                    "path": parsed.path or "/",
                    "status": resp.get("status", 0),
                    "mime": mime,
                    "headers_preview": safe_headers,
                })
        evidence.update({
            "format": "HAR Network Capture",
            "entry_count": len(entries),
            "hosts": dict(hosts.most_common(20)),
            "status_counts": dict(statuses),
            "mime_counts": dict(mimes.most_common(15)),
            "endpoints": endpoints,
        })
    else:
        scripts = re.findall(r"<script[^>]+src=['\"]([^'\"]+)['\"]", raw, re.I)
        forms = re.findall(r"<form[^>]+action=['\"]([^'\"]*)['\"]", raw, re.I)
        csp = re.findall(r"http-equiv=['\"]Content-Security-Policy['\"][^>]+content=['\"]([^'\"]+)['\"]", raw, re.I)
        evidence.update({
            "format": "HTML/DOM Snapshot",
            "script_srcs": scripts[:50],
            "form_actions": forms[:30],
            "csp_policies": csp[:5],
            "inline_script_count": len(re.findall(r"<script\b(?![^>]*\bsrc=)", raw, re.I)),
        })

    return {"kind": "web_capture", "evidence": evidence, "limitations": limitations, "verified": True}


def rea_status() -> dict[str, Any]:
    """Report host reverse-engineering CLI availability without spawning installers."""
    node = shutil.which("node")
    npx = shutil.which("npx")
    optional_tools = {
        name: bool(shutil.which(name))
        for name in ("objdump", "strings", "dumpbin", "readelf", "nm", "radare2", "tshark")
    }
    return {
        "builtin_static_analyzers": ["binary_headers_pe_elf_macho_dotnet", "strings_ascii_utf16", "package_apk_asar_firmware", "web_har_dom"],
        "node_available": bool(node),
        "npx_available": bool(npx),
        "optional_host_tools": optional_tools,
        "external_mcp_hint": "To pair with an external REA MCP server, start `npx rea-agents` separately and connect via loopback HTTP MCP.",
    }


class ReaStore:
    """SQLite persistence for REA investigation cases, artifacts, and evidence-backed findings."""

    def __init__(self, db_path: Path | None = None):
        self._explicit = Path(db_path) if db_path else None
        self._init_done: set[Path] = set()

    @property
    def db_path(self) -> Path:
        return self._explicit or (DATA_DIR / "rea.sqlite3")

    def _connect(self) -> sqlite3.Connection:
        p = self.db_path
        p.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(p), timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        if p not in self._init_done:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS rea_cases (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    target_path TEXT NOT NULL DEFAULT '',
                    target_kind TEXT NOT NULL DEFAULT 'binary',
                    status TEXT NOT NULL DEFAULT 'open',
                    summary TEXT NOT NULL DEFAULT '',
                    created_at REAL NOT NULL DEFAULT 0,
                    updated_at REAL NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS rea_artifacts (
                    id TEXT PRIMARY KEY,
                    case_id TEXT NOT NULL REFERENCES rea_cases(id) ON DELETE CASCADE,
                    path TEXT NOT NULL,
                    sha256 TEXT NOT NULL DEFAULT '',
                    size_bytes INTEGER NOT NULL DEFAULT 0,
                    kind TEXT NOT NULL DEFAULT '',
                    metadata_json TEXT NOT NULL DEFAULT '{}',
                    created_at REAL NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS rea_findings (
                    id TEXT PRIMARY KEY,
                    case_id TEXT NOT NULL REFERENCES rea_cases(id) ON DELETE CASCADE,
                    run_id TEXT NOT NULL DEFAULT '',
                    kind TEXT NOT NULL DEFAULT '',
                    title TEXT NOT NULL,
                    evidence_json TEXT NOT NULL DEFAULT '{}',
                    limitations TEXT NOT NULL DEFAULT '[]',
                    created_at REAL NOT NULL DEFAULT 0
                );
                PRAGMA user_version = 1;
                """
            )
            conn.commit()
            self._init_done.add(p)
        return conn

    def list_cases(self) -> list[dict[str, Any]]:
        with closing(self._connect()) as db:
            rows = db.execute("SELECT * FROM rea_cases ORDER BY updated_at DESC, created_at DESC").fetchall()
        return [dict(r) for r in rows]

    def get_case(self, case_id: str) -> dict[str, Any] | None:
        with closing(self._connect()) as db:
            row = db.execute("SELECT * FROM rea_cases WHERE id=?", (case_id,)).fetchone()
            if not row:
                return None
            case = dict(row)
            arts = db.execute("SELECT * FROM rea_artifacts WHERE case_id=? ORDER BY created_at DESC", (case_id,)).fetchall()
            findings = db.execute("SELECT * FROM rea_findings WHERE case_id=? ORDER BY created_at DESC", (case_id,)).fetchall()
        case["artifacts"] = [{**dict(a), "metadata": json.loads(a["metadata_json"] or "{}")} for a in arts]
        case["findings"] = [
            {**dict(f), "evidence": json.loads(f["evidence_json"] or "{}"), "limitations_list": json.loads(f["limitations"] or "[]")}
            for f in findings
        ]
        return case

    def create_case(self, *, title: str, target_path: str = "", target_kind: str = "binary", summary: str = "") -> dict[str, Any]:
        cid = f"rea_{uuid.uuid4().hex[:10]}"
        now = time.time()
        with closing(self._connect()) as db, db:
            db.execute(
                "INSERT INTO rea_cases(id, title, target_path, target_kind, status, summary, created_at, updated_at) VALUES (?, ?, ?, ?, 'open', ?, ?, ?)",
                (cid, str(title or "REA Case")[:160], str(target_path or "")[:500], str(target_kind or "binary"), str(summary or "")[:1000], now, now),
            )
        return self.get_case(cid)  # type: ignore[return-value]

    def record_inspection(self, case_id: str, *, rel_path: str, result: dict[str, Any], run_id: str = "") -> dict[str, Any]:
        if not self.get_case(case_id):
            raise FileNotFoundError(f"REA case {case_id!r} not found.")
        ev = result.get("evidence") or {}
        lims = result.get("limitations") or []
        now = time.time()
        aid = f"art_{uuid.uuid4().hex[:10]}"
        fid = f"fnd_{uuid.uuid4().hex[:10]}"
        with closing(self._connect()) as db, db:
            db.execute(
                "INSERT INTO rea_artifacts(id, case_id, path, sha256, size_bytes, kind, metadata_json, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (aid, case_id, rel_path, str(ev.get("sha256") or ""), int(ev.get("size_bytes") or 0), str(result.get("kind") or ""), json.dumps(ev)[:32000], now),
            )
            db.execute(
                "INSERT INTO rea_findings(id, case_id, run_id, kind, title, evidence_json, limitations, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (fid, case_id, run_id, str(result.get("kind") or ""), f"{result.get('kind', 'inspection')}: {rel_path}", json.dumps(ev)[:32000], json.dumps(lims), now),
            )
            db.execute("UPDATE rea_cases SET updated_at=? WHERE id=?", (now, case_id))
        return self.get_case(case_id)  # type: ignore[return-value]

    def delete_case(self, case_id: str) -> bool:
        with closing(self._connect()) as db, db:
            cur = db.execute("DELETE FROM rea_cases WHERE id=?", (case_id,))
            return cur.rowcount > 0


rea_store = ReaStore()
