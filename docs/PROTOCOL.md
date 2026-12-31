# NEO Latte Bluetooth protocol

Interoperability notes, written from observing a NEO Latte and studying the official Android app. Values are little-endian. UUIDs are `28faXXXX-a1e2-4dd9-8f1e-68b50f63cdef`; the advertised service is `0100`.

This is the NEO Latte (N2) only. In the official app, the NEO Caffè (N1) has a separate protocol under `a062XXXX-f0f3-4cc9-bfc6-199b7e4bee2f`, not documented here.

**Checked on a machine**: pairing, reconnecting, serial number, state and counters. **From the app only**: error and alert codes, extraction log, live measurements, Wi-Fi layout, update status, and most actions.

| Characteristic | Content |
| --- | --- |
| `0101` | Serial number, text |
| `0103` | Pairing status: 0 not paired, 1 paired, 2 pairing enabled |
| `0201` | State, u16 |
| `0202` | Error, u16 |
| `0203` | Active alerts, u16 bit field |
| `0204` | Brewing progress, u16, in tenths of a percent. Goes back to 0 at each step of a drink; a meaningless 4000 was seen once |
| `0301` | Action request: action id (1 byte), then its parameters |
| `0302` | Action response, text: starts with `OK`, or `PAR` for a bad parameter. Action 12 returns two 4-digit hexadecimal codes, pod then pouch, `FFFF` when absent or not read yet |
| `0303` | LED colour, LED mode, connectivity LED, active standby (1 byte each) |
| `0304` | Live measurements, only in monitoring mode: time u32, target and heater temperature (tenths of °C), flow, pump, volume, motor positions and currents, valve, capsule readers |
| `0305` | 14 lifetime counters, u16 each |
| `0306` | Extraction log entry; recipe id at offset 71, u16 |

Other services:

| Characteristic | Content |
| --- | --- |
| `82f21932-f300-4e71-b5f5-714578020395` | Wi-Fi: BSSID, DNS 1 and 2, gateway, mask, IPv4 address, state u16, network name (32 bytes) |
| `82f21935-f300-4e71-b5f5-714578020395` | Wi-Fi MAC address |
| `82f21936-f300-4e71-b5f5-714578020395` | Cloud region, 2 letters |
| `167e3129-a9ff-11e9-a2a3-2a2ae2dbcce4` | Update command: 0 check, 1 start |
| `167e312a-a9ff-11e9-a2a3-2a2ae2dbcce4` | Firmware update: 0 up to date, 1 available, 2 in progress |
| `2a26`, `2a28` | Firmware and software versions, text |

The clock (`0102`) counts seconds since 1970 in local time, u32. The event log (`0307`) and the extraction log move forward when `0a` is written to them.

Names for each value are in [`protocol.py`](../custom_components/nestle_dolce_gusto/protocol.py).

## Pairing

1. Connect and write `02` to `0103`.
2. Read `0103` until it returns `02`.
3. Start Bluetooth pairing. Without step 1 the machine refuses it.

On later connections, encrypt the link with the stored key and do not write to `0103`. Before encryption, protected characteristics return "insufficient encryption" and `0103` reads `00`.

## Extraction log

It read as all zeros in the only test so far. Moving to the next entry requires a write, which might remove data the official app needs, so the integration only does it on request.

## Actions

See [COMMANDS.md](COMMANDS.md).

## Sleep

Measured twice on one NEO Latte: the machine stopped advertising about 5 minutes after the last connection. Connecting every 15 seconds kept it awake for at least 90 minutes.

## Personalised drink (action 6)

Observed once, on a NEO Latte, with a Lungo set to its largest volume and +5 °C.

1. The app reads the one-time code (`0105`).
2. It asks Nestlé's servers to sign the drink, sending the capsule code, the
   machine model, the one-time code, and the chosen volume and temperature
   levels (`0` is the default, for example `-2` to `2` for the volume and
   `-1` to `1` for the temperature). The servers answer with the recipe and
   an ECDSA signature.
3. The app writes to `0301`: `06`, then this text:

   `<run><store> <recipe> <signature>`

   `run` and `store` are `0` or `1`. The signature is `r` then `s`, 64
   hexadecimal characters each.
4. The machine answers `OK`, starts the drink, and changes the one-time code,
   so the same order should not work twice (not tried).

The app sent `10`: run now, do not store. The stored recipe kept its default
volume and temperature. The effect of `store` has not been observed.

Pod recipe, fields separated by `/`, for the Lungo:

| | Default | Largest, +5 °C |
|---|---|---|
| Field 3, volume (unit unknown) | 1161 | 1670 |
| Field 9, temperature, °C | 78 | 83 |
| Field 14, capsule code | 111 | 111 |

Fields 11 and 12 of the stored recipe moved slightly after the drink (280 to
277, 740 to 739): the machine seems to adjust them itself. The app shows the
two volumes as 120 and 160 ml.
