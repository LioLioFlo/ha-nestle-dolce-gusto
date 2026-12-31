# Nestlé Dolce Gusto for Home Assistant

Community integration to follow a Nescafé Dolce Gusto **NEO Latte** coffee machine in Home Assistant over local Bluetooth. No account and no cloud.

> **Early test version (0.4.1).** Pairing and a first reading work in Home Assistant on one NEO Latte. Three commands were tried once: read capsule, identify capsule and start drink. Use it at your own risk.

> **Community project, not an official product.** Nestlé, Nescafé, Dolce Gusto and NEO are registered trademarks that belong to their respective owners. They are used here only to say which machines this integration works with. This project is not affiliated with, sponsored by or endorsed by Nestlé. The Nescafé Dolce Gusto logo belongs to its owner, is used for identification only, and is not covered by the MIT license of this repository.

*[Résumé en français plus bas.](#en-français)*

## Which machine?

There are two NEO machines. **Only the NEO Latte works for now.**

| | NEO Latte | NEO Caffè |
| --- | --- | --- |
| Drinks | Black coffee and milk drinks (coffee pod and milk pouch) | Black coffee only |
| Water tank | 1.3 L | 1 L, smaller machine |
| Launched in France | 2023 | 2025 |
| Internal name | N2 | N1 |
| Bluetooth service | `28fa0100-...` | `a0620100-...` |
| This integration | Tested on one machine | **Not supported yet**, not discovered |

Both have Wi-Fi and Bluetooth, but the official app talks to them with two different protocols. NEO Caffè owners are welcome to help, see [CONTRIBUTING.md](CONTRIBUTING.md). Older Dolce Gusto machines, such as the Genio S, are not supported either.

## What you get

| Entity | Notes |
| --- | --- |
| State | Asleep, preheating, ready, brewing, rinsing... |
| Error | |
| 10 alerts | Descaling needed, water missing, door open, bin removed... |
| Lights, Wi-Fi, firmware | Button light, Wi-Fi state and address, versions, update status |
| Live measurements | Temperatures, flow, pump... Disabled by default, only filled in monitoring mode, never tested |
| 14 lifetime counters | Drinks, rinses, descalings, errors... |
| Capsule | **Experimental**, see below |
| Progress | In percent, disabled by default. A drink in several steps goes back to 0 at each step |
| 11 buttons, 2 switches and 2 numbers | **All disabled by default for safety**, see below |

Several machines can be added; each one gets its own device.

The machine only talks while it is awake. Home Assistant reads it about every 15 seconds after it wakes up and while something changes. After one minute without any change, it leaves the machine alone for almost 6 minutes, because each connection restarts its sleep timer (measured at about 5 minutes on a NEO Latte). A short event, or a drink made during that pause, can therefore show up late. Counters keep their last value while the machine sleeps, and are empty after a Home Assistant restart until the next wake-up.

The entities follow what the machine offers over Bluetooth, nothing is made up. What is left out, and why, is in the [table of every Bluetooth request](docs/BLUETOOTH.md).

Four actions take parameters, none tested yet: `read_recipe`, `read_log`, `reset_recipe` and `connect_wifi`. The ones that change or remove something stay blocked until *Allow sensitive actions* is turned on in the options of the integration.

## Controls are hidden for safety

Start drink, stop, rinsing, descaling, needle cleaning, capsule reading, active standby, monitoring mode, descaling thresholds, clock, firmware update and factory reset exist, but **every one is disabled by default**. Some pour very hot liquid, and Home Assistant cannot see whether a cup is in place. Never put them in an automation that can run while nobody is there.

The [command list](docs/COMMANDS.md) shows each command, whether it has a button and whether it was tested. See also the [test plan](docs/TEST_PLAN.md).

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

1. In HACS, open the menu, choose *Custom repositories*, and add `https://github.com/LioLioFlo/ha-nestle-dolce-gusto` as an *Integration*. Or copy `custom_components/nestle_dolce_gusto` into your `config/custom_components` folder.
2. Restart Home Assistant.
3. Close the Dolce Gusto app and press a button on the machine to wake it.
4. In *Settings > Devices & services*, add the discovered machine and submit. Pairing does not start any drink.

To remove it, delete the integration entry, remove it from HACS (or delete the folder), and restart.

## Known limitations

- **Personalised drinks are not possible.** To change the temperature or volume, the official app sends a one-time code from the machine to Nestlé's servers, which return a signed recipe. That signature is not produced in the app or by the machine, so it cannot be made locally.
- **No cloud features.** Dolce Gusto's servers reject direct requests from programs (HTTP 403) through an anti-bot protection. This project does not try to get around it. An official access offered by Nestlé would be welcome.
- **The capsule list does not update itself**, for the same reason. It ships with the integration and is updated with new versions. Unknown codes are shown as `Unknown capsule (code X)`; please report them.
- **The capsule sensor is experimental.** The link between the code in the machine's log and the capsule has not been confirmed on a real drink yet.
- Tested on a single NEO Latte. The NEO Caffè and other machines are not supported yet, see [Which machine?](#which-machine).

## Troubleshooting

- *Machine not found*: wake it, and move the proxy closer.
- *Could not connect*: close the official app on every phone; only one connection seems to work at a time.
- *Pairing refused*: wake the machine again and retry once. Avoid many quick attempts.

Protocol notes are in [docs/PROTOCOL.md](docs/PROTOCOL.md).

## En français

Cette intégration suit une machine Dolce Gusto **NEO Latte** dans Home Assistant, en Bluetooth local, sans compte ni cloud : état, alertes, erreurs et compteurs. Les commandes (boisson, arrêt, rinçage, détartrage...) existent, mais **tous les boutons sont désactivés par défaut, par sécurité** : certains font couler un liquide très chaud. Seules trois commandes ont été essayées, une fois chacune, sur une vraie machine : lire la capsule, l'identifier et lancer la boisson. Voir la [liste des commandes](docs/COMMANDS.md).

**Projet communautaire, non officiel.** Nestlé, Nescafé, Dolce Gusto et NEO sont des marques déposées qui appartiennent à leurs propriétaires respectifs. Ce projet n'est ni affilié à Nestlé, ni approuvé par Nestlé. Le logo Nescafé Dolce Gusto appartient à son propriétaire, sert uniquement à identifier la marque et n'est pas couvert par la licence MIT du projet.

La **NEO Caffè** (cafés noirs uniquement) n'est pas encore prise en charge : elle utilise un autre protocole Bluetooth.

Il faut un proxy Bluetooth ESPHome près de la machine. Après l'installation, fermez l'app Dolce Gusto, réveillez la machine, puis ajoutez-la dans *Paramètres > Appareils et services*.

La personnalisation des boissons n'est pas possible : chaque recette modifiée doit être signée par les serveurs de Nestlé, qui refusent les programmes. Pour la même raison, la liste des capsules est mise à jour avec les nouvelles versions, pas automatiquement.
