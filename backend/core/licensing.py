"""Offline licence keys for Private Agent.

No licence server, no phone-home, no account, no telemetry. A key is a signed
string the app verifies locally with an embedded secret. That makes it
crackable by anyone willing to patch one function - which is fine. You are
selling convenience and updates, not DRM. Piracy of a $29 tool by 2% of buyers
costs less than the subscription infrastructure you did not build.

Key format:
    PA-<TIER>-<EXPIRY>-<BODY>
    TIER    : TRIAL | SOLO | STUDIO | AGENCY  (free-form up to 8 chars)
    EXPIRY  : YYYYMMDD, or LIFETIME
    BODY    : Crockford base32, 20 chars = 100 bits of HMAC-SHA256

Binding:
    pass machine="<fingerprint>" at mint time to bind the key to one machine.
    pass machine="" for a portable key.

Tiers are advisory: the app reads them to unlock feature flags, but a SOLO key
can set any setting a STUDIO key can. Upsell by making the paid tier genuinely
better, never by crippling the free one.
"""

import base64
import hashlib
import hmac
import os
import re
import sys
import uuid
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path

# Replace before shipping. Anyone with the source has this value, by design.
LICENCE_SECRET = b"REPLACE-THIS-WITH-32-RANDOM-BYTES-BEFORE-SHIPPING"

_ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"  # Crockford: no I, L, O, U
_BODY_CHARS = 20
_PATTERN = re.compile(r"^PA-([A-Z0-9]{2,8})-(LIFETIME|\d{8})-([0-9A-HJKMNP-TV-Z]{20})$")

TIER_CAPS = {
    "TRIAL":   {"agents": 1, "scheduled_jobs": 1, "cloud_escalation": False},
    "SOLO":    {"agents": 4, "scheduled_jobs": 5, "cloud_escalation": True},
    "STUDIO":  {"agents": 16, "scheduled_jobs": 25, "cloud_escalation": True},
    "AGENCY":  {"agents": 64, "scheduled_jobs": -1, "cloud_escalation": True},
}


# --- encoding ----------------------------------------------------------------

def _b32(data: bytes) -> str:
    number = int.from_bytes(data, "big")
    out = []
    for _ in range(_BODY_CHARS):
        out.append(_ALPHABET[number & 31])
        number >>= 5
    return "".join(reversed(out))


def _sign(tier: str, expiry: str, machine: str) -> str:
    message = f"{tier}|{expiry}|{machine}".encode()
    digest = hmac.new(LICENCE_SECRET, message, hashlib.sha256).digest()
    return _b32(digest[:13])  # 13 bytes = 104 bits -> 21 symbols, trimmed to 20


# --- machine fingerprint -----------------------------------------------------

def fingerprint() -> str:
    """Stable per-machine identifier. Changes on reinstall of the OS, by design."""
    parts = [platform_node(), platform_machine(), _volume_serial()]
    joined = "|".join(p or "" for p in parts)
    return hashlib.sha256(joined.encode()).hexdigest()[:32]


def platform_node() -> str:
    return uuid.getnode().__str__()


def platform_machine() -> str:
    return os.environ.get("COMPUTERNAME") or os.uname().nodename if hasattr(os, "uname") else os.environ.get("COMPUTERNAME", "")


def _volume_serial() -> str:
    """Windows C: volume serial. Empty string elsewhere."""
    if sys.platform != "win32":
        return ""
    try:
        import ctypes
        serial = ctypes.c_ulong(0)
        ok = ctypes.windll.kernel32.GetVolumeInformationW(
            ctypes.c_wchar_p("C:\\"), None, 0, ctypes.byref(serial),
            None, None, None, 0)
        return f"{serial.value:08X}" if ok else ""
    except Exception:
        return ""


# --- public API --------------------------------------------------------------

@dataclass
class Licence:
    valid: bool
    tier: str = "TRIAL"
    expiry: str = ""
    bound: bool = False
    reason: str = ""

    def caps(self) -> dict:
        return dict(TIER_CAPS.get(self.tier, TIER_CAPS["TRIAL"]))

    def expired(self) -> bool:
        if self.expiry in ("", "LIFETIME"):
            return False
        try:
            return datetime.strptime(self.expiry, "%Y%m%d").date() < date.today()
        except ValueError:
            return True


def mint(tier: str, expiry: str = "LIFETIME", machine: str = "") -> str:
    """Create a key. Keep this offline; distribute only the finished strings."""
    tier = tier.upper()
    if tier not in TIER_CAPS:
        raise ValueError(f"Unknown tier {tier!r}. Choose from {sorted(TIER_CAPS)}.")
    if expiry != "LIFETIME":
        datetime.strptime(expiry, "%Y%m%d")  # raises on bad input
    return f"PA-{tier}-{expiry}-{_sign(tier, expiry, machine)}"


def verify(key: str, machine: str = "") -> Licence:
    """Validate a key against the local secret. Never raises."""
    key = (key or "").strip().upper().replace(" ", "")
    match = _PATTERN.match(key)
    if not match:
        return Licence(False, reason="malformed")

    tier, expiry, body = match.group(1), match.group(2), match.group(3)

    for candidate in (machine, ""):
        if hmac.compare_digest(_sign(tier, expiry, candidate), body):
            licence = Licence(True, tier=tier, expiry=expiry,
                              bound=bool(candidate), reason="ok")
            if licence.expired():
                licence.valid = False
                licence.reason = "expired"
            return licence

    return Licence(False, tier=tier, expiry=expiry, reason="signature_mismatch")


def load(key_path: Path | None = None, machine: str | None = None) -> Licence:
    """Read a key from disk and verify it against this machine."""
    path = key_path or (Path.home() / ".private_agent" / "licence.key")
    machine = fingerprint() if machine is None else machine
    try:
        key = path.read_text(encoding="utf-8").strip()
    except OSError:
        return Licence(False, reason="no_key")
    return verify(key, machine)


def save(key: str, key_path: Path | None = None) -> Path:
    path = key_path or (Path.home() / ".private_agent" / "licence.key")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(key.strip() + "\n", encoding="utf-8")
    return path


# --- CLI: python -m backend.core.licensing -----------------------------------

def _main(argv: list[str]) -> int:
    if not argv or argv[0] in {"-h", "--help"}:
        print("usage: python -m backend.core.licensing <mint|verify|machine>")
        print("       mint <TIER> [YYYYMMDD|LIFETIME] [--bind]")
        print("       verify <KEY>")
        print("       machine")
        return 0

    command = argv[0]
    if command == "machine":
        print(fingerprint())
        return 0

    if command == "mint":
        if len(argv) < 2:
            print("mint requires a tier")
            return 2
        tier = argv[1]
        expiry = argv[2] if len(argv) > 2 and not argv[2].startswith("-") else "LIFETIME"
        machine = fingerprint() if "--bind" in argv else ""
        print(mint(tier, expiry, machine))
        return 0

    if command == "verify":
        if len(argv) < 2:
            print("verify requires a key")
            return 2
        result = verify(argv[1], fingerprint())
        print(f"valid={result.valid} tier={result.tier} expiry={result.expiry} "
              f"bound={result.bound} reason={result.reason}")
        return 0 if result.valid else 1

    print(f"unknown command {command!r}")
    return 2


if __name__ == "__main__":
    raise SystemExit(_main(sys.argv[1:]))
