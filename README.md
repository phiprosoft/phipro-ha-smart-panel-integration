# PhiPro Smart Panel – Home Assistant Integration

Version 0.1.3 – experimenteller Laborstand für Android 1.8.0-lab (Build 1043). Keine Produktionsfreigabe.

## Installation über HACS
1. Home Assistant sichern.
2. HACS → Benutzerdefinierte Repositorys → https://github.com/phiprosoft/phipro-ha-smart-panel-integration → Integration.
3. Integration herunterladen und Home Assistant neu starten.
4. Einstellungen → Geräte & Dienste → Integration hinzufügen → PhiPro Panel.
5. Namen und einzelne sichtbare Entitäten auswählen. Zunächst keine steuerbaren Entitäten und keinen Browserzugang freigeben.
6. Einmalcode bestätigen und innerhalb von fünf Minuten in der App mit der HTTPS-Adresse eingeben.

Unterstützt Licht, Sensoren und Binärsensoren; optional ausschließlich freigegebene einzelne Lichter schalten. Kein HA-Administrator-Token erforderlich. Gültiges HTTPS erforderlich. Kopplung durch Entfernen des Integrationseintrags widerrufen.

Der Browserzugang ist experimentell. Der Kiosk-Zwang der APK 1043 wird nicht aufgehoben. Reverse-Proxy/TLS-Kompatibilität und Betrieb auf der Zielinstanz müssen geprüft werden. HACS-Metadaten setzen vorsorglich HA 2026.12.0 oder neuer voraus; ältere Versionen sind nicht geprüft.

## Herkunft
Integrationsquellcode aus dem PhiPro-Projekt, Stand 236c03f0508450b7c7d4d53abb8a5c6072172a32. Nur die Integration wird hier veröffentlicht.
