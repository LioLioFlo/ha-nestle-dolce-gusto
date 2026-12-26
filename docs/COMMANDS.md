# Commands

**Every control is disabled by default, for safety.** Some of them pour very hot water or a drink, and Home Assistant cannot see whether a cup is in place. Enable only what you need, on the device page, under the disabled entities.

The commands come from studying the official app. The last column says which ones were tried on a real NEO Latte, see the [test plan](TEST_PLAN.md).

**To make a drink:** insert the capsule, place a cup, then press *Start drink*. The machine first reads the capsule (about 15 seconds, one test), then pours. If it does not accept the capsule, nothing is started.

| Control | Id | Sent only when the machine is | What can happen | Tested |
| --- | --- | --- | --- | --- |
| Start drink (button) | 1 | Ready, or waiting for a capsule: it is then read first | Pours a hot drink: cup needed | Yes, once |
| Start rinsing (button) | 2 | Without capsule | Pours hot water: container needed | No |
| Start descaling (button) | 3 | Without capsule | Long cycle with descaler: large container needed | No |
| Stop (button) | 4 | Any state | Stops the current action; liquid may still drip | No |
| Active standby (switch) | 8 | Any state | Changes a setting | No |
| Identify capsule (button) | 12 | Any state | Asks for the codes of the inserted capsules, once they were read | Yes, on an Espresso Intense |
| Read capsule (button) | 13 | Any state | Starts the capsule reader; the machine becomes ready | Yes, once |
| Needle cleaning mode (button) | 19 | Any state | Moves parts for maintenance: keep hands away | No |

"Ready" and "without capsule" are the same conditions as in the official app. The automatic reading is an addition of this integration, not tested on a machine yet. The state is read just before sending. A command is sent once and never repeated, even if the confirmation is lost: look at the machine before pressing again.

**Stop is not an emergency stop.** It goes through Bluetooth and may take several seconds. Use the machine's own button.

## Known, but without any control

| Function | Id | Why |
| --- | --- | --- |
| Change a recipe | 6 | Needs a signature made by Nestlé's servers |
| Factory reset | not published | Erases the machine's settings |
| Unit calibration | 14 | Factory or repair function |
| Descaling thresholds | 5, 18 | Could hide a real need for descaling |
| Read or reset stored recipes | 7, 10, 11, 15, 16, 17 | Effect not understood well enough |
| Monitoring mode | 9 | Purpose not understood |
| Wi-Fi, clock, account token, firmware update, technician modes | other channels | Could cut the machine off from the official app or damage it |
