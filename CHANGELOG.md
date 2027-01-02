# Änderungen

## 0.4.1 – Abweichungsliste für den Probelauf

- Eigene Liste „Probelauf: Abweichungen“ unter Entscheidungen: Beginn, Dauer, Entscheidung und Grund. Andere Protokolleinträge verdrängen sie nicht, ein Neustart löscht sie nicht.
- Je Gruppe: verglichene Zeit und Zahl der Einschaltungen. So ist zu sehen, was im Probelauf wirklich vorkam.
- Schaltregeln unverändert.

## 0.4.0 – Anlagensteuerung als Hauptsystem

- Neue Anlagensteuerung: Ölheizung mit Zeitplan und Legionellenschutz, Transferpumpen als Paar, Solar Haus mit Schichtpumpe, Solar Garage. Regeln wie in der bisherigen Automation.
- Probelauf in der Simulation: TEM vergleicht sich mit der Automation und protokolliert Abweichungen ab 150 s.
- Schutz gegen doppelte Steuerung: TEM schaltet nur, wenn die zugeordnete Automation aus ist. Das gilt auch für die Feststoffpumpe.
- Warnung, wenn weder Automation noch TEM die Anlage steuert.
- Fehlgeschlagene Befehle werden wiederholt, statt das Modul zu sperren. Eine lokale Reglerfreigabe ist für die Anlagensteuerung nicht nötig.

## 0.3.2 – Transferpumpen laufen immer gemeinsam

- Transferpumpe zur Garage und Transferpumpe von Garage sind ein Paar: ein gemeinsamer Befehl, gemeinsam ein und gemeinsam aus. Die bisherige gegenseitige Verriegelung entfällt.
- Wird eine der beiden von außen geschaltet, zieht TEM die andere sofort nach statt erst im nächsten 10-s-Zyklus.
- Melden nach drei Versuchen nicht beide EIN, schaltet TEM beide aus und zeigt eine Störung.
- Beide Pumpen müssen für Live freigegeben, bestätigt und mit lokaler Freigabe versehen sein.

## 0.3.1 – Live-Steuerung der Feststoffpumpe

- TEM schaltet die Feststoffpumpe nach dem 60-°C-Kontakt: Ein nach 60 s, Mindestlaufzeit 10 min, Aus nach 5 min durchgehend inaktivem Kontakt. Alle drei Zeiten sind einstellbar, die Einschaltverzögerung bis 120 s.
- Unbekannter Kontakt schaltet nie aus. Schaltungen der lokalen Notfallschaltung werden übernommen, unbestätigte Befehle nach 20 s wiederholt.
- Neuer Optionsbereich „Live-Freigabe Feststoffpumpe“, standardmäßig aus. Shelly-Notfall-Skript und Test in docs/FESTSTOFFPUMPE.md.

## 0.3.0 – Betriebsstrategie und erweiterte Live-Pumpenmodule

- Simulation/Live ohne Testhelfer; reale Schaltanforderungen zusätzlich für Schichtung, Speichertransfer und drei Heizkreise unter separaten unabhängigen lokalen Freigaben.
- Normale Solar-Ladezielwerte 75/85 °C als einstellbare Vorschläge; getrennt von weiterhin unbestätigten Herstellergrenzen. Bestehende 3/2 K, 60/60 s und 55/52 °C, 10 min werden beibehalten.
- Raum-/Heizbedarf über lokale Binärsignale oder mehrere Thermostate; Wärmebedarf, dynamische Reserve, Transfertrend, Öl-/WP-Bedarfsmodelle, Zirkulationsbedarf und Feststoffpumpenwechsel im Panel.
- Kein Schreibpfad zu Feststoffpumpe, Öl, Trinkwasserzirkulation oder Wärmepumpe. Keine Trinkwasserhygiene- oder unabhängige Schutzregelung.
- Zusätzliche lokale Modell- und Freigabeprüfungen. Keine verifizierte reale Anlageninbetriebnahme.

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
