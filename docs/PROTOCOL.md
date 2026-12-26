# NEO Latte Bluetooth protocol

Interoperability notes, written from observing a NEO Latte and studying the official Android app. Values are little-endian. UUIDs are `28faXXXX-a1e2-4dd9-8f1e-68b50f63cdef`; the advertised service is `0100`.

This is the NEO Latte (N2) only. In the official app, the NEO Caffè (N1) has a separate protocol under `a062XXXX-f0f3-4cc9-bfc6-199b7e4bee2f`, not documented here.

**Checked on a machine**: pairing, reconnecting, serial number, state and counters. **From the app only**: error and alert codes, progress, extraction log, actions.

| Characteristic | Content |
| --- | --- |
| `0101` | Serial number, text |
| `0103` | Pairing status: 0 not paired, 1 paired, 2 pairing enabled |
| `0201` | State, u16 |
| `0202` | Error, u16 |
| `0203` | Active alerts, u16 bit field |
| `0204` | Brewing progress, u16: 0 at the start, 1000 at the end |
| `0301` | Action request: action id (1 byte), then its parameters |
| `0302` | Action response, text: starts with `OK`, or `PAR` for a bad parameter. Action 12 returns two 4-digit hexadecimal codes, pod then pouch, `FFFF` when absent or not read yet |
| `0303` | LED colour, LED mode, connectivity LED, active standby (1 byte each) |
| `0305` | 14 lifetime counters, u16 each |
| `0306` | Extraction log entry; recipe id at offset 71, u16 |

Names for each value are in [`protocol.py`](../custom_components/nestle_dolce_gusto/protocol.py).

## Pairing

1. Connect and write `02` to `0103`.
2. Read `0103` until it returns `02`.
3. Start Bluetooth pairing. Without step 1 the machine refuses it.

On later connections, encrypt the link with the stored key and do not write to `0103`. Before encryption, protected characteristics return "insufficient encryption" and `0103` reads `00`.

## Extraction log

It read as all zeros in the only test so far. Moving to the next entry requires a write, which might remove data the official app needs, so the integration never does it.

## Actions

See [COMMANDS.md](COMMANDS.md).

## Sleep

Measured twice on one NEO Latte: the machine stopped advertising about 5 minutes after the last connection. Connecting every 15 seconds kept it awake for at least 90 minutes.
