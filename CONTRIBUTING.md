# Contributing

Contributions are welcome, especially from owners of other machines or in other countries.

## Report a capsule

Open an issue with the code shown by the *Capsule* sensor (attribute `pod_code` or `pouch_code`), the exact name on the box and your country. Or edit `custom_components/nestle_dolce_gusto/capsules.py`.

## Report another machine

Open an issue with the model name and the Bluetooth **service UUIDs** it advertises (*Settings > Devices & services > Bluetooth > Advertisement monitor*).

The **NEO Caffè** (N1) is the most useful one to add. According to the official app, it advertises `a0620100-f0f3-4cc9-bfc6-199b7e4bee2f` and uses its own protocol. Confirming that UUID on a real machine is a good first step.

**Never post** your machine's serial number, its Bluetooth name (it contains the serial number), MAC addresses, pairing keys, Wi-Fi passwords or raw Bluetooth captures. Do not upload the official app or its decompiled code either.

## Develop

Needs Python 3.14.

```sh
pip install -r requirements_test.txt
python tests/install_ha_requirements.py
ruff check . && ruff format --check .
pytest
```

Anything that makes the machine heat, move or pour must be disabled by default and tested with a cup in place.
Changes that work around the protection of Dolce Gusto's servers are not accepted.
