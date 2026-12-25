# PhiPro Smart Panel – Home Assistant Integration

Version **1.0.0** – Produktive Multi-Domain-Integration für PhiPro Smart Home Panel (ab Android-App **2.0.0**).

## Was ist neu in 1.0.0?
- **Automatische Erfassung ohne Einzelauswahl:** Alle regulären Entitäten, Geräte und Räume werden automatisch erkannt – auch in großen Haushalten mit **1.000–3.000+ Entitäten** und bei **neu hinzugefügten Geräten**.
- **Optionale Einschränkungen:** Nach Wunsch jederzeit nach Raum, Gerät, Geräteklasse (`domain` / `device_class`) oder einzelnen Entitäten eingrenzbar.
- **19 steuerbare Standard-Geräteklassen mit serverseitiger Validierung:** `light` (inkl. Helligkeit & Farbtemperatur), `switch`, `input_boolean`, `climate`, `cover`, `valve`, `fan`, `humidifier`, `water_heater`, `media_player`, `vacuum`, `lawn_mower`, `scene`, `button`, `input_button`, `number`, `input_number`, `select`, `input_select` sowie Anzeige für `sensor`, `binary_sensor` und `weather`.
- **Fail-Closed-Sicherheit:** Sensible Domänen (`lock`, `alarm_control_panel`, `camera`, `person`, `device_tracker`, `zone`, `calendar`, `script`, `automation`, `update`, `shell_command`, `siren`, `remote`, …) sowie Diagnose- und Konfigurationsentitäten bleiben serverseitig strikt gesperrt. Keine Admin-Tokens, kein beliebiger Service-Aufruf.
- **Einfache Einmalcode-Kopplung:** Gut lesbarer Code (`pp1_XXXX-XXXX-XXXX`, 10 Minuten gültig) mit pro-Gerät-Schlüssel (`pt1_...`).

## Installation & Update über HACS
1. Home Assistant sichern.
2. Falls noch nicht vorhanden: In HACS unter *Benutzerdefinierte Repositorys* `https://github.com/phiprosoft/phipro-ha-smart-panel-integration` (Kategorie *Integration*) hinzufügen.
3. Integration installieren bzw. über HACS auf **1.0.0** aktualisieren und Home Assistant neu starten.
4. **Update von 0.1.3:** Bestehende Kopplungen (`token`) und Freigaben werden automatisch und verlustfrei auf Schema v2 migriert. Um alle regulären Geräte automatisch freizugeben, unter *Einstellungen → Geräte & Dienste → PhiPro Panel → Konfigurieren* einfach **„Alle regulären Geräte & Räume automatisch“** wählen – eine Neukopplung des Tablets ist nicht nötig.
5. **Neueinrichtung:** *Integration hinzufügen → PhiPro Panel*, Modus wählen, *Absenden* klicken und den Einmalcode innerhalb von 10 Minuten in der PhiPro Android-App eingeben.

## Herkunft
Ausschließlich die Home-Assistant-Integrationskomponente aus dem PhiPro-Projekt (ohne Android-Quellcodes oder Zugangsdaten).
