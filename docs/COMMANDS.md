# Commands

**Every control is disabled by default, for safety.** Some of them pour very hot water or a drink, and Home Assistant cannot see whether a cup is in place. Enable only what you need, on the device page, under the disabled entities.

The commands come from studying the official app. The last column says which ones were tried on a real NEO Latte, see the [test plan](TEST_PLAN.md).

**To make a drink:** insert the capsule, place a cup, press *Read capsule*, wait for the *Ready* state (about 15 seconds), then press *Start drink*. Inserting the capsule is not enough. Once a capsule has been read, Home Assistant asks for its code by itself, once, and shows its name; *Identify capsule* only repeats that question.

| Control | Id | Sent only when the machine is | What can happen | Tested |
| --- | --- | --- | --- | --- |
| Start drink (button) | 1 | Ready | Pours a hot drink: cup needed | Yes |
| Start rinsing (button) | 2 | Without capsule | Pours hot water: container needed | No |
| Start descaling (button) | 3 | Without capsule | Long cycle with descaler: large container needed | No |
| Stop (button) | 4 | Any state | Stops the current action; liquid may still drip | No |
| Active standby (switch) | 8 | Any state | Changes a setting | No |
| Monitoring mode (switch) | 9 | Any state | Turns the live measurements on or off | No |
| Read a stored recipe (`read_recipe` action) | 10, 17 | Any state | Returns the recipe at one position, changes nothing | No |
| Identify capsule (button) | 12 | Any state | Asks for the codes of the inserted capsules, once they were read | Yes, on an Espresso Intense |
| Read capsule (button) | 13 | Any state | Starts the capsule reader; the machine becomes ready | Yes |
| Needle cleaning mode (button) | 19 | Any state | Moves parts for maintenance: keep hands away | No |

"Ready" and "without capsule" are the same conditions as in the official app. The state is read just before sending. A command is sent once and never repeated, even if the confirmation is lost: look at the machine before pressing again.

**Stop is not an emergency stop.** It goes through Bluetooth and may take several seconds. Use the machine's own button.

## Settings and maintenance

None of these was tried on a real machine. The buttons and numbers are disabled by default. The actions marked "blocked" need *Allow sensitive actions* in the options of the integration.

| Control | Sent | What can happen |
| --- | --- | --- |
| Descaling thresholds (2 numbers) | 5, 18 | Could hide a real need for descaling. The machine cannot tell the current value, so it cannot be put back |
| Set the clock (button) | clock channel | Sets the local time |
| Check for a firmware update (button) | update channel | Asks Nestlé's server through the machine |
| Start the firmware update (button) | update channel | Cannot be undone; a new firmware could break this integration |
| Factory reset (button) | 250 | Erases the machine's settings and probably its pairings |
| `reset_recipe` action, blocked | 7, 15 | Erases the stored recipe of one capsule |
| `read_log` action, blocked with *next* | log channels | Moving forward could make the official app miss an entry |
| `connect_wifi` action, blocked | Wi-Fi channel | A mistake cuts the machine off from the official app |

## Known, but not possible or not understood

| Function | Id | Why |
| --- | --- | --- |
| Send a personalised recipe | 6 | Needs a signature made by Nestlé's servers |
| Technician modes | other channel | Need a secret code that the machine checks |
| Unit calibration, read a recipe by capsule | 14, 11, 16 | Named in the app but never sent by it: format unknown |
| Factory test commands | other channel | Format unknown |
| Account token and cloud region | other channels | Values issued by Nestlé, tied to the account; the region is only shown |
