# Änderungen

## 0.2.0 — zentrale Oberfläche und Diagnose

- Admin-Seitenleistenpanel mit Anlagenbild, Modellentscheidungen, Diagnose und Konfigurationsübersicht.
- Gruppierte Optionen; vorhandene 0.1.0-Konfiguration und Sensor-IDs werden beibehalten.
- Lokales Ereignisprotokoll mit 90-Tage-/10.000-Ereignis-Grenze; neueste 200 Einträge im Panel.
- Ursachenbezogene Messwertdiagnose, Normalisierung von Einheiten, getrenntes Alter für Leistungswerte und gerundete Temperaturdifferenzen.
- Zusätzliche Python- und Frontend-Tests. Weiterhin ausschließlich lesend; keine Aktorsteuerung.

## 0.1.0 — Entwicklungsvorschau

- Lesende HA Custom Integration mit grafischer Entitätsauswahl.
- Zwei Solarthermie-Differenzmodelle und temperaturbasierte Garagenbelade-Modellbedingung.
- Geschätzte Garagenwärmeenergie, Netzüberschuss und Messwertdiagnose.
- HACS-Metadaten, CI und Unit-Tests.
- Keine echte Anlagensteuerung, keine automatische Desinfektion, noch keine individuelle Anlagenvisualisierung.
