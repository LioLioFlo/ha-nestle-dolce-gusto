# Test plan

First tests on a real NEO Latte. Stop at the first unexpected behaviour. Someone stays next to the machine for steps 2 to 4.

## 0. Preparation

- [ ] Install the current version and restart Home Assistant.
- [ ] Close the official app on every phone.

## 1. Reading only (nothing pours)

- [x] Wake the machine: it is discovered. Add it: pairing succeeds.
- [ ] Every button and the switch are disabled.
- [ ] State and counters match the machine and the official app.
- [ ] Remove the water tank: the alert appears, then clears.
- [x] Left alone, the machine falls asleep by itself (checked with 0.2.3; it did not with 0.2.1).
- [x] Let it sleep: the state becomes "asleep" and the counters stay.
- [x] Wake it: it reconnects without pairing again.
- [ ] Restart the Bluetooth proxy: it still reconnects.
- [ ] The official app still connects.

## 2. Commands that should not pour (container in place anyway)

- [ ] Active standby: change it, check it, put it back.
- [ ] Insert a capsule. Identify capsule: the name matches the box.
- [ ] Read capsule: note what the machine does.

## 3. Water (large container in place)

- [ ] With a capsule and the machine ready, Start rinsing is refused.
- [ ] Without a capsule, Start drink is refused.
- [ ] Without a capsule, Start rinsing: rinses, and the counter goes up by one.
- [ ] Start rinsing again, then Stop: note the delay.

## 4. Drink (cup in place)

- [ ] Start drink: one drink only, counter up by one, capsule name correct.
- [ ] Note the progress values, to find their unit.
- [ ] Second drink, then Stop.

## Later

- Descaling: only when the machine asks for it, with the product and a large container.
- Needle cleaning mode: only with the manual at hand.
