# Toutes les requêtes Bluetooth de la NEO Latte

*[English version](BLUETOOTH.md)*

Tout ce que l'appli officielle Android (5.7.9) sait demander, et ce que l'intégration en fait. « Testé » veut dire vu en fonctionnement sur une vraie machine. Le détail du décodage est dans [PROTOCOL.md](PROTOCOL.md), les précautions dans [COMMANDS.md](COMMANDS.md) (en anglais).

Les canaux à quatre chiffres commençant par 0 sont l'abrégé de `28faXXXX`.

## Lectures (aucun effet sur la machine)

| Canal | Donnée renvoyée | Dans Home Assistant | Implémenté | Testé |
| --- | --- | --- | --- | --- |
| `0101` | Numéro de série | Page de l'appareil | Oui | Oui |
| `0102` | Horloge, heure locale | Capteur Horloge | Oui | Non |
| `0103` | État de l'appairage | Sert seulement à l'ajout | Oui | Oui |
| `0105` | Code à usage unique (16 octets) pour signer une recette | Aucune : inutile sans la signature de Nestlé | Non | Non |
| `0201` | État (19 valeurs) | Capteur État | Oui | Oui |
| `0202` | Code d'erreur | Capteur Erreur | Oui | Oui |
| `0203` | 10 alertes | 10 capteurs d'alerte | Oui | Deux sur dix |
| `0204` | Progression, de 0 à 1000 | Capteur Progression, en % | Oui | Oui |
| `0302` | Réponse à la dernière commande | Sert à toutes les commandes | Oui | Oui |
| `0303` | Couleur et mode du voyant, voyant de connexion, veille active | 3 capteurs et l'interrupteur Veille active | Oui | Non |
| `0304` | Mesures en direct : températures, débit, pompe, volume, moteurs, vanne, lecteurs | 14 capteurs | Oui | Non |
| `0305` | 14 compteurs | 14 capteurs | Oui | Oui |
| `0306` | Journal des boissons, une entrée | Action `read_log` (brut), code de la capsule | En partie | Toujours vide jusqu'ici |
| `0307` | Journal des événements, une entrée | Action `read_log` (brut) | En partie | Toujours vide jusqu'ici |
| `82f21932` | Wi-Fi : état, réseau, adresses | 3 capteurs, détails en attributs | Oui | Non |
| `82f21934` | Réseaux Wi-Fi à portée | Sert à l'action `connect_wifi` | En partie | Non |
| `82f21935` | Adresse MAC Wi-Fi | Capteur | Oui | Non |
| `82f21936` | Région du cloud | Capteur | Oui | Non |
| `167e312a` | État de la mise à jour | Capteur | Oui | Non |
| `2a26` | Version du firmware | Page de l'appareil et capteur | Oui | Non |
| `2a28` | Version du logiciel | Capteur | Oui | Non |
| `2a24, 2a29` | Modèle et fabricant | Non lus : valeurs fixes sur la page de l'appareil | Non | Non |

## Commandes (écrites sur `0301`, réponse sur `0302`)

| N° | Paramètres | Réponse | Effet | Dans Home Assistant | Implémenté | Testé |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | — | `OK` ou `PAR` (refus) | Fait couler la boisson | Bouton Lancer la boisson | Oui | Oui |
| 2 | — | `OK` ou `PAR` (refus) | Rince à l'eau chaude | Bouton | Oui | Non |
| 3 | — | `OK` ou `PAR` (refus) | Lance un détartrage | Bouton | Oui | Non |
| 4 | — | `OK` ou `PAR` (refus) | Arrête l'action en cours | Bouton | Oui | Non |
| 5 | seuil (2 octets) | `OK` ou `PAR` (refus) | Règle le seuil de détartrage côté capsule | Nombre | Oui | Non |
| 6 | enregistrer, lancer, recette, signature | `OK` ou `PAR` (refus) | Enregistre ou lance une recette personnalisée | Aucune : signature de Nestlé requise | Non | Non |
| 7 | code de la capsule | `OK` ou `PAR` (refus) | Efface une recette capsule enregistrée | Action `reset_recipe` | Oui | Non |
| 8 | 0 / 1 | `OK` ou `PAR` (refus) | Coupe ou active la veille active | Interrupteur | Oui | Non |
| 9 | 0 / 1 | `OK` ou `PAR` (refus) | Coupe ou active les mesures en direct | Interrupteur Mode mesures en direct | Oui | Non |
| 10 | position (1 octet) | Recette capsule enregistrée | Aucun | Action `read_recipe` | Oui | Non |
| 11 | ? | ? | Lire une recette par capsule | Aucune : format inconnu | Non | Non |
| 12 | — | Codes capsule et lait | Aucun | Bouton, et automatique après une lecture | Oui | Oui |
| 13 | — | `OK` ou `PAR` (refus) | Scanne la capsule insérée | Bouton Lire la capsule | Oui | Oui |
| 14 | ? | ? | Calibre le bloc capsule | Aucune : format inconnu | Non | Non |
| 15 | code de la capsule | `OK` ou `PAR` (refus) | Efface une recette lait enregistrée | Action `reset_recipe` | Oui | Non |
| 16 | ? | ? | Lire une recette lait par capsule | Aucune : format inconnu | Non | Non |
| 17 | position (1 octet) | Recette lait enregistrée | Aucun | Action `read_recipe` | Oui | Non |
| 18 | seuil (2 octets) | `OK` ou `PAR` (refus) | Règle le seuil de détartrage côté lait | Nombre | Oui | Non |
| 19 | — | `OK` ou `PAR` (refus) | Mode nettoyage de l'aiguille | Bouton | Oui | Non |
| 250 | code fixe | `OK` ou `PAR` (refus) | Réinitialisation d'usine | Bouton | Oui | Non |

## Autres écritures (aucune donnée renvoyée)

| Canal | Effet | Dans Home Assistant | Implémenté | Testé |
| --- | --- | --- | --- | --- |
| `0102` | Règle l'heure | Bouton | Oui | Non |
| `0103` | Autorise un nouvel appairage | Sert seulement à l'ajout | Oui | Oui |
| `0104` | Modes technicien et test | Aucune : code secret requis | Non | Non |
| `0205` | Relie la machine à un compte Nestlé | Aucune : valeur fournie par Nestlé | Non | Non |
| `0306, 0307` | Passe à l'entrée suivante du journal | Action `read_log` avec *entrée suivante* | Oui | Non |
| `82f21931` | Rejoint un réseau Wi-Fi | Action `connect_wifi`, adresse automatique seulement | En partie | Non |
| `82f21933` | Cherche les réseaux Wi-Fi | Sert à l'action `connect_wifi` | En partie | Non |
| `82f21936` | Change la région du cloud | Aucune : valeur liée au compte | Non | Non |
| `167e3129` | Cherche (0) ou lance (1) une mise à jour | 2 boutons | Oui | Non |
| `43af0001` | Commandes de test d'usine (20 octets) | Aucune : format inconnu | Non | Non |
