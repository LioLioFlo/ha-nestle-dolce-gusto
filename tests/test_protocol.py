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
    assert p.parse_text(b"ABC123\x00\x00") == "ABC123"
    counters = p.parse_counters(b"".join(i.to_bytes(2, "little") for i in range(14)))
    assert counters["pod_drinks"] == 0
    assert counters["hot_water_servings"] == 13
    assert p.parse_capsule_code(bytes(90)) is None
    assert p.parse_capsule_code(bytes(71) + b"\x6d\x00") == 109


def test_progress_is_a_percentage() -> None:
    assert p.parse_progress((906).to_bytes(2, "little")) == 90.6
    assert p.parse_progress((1000).to_bytes(2, "little")) == 100
    assert p.parse_progress((4000).to_bytes(2, "little")) is None


def test_short_data() -> None:
    for parse in (p.parse_state, p.parse_error, p.parse_alerts, p.parse_progress):
        assert parse(b"") is None
    assert p.parse_active_standby(b"") is None
    assert p.parse_capsule_code(b"") is None
    assert p.parse_counters(b"\x01") == {}
    assert p.parse_leds(b"") == (None, None, None)
    assert p.parse_wifi(b"") == (None, None, None)
    assert p.parse_mac(b"") is None
    assert p.parse_update(b"") is None
    assert p.parse_monitoring(b"") == {}


def test_device_details() -> None:
    assert p.parse_leds(b"\x03\x01\x02\x00") == ("white", "fixed", "blinking_slow")
    wifi = bytes(22) + bytes([192, 0, 2, 10]) + b"\x03\x00" + b"Home".ljust(32, b"\0")
    assert p.parse_wifi(wifi) == ("connected", "Home", "192.0.2.10")
    details = p.parse_wifi_details(bytes(range(28)))
    assert details["bssid"] == "00:01:02:03:04:05"
    assert details["gateway"] == "14.15.16.17"
    assert p.parse_wifi_details(b"") == {}
    assert p.parse_mac(bytes.fromhex("aabbccddeeff")) == "aa:bb:cc:dd:ee:ff"
    assert p.parse_update(b"\x01") == "available"
    data = bytearray(33)
    data[6:8] = (925).to_bytes(2, "little")
    data[22] = 1
    data[27] = 5
    values = p.parse_monitoring(bytes(data))
    assert values["heater_temperature"] == 92.5
    assert values["valve_position"] == "cold"
    assert values["pod_reader_state"] == "without_code"
    assert p.parse_clock(b"\x01\x00\x00\x00") == 1
    assert p.parse_clock(b"") is None


def test_wifi_setup() -> None:
    scan = b"\x01" + b"\x04\x13" + b"Home".ljust(32, b"\0") + bytes(340)
    assert p.parse_networks(scan) == {"Home": 4}
    frame = p.wifi_setup(4, "secret")
    assert len(frame) == 119
    assert frame[0] == 4
    assert frame[21:28] == b"secret\0"
    assert frame[85] == 255
