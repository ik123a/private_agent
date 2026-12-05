"""Credential persistence using Windows DPAPI; fail closed elsewhere."""
import ctypes
import json
import os
from pathlib import Path
from backend.core.paths import DATA_DIR

SECRET_FIELDS = {'settingKeyNvidia', 'settingKeyOpenai', 'settingKeyAnthropic',
                 'settingKeyCustom', 'settingBackendToken', 'tgBotToken',
                 'discordBotToken', 'discordWebhook', 'slackSigningSecret',
                 'slackBotToken', 'composioApiKey', 'githubToken',
                 'linearToken', 'elevenlabsApiKey'}


class Blob(ctypes.Structure):
    _fields_ = [('size', ctypes.c_ulong), ('data', ctypes.POINTER(ctypes.c_ubyte))]


def _protect(data, decrypt=False):
    if os.name != 'nt':
        raise RuntimeError('Saved credentials require Windows DPAPI; use environment variables on this OS.')
    buffer = ctypes.create_string_buffer(data)
    source = Blob(len(data), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_ubyte)))
    target = Blob()
    if decrypt:
        ok = ctypes.windll.crypt32.CryptUnprotectData(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(target))
    else:
        ok = ctypes.windll.crypt32.CryptProtectData(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(target))
    if not ok:
        raise ctypes.WinError()
    try:
        return ctypes.string_at(target.data, target.size)
    finally:
        free = ctypes.windll.kernel32.LocalFree
        free.argtypes = [ctypes.c_void_p]
        free.restype = ctypes.c_void_p
        free(ctypes.cast(target.data, ctypes.c_void_p))


class CredentialStore:
    def __init__(self, path=None):
        self.path = Path(path or DATA_DIR / 'credentials.dat')

    def _read(self):
        if not self.path.exists():
            return {}
        return json.loads(_protect(self.path.read_bytes(), decrypt=True).decode('utf-8'))

    def get(self, name):
        return self._read().get(name)

    def set_many(self, values):
        records = self._read()
        records.update({k: v for k, v in values.items() if k in SECRET_FIELDS and isinstance(v, str) and v})
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix('.tmp')
        temporary.write_bytes(_protect(json.dumps(records).encode()))
        temporary.replace(self.path)


def load_settings():
    path = DATA_DIR / 'settings.json'
    config = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
    if not isinstance(config, dict):
        raise ValueError('Settings must be an object.')
    vault = CredentialStore()
    config.update(vault._read())
    return config
