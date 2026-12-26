# Dolce Gusto NEO for Home Assistant

Read a Nescafé Dolce Gusto **NEO** coffee machine in Home Assistant, over local Bluetooth. No account and no cloud.

> **Early test version (0.1.0), read-only.** It cannot start a drink. Unofficial project, not affiliated with or endorsed by Nestlé or Dolce Gusto. Use it at your own risk.

*[Résumé en français plus bas.](#en-français)*

## What you get

| Entity | Notes |
| --- | --- |
| State | Asleep, preheating, ready, brewing, rinsing... |
| Running, problem, error | |
| Descaling needed, water missing | From the machine's own alerts |
| Active standby | Read only |
| 14 lifetime counters | Drinks, rinses, descalings, errors... |
| Capsule | **Experimental**, see below |
| Progress | Disabled by default, unit not verified |

Several machines can be added; each one gets its own device.

The machine only talks while it is awake. Home Assistant then reads it at most once a minute, so a short event can be missed. Counters keep their last value while the machine sleeps, and are empty after a Home Assistant restart until the next wake-up.

## Requirements

- Home Assistant 2026.10 or newer.
- An [ESPHome Bluetooth proxy](https://esphome.io/components/bluetooth_proxy.html) with active connections, close to the machine. The protocol was tested through an ESP32-C3 with ESPHome 2026.12.2 and these settings:

  ```yaml
  esp32_ble:
    io_capability: none
    auth_req_mode: bond

  bluetooth_proxy:
    active: true
  ```

  Whether those `esp32_ble` settings are strictly needed is not known. A Bluetooth adapter plugged into the Home Assistant machine has not been made to work so far.

The pairing key is stored in the proxy. Erasing or replacing the proxy means pairing again.

## Installation

1. In HACS, open the menu, choose *Custom repositories*, and add `https://github.com/LioLioFlo/dolce-gusto-neo` as an *Integration*. Or copy `custom_components/dolce_gusto_neo` into your `config/custom_components` folder.
2. Restart Home Assistant.
3. Close the Dolce Gusto app and press a button on the machine to wake it.
4. In *Settings > Devices & services*, add the discovered machine and submit. Pairing does not start any drink.

To remove it, delete the integration entry, remove it from HACS (or delete the folder), and restart.

## Known limitations

- **Personalised drinks are not possible.** To change the temperature or volume, the official app sends a one-time code from the machine to Nestlé's servers, which return a signed recipe. That signature is not produced in the app or by the machine, so it cannot be made locally.
- **No cloud features.** Dolce Gusto's servers reject direct requests from programs (HTTP 403) through an anti-bot protection. This project does not try to get around it. An official access offered by Nestlé would be welcome.
- **The capsule list does not update itself**, for the same reason. It ships with the integration and is updated with new versions. Unknown codes are shown as `Unknown capsule (code X)`; please report them.
- **The capsule sensor is experimental.** The link between the code in the machine's log and the capsule has not been confirmed on a real drink yet.
- **No controls yet.** Starting, stopping, rinsing or changing the standby setting has not been tested.
- Tested on a single NEO Latte. Other machines are welcome, see [CONTRIBUTING.md](CONTRIBUTING.md).

## Troubleshooting

- *Machine not found*: wake it, and move the proxy closer.
- *Could not connect*: close the official app on every phone; only one connection seems to work at a time.
- *Pairing refused*: wake the machine again and retry once. Avoid many quick attempts.

Protocol notes are in [docs/PROTOCOL.md](docs/PROTOCOL.md).

## En français

Cette intégration lit une machine Dolce Gusto NEO dans Home Assistant, en Bluetooth local, sans compte ni cloud : état, alertes, erreurs et compteurs. Elle est en lecture seule et ne peut pas lancer de boisson.

Il faut un proxy Bluetooth ESPHome près de la machine. Après l'installation, fermez l'app Dolce Gusto, réveillez la machine, puis ajoutez-la dans *Paramètres > Appareils et services*.

La personnalisation des boissons n'est pas possible : chaque recette modifiée doit être signée par les serveurs de Nestlé, qui refusent les programmes. Pour la même raison, la liste des capsules est mise à jour avec les nouvelles versions, pas automatiquement.
