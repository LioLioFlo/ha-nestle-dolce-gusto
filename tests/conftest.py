"""Test fixtures. All identifiers are fictional."""

import pytest


@pytest.fixture(autouse=True)
def _setup(enable_custom_integrations, enable_bluetooth):
    """Load the custom integration with a fake Bluetooth stack."""
