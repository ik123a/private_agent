import asyncio
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from backend.core import connectors


@pytest.mark.parametrize("platform", ["posix", "nt"])
def test_blank_voice_text_precedes_host_and_powershell_checks(platform):
    with (
        patch.object(connectors, "os", SimpleNamespace(name=platform)),
        patch.object(connectors.shutil, "which") as locate,
    ):
        with pytest.raises(ValueError, match="cannot be empty"):
            asyncio.run(connectors.synthesize_local_sapi_wav(" \t\n "))
    locate.assert_not_called()


def test_valid_text_still_requires_windows_sapi():
    with patch.object(connectors, "os", SimpleNamespace(name="posix")):
        with pytest.raises(RuntimeError, match="only supported on Windows"):
            asyncio.run(connectors.synthesize_local_sapi_wav("Synthetic speech test"))
