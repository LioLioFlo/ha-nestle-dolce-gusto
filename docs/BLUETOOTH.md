# Every Bluetooth request of the NEO Latte

*[Version française](BLUETOOTH.fr.md)*

Everything the official Android app (5.7.9) knows how to ask, and what this integration does with it. "Tested" means seen working on a real machine. Decoding details are in [PROTOCOL.md](PROTOCOL.md), precautions in [COMMANDS.md](COMMANDS.md).

Four-digit channels starting with 0 are short for `28faXXXX`.

## Reading (no effect on the machine)

| Channel | Data returned | In Home Assistant | Implemented | Tested |
| --- | --- | --- | --- | --- |
| `0101` | Serial number | Device page | Yes | Yes |
| `0102` | Clock, local time | Clock sensor | Yes | No |
| `0103` | Pairing status | Used during setup only | Yes | Yes |
| `0105` | One-time code (16 bytes) used to sign a recipe | None: useless without Nestlé's signature | No | No |
| `0201` | State (19 values) | State sensor | Yes | Yes |
| `0202` | Error code | Error sensor | Yes | Yes |
| `0203` | 10 alerts | 10 binary sensors | Yes | Two of them |
| `0204` | Progress, 0 to 1000 | Progress sensor, in % | Yes | Yes |
| `0302` | Answer to the last command | Used by every command | Yes | Yes |
| `0303` | Button light colour and mode, connectivity light, active standby | 3 sensors and the active standby switch | Yes | No |
| `0304` | Live measurements: temperatures, flow, pump, volume, motors, valve, readers | 14 sensors | Yes | No |
| `0305` | 14 lifetime counters | 14 sensors | Yes | Yes |
| `0306` | Drink log, one entry | `read_log` action (raw), capsule code | Partly | Always empty so far |
| `0307` | Event log, one entry | `read_log` action (raw) | Partly | Always empty so far |
| `82f21932` | Wi-Fi: state, network, addresses | 3 sensors, details as attributes | Yes | No |
| `82f21934` | Wi-Fi networks in range | Used by the `connect_wifi` action | Partly | No |
| `82f21935` | Wi-Fi MAC address | Sensor | Yes | No |
| `82f21936` | Cloud region | Sensor | Yes | No |
| `167e312a` | Firmware update status | Sensor | Yes | No |
| `2a26` | Firmware version | Device page and sensor | Yes | No |
| `2a28` | Software version | Sensor | Yes | No |
| `2a24, 2a29` | Model and manufacturer | Not read: fixed values on the device page | No | No |

## Commands (written to `0301`, answered on `0302`)

| Id | Parameters | Answer | Effect | In Home Assistant | Implemented | Tested |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | — | `OK` or `PAR` (refused) | Pours the drink | Start drink button | Yes | Yes |
| 2 | — | `OK` or `PAR` (refused) | Rinses with hot water | Button | Yes | No |
| 3 | — | `OK` or `PAR` (refused) | Starts a descaling cycle | Button | Yes | No |
| 4 | — | `OK` or `PAR` (refused) | Stops the current action | Button | Yes | No |
| 5 | threshold (2 bytes) | `OK` or `PAR` (refused) | Sets the pod descaling threshold | Number | Yes | No |
| 6 | run, store, recipe, signature | `OK` or `PAR` (refused) | Stores or pours a personalised recipe | None: needs Nestlé's signature | No | No |
| 7 | capsule code | `OK` or `PAR` (refused) | Resets a stored pod recipe | `reset_recipe` action | Yes | No |
| 8 | 0 / 1 | `OK` or `PAR` (refused) | Active standby off or on | Switch | Yes | No |
| 9 | 0 / 1 | `OK` or `PAR` (refused) | Live measurements off or on | Monitoring switch | Yes | No |
| 10 | position (1 byte) | Stored pod recipe | None | `read_recipe` action | Yes | No |
| 11 | ? | ? | Read a pod recipe by capsule | None: format unknown | No | No |
| 12 | — | Pod and pouch codes | None | Button, and automatic after a reading | Yes | Yes |
| 13 | — | `OK` or `PAR` (refused) | Scans the inserted capsule | Read capsule button | Yes | Yes |
| 14 | ? | ? | Calibrates the capsule unit | None: format unknown | No | No |
| 15 | capsule code | `OK` or `PAR` (refused) | Resets a stored pouch recipe | `reset_recipe` action | Yes | No |
| 16 | ? | ? | Read a pouch recipe by capsule | None: format unknown | No | No |
| 17 | position (1 byte) | Stored pouch recipe | None | `read_recipe` action | Yes | No |
| 18 | threshold (2 bytes) | `OK` or `PAR` (refused) | Sets the pouch descaling threshold | Number | Yes | No |
| 19 | — | `OK` or `PAR` (refused) | Needle cleaning mode | Button | Yes | No |
| 250 | fixed code | `OK` or `PAR` (refused) | Factory reset | Button | Yes | No |

## Other writes (no data returned)

| Channel | Effect | In Home Assistant | Implemented | Tested |
| --- | --- | --- | --- | --- |
| `0102` | Sets the clock | Button | Yes | No |
| `0103` | Allows a new pairing | Used during setup only | Yes | Yes |
| `0104` | Technician and test modes | None: needs a secret code | No | No |
| `0205` | Links the machine to a Nestlé account | None: value issued by Nestlé | No | No |
| `0306, 0307` | Moves to the next log entry | `read_log` action with *next* | Yes | No |
| `82f21931` | Joins a Wi-Fi network | `connect_wifi` action, automatic address only | Partly | No |
| `82f21933` | Looks for Wi-Fi networks | Used by the `connect_wifi` action | Partly | No |
| `82f21936` | Changes the cloud region | None: value tied to the account | No | No |
| `167e3129` | Checks for (0) or starts (1) a firmware update | 2 buttons | Yes | No |
| `43af0001` | Factory test commands (20 bytes) | None: format unknown | No | No |
