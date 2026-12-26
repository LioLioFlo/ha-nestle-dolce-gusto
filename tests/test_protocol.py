"""Decoder tests."""

from custom_components.nestle_dolce_gusto import protocol as p


def test_decoders() -> None:
    assert p.parse_state(b"\x0d\x00") == "preheating"
    assert p.parse_state(b"\xff\x00") is None
    assert p.parse_error(b"\x00\x00") == "no_error"
    assert p.parse_error((10005).to_bytes(2, "little")) == "heater"
    assert p.parse_error(b"\x63\x00") == "other"
    assert p.parse_alerts(b"\x03\x02") == {
        "descaling_needed",
        "no_water",
        "needle_service",
    }
    assert p.parse_active_standby(b"\x01\x01\x01\x00") is False
    assert p.parse_serial(b"ABC123\x00\x00") == "ABC123"
    counters = p.parse_counters(b"".join(i.to_bytes(2, "little") for i in range(14)))
    assert counters["pod_drinks"] == 0
    assert counters["hot_water_servings"] == 13
    assert p.parse_capsule_code(bytes(90)) is None
    assert p.parse_capsule_code(bytes(71) + b"\x6d\x00") == 109


def test_short_data() -> None:
    for parse in (p.parse_state, p.parse_error, p.parse_alerts, p.parse_progress):
        assert parse(b"") is None
    assert p.parse_active_standby(b"") is None
    assert p.parse_capsule_code(b"") is None
    assert p.parse_counters(b"\x01") == {}
