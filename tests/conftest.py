import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest


@pytest.fixture(autouse=True)
def _reset_clock_save_state():
    """Stop a debounced save before a config-path patch is removed."""
    yield
    from worldclocks import config as config_mod

    timer = config_mod._save_timer
    if timer is not None and timer.isActive():
        timer.stop()
    config_mod._save_pending_cfg = None
