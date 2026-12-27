# Änderungen

## 0.2.3 — Simulation / Live

- Betriebsmodus nur Simulation oder Live, kein virtueller Helfer und keine Testdauer. Alte Testkonfiguration fällt auf Simulation zurück.
- Realer Solar-Schaltpfad für freigegebene Module mit lokaler unabhängiger Regelung, aktuellen Freigaben, fachlich bestätigten Grenzen, eigener Hysterese und Rückmeldungsüberwachung. Keine anderen Aktoren.
- Live-Status und reale Schaltbefehle im Protokoll; Rückkehr zu Simulation beendet neue Befehle ohne pauschales Ausschalten. CT-Konfiguration unverändert.

## 0.2.2 — bidirektionale Netzmessung und Ausführungstest

- Getrennte Netzsensoren oder ein signed CT-Sensor, wählbares und explizit bestätigtes Vorzeichen; Anzeige und native Netzmesssensoren.
- Isolierter, maximal 15-minütiger Ausführungstest auf festem HA-input_boolean, nur nach expliziter Bestätigung. Nicht persistent freigegeben, kein Zugriff auf Anlagenaktoren.
- Zusätzliche Regressionstests für Vorzeichen, Datenalter, Quellenauswahl, Start/Stop, Rückmeldung und Fehler.

## 0.2.1 — Messwertalter und Wärmepumpen-Vorbereitung

- Temperaturmeldungen werden nach Ablauf der Meldealter-Hinweisschwelle nicht mehr aus der Anzeige entfernt. Unklare Aktualität bleibt sichtbar; optional strikte Altersprüfung in Modellrechnungen.
- Leistungssensoren bleiben streng altersgeprüft; unbekannte oder unplausible Werte bleiben unbekannt.
- Wärmepumpe im Schema mit eigenem Konfigurations- und Statusbereich, standardmäßig deaktiviert, Nennwerte 900/2.000 W. Optionale echte Messwerte und getrennte Betriebs-/Freigabemeldungen.
- Regressionstests für ältere Temperaturwerte, getrennte Altersprüfung, Netzsensor-Ausfall und Wärmepumpen-Monitoring. Kein Schaltpfad.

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
