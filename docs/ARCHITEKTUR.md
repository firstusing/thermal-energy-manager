# Architektur und Entwicklungsplan

## Leitbild

Generische Home-Assistant-Integration mit deutschsprachiger zentraler Anlagenübersicht, modularen Wärmequellen, Speichern und Verbrauchern. Entitäten und Räume werden lokal zugeordnet. Keine privaten Entitätsnamen, Adressen, Fotos, Zugangsdaten oder Betriebsdaten werden in einem öffentlichen Repository gespeichert.

## Stand 0.4.1

- Config Flow und Options Flow: feste Rollen für eine Referenz-Topologie, optionale Entitätszuordnung über grafische Selektoren. Beliebige Modulinstanzen folgen in einer späteren Version.
- Coordinator: HA-Zustände alle zehn Sekunden lesend abfragen; 60 s Initialisierung; Einheit, Plausibilität und Alter prüfen; ältere Temperaturmeldungen bleiben lesbar und als Aktualität offen gekennzeichnet. Strikte Prüfung intern optional, bei Leistungen obligatorisch. Ein regelmäßig neu veröffentlichtes, aber veraltetes VBus-Signal kann dadurch nicht sicher erkannt werden; eine eigene Quell-Telemetrie ist geplant.
- Core: reine Hysterese-, Timer- und Energie-Rechenfunktionen. Keine Home-Assistant-Abhängigkeit.
- Sensor-Plattform: Modellergebnisse und aggregierte Diagnose. Ein Sensorzustand ist kein Nachweis der realen Aktorwirkung. Das Modul Garage simuliert nur die Temperatur- und Zeitkomponente einer Beladeberechtigung, nicht die tatsächliche Ladeleistung oder eine Sicherheitsfreigabe.
- Panel: admin-geschützte WebSocket-Schnittstelle, responsives Schema, Entscheidungen, Diagnose und Konfigurationsübersicht.
- Journal: lokale persistente Zustands- und Entscheidungsereignisse, 90 Tage / höchstens 10.000, 200 im Panel.
- Probelauf (`trial.py`): Abweichungen zur bisherigen Automation, getrennt vom Journal gespeichert, höchstens 200.
- Options Flow: nach Themen gruppiert, erhält die bisherigen Zuordnungen.
- Strategy: Temperaturdifferenzen, dynamische Heizwasserreserve, TRV-/Bedarfsmeldungen, Öl-/WP-Bedarf und Transfertrend. Pumpentakten wird gezählt.
- Feststoffpumpe (`wood.py`): Zeitregelung nach 60-°C-Kontakt. Läuft vor den anderen Modulen, übernimmt externe Schaltungen und wiederholt fehlgeschlagene Befehle, statt sich zu sperren.
- Anlagensteuerung (`plant.py`): Regeln der bisherigen Automation für Öl, Transfer und Solar, mit Probelauf und Schutz gegen doppelte Steuerung. Ist sie aktiv, ruhen `live.py` für Solar und Schichtung sowie `transfer.py`. Siehe [ANLAGENSTEUERUNG.md](ANLAGENSTEUERUNG.md).
- Transferpumpen (`transfer.py`): beide Pumpen sind ein Paar mit einem gemeinsamen Schaltbefehl. Eine einzeln laufende Pumpe wird sofort bei der Zustandsmeldung angeglichen, auch während Initialisierung oder Sperre.
- Live-Pfad für normale Solarthermie, Schichtung, Speichertransfer und Heizkreispumpen nur nach separat bestätigten lokalen Schutz-/Ausfallfunktionen, aktiver lokaler Freigabe, gültiger Temperaturgrenzen und eindeutiger Schaltzuständigkeit; unabhängige Hysterese mit Rückmeldungsüberwachung. Öl nur über die Anlagensteuerung, Warmwasserzirkulation und Wärmepumpe ohne Schreibpfad. Simulation sendet keinerlei Anlagen-Schaltbefehle.

## Vorgesehene Architektur

Konfigurationsmodell -> Leseschicht -> validierte Momentaufnahme -> Module -> zentrale Entscheidung -> protokolliertes Modellresultat.
Ein separater Aktoradapter für acht normale Pumpen ist vorhanden, darf aber nur nach dokumentierter modulspezifischer Freigabe verwendet werden.

| Bereich | Entwurf / nächste Schritte |
|---|---|
| Speicher | Zonen, reale Volumina und Anschlusspositionen; relative Wärmereserve; passive Zirkulation; Transferwirksamkeit und Leitungslaufzeit |
| Holz | 60 °C Temperatursignal; Ölsperre; Schichtpumpe; normale Überschussbeladung nach 55 °C in beiden Zonen für 10 min, Pause bei 52 °C. Unabhängige Wärmeabfuhr hat stets Vorrang. |
| Solar | Je Kollektor separate Differenz- und Zeitparameter; Wärmeaufnahmefähigkeit, Frost- und Stagnationskonzept vor Regelung überprüfen |
| Öl | Bedarfsgerechte Ergänzung, kein Laden der Garage mit Öl als Ziel. Brennerfreigabe ist nicht tatsächlicher Brennerbetrieb. Heizzeitprofil 05:00–22:00 als frühere Vorgabe; dynamischer Warmwasserbedarf separat. |
| Heizkreise | Beliebige Heizkreis-/Raumzuordnung, frei wählbare climate-Entitäten; 22/20 °C als einstellbare Raumkomfortvorgaben. Mindestvolumenstrom und Mischventile vor Pumpensteuerung prüfen. Kein starrer Sommer-/Winterkalender. |
| Warmwasser | Eigener Bedarfs- und Zirkulationsmanager; Trinkwasserhydraulik, Temperaturmessung und Hygiene vor automatischer Desinfektion klären. |
| Wärmepumpe | Optionales lesendes Monitoring mit Nennwerten und Ein-/Austritt, Betrieb/Freigabe, Leistung; initial deaktiviert (0.2.1). PV-Optimierung und Regelung erst später nach Prüfung der Herstellervorgaben. Netzleistung: getrennte oder signed CT-Messung mit bestätigter Vorzeichenkonvention (0.2.2). |
| Prognose | Ertragsprognose physikalisch getrennt von PV-Prognose; keine automatische Komfortabsenkung ohne Freigabe. |
| Diagnose | Wiederholung kritisch 5 min, Warnung 30 min, Initialisierung 60 s, geplantes Entscheidungsprotokoll 90 Tage, Entwarnung; Störungsbestätigung quittiert Meldung, nicht Fehler oder Sperre. |
| UI | Eine zentrale responsive deutschsprachige Seitenleisten-Oberfläche, helle/dunkle Themes, Live-Hydraulikschema, gekennzeichnete Schätzungen, Details und Trends. Keine weitere Lovelace-Karte erforderlich. |
| Optimierung | Änderungsvorschläge aus Historie; alle Parameteränderungen bedürfen ausdrücklicher Nutzerbestätigung. |
| Daten | Konfigurationsexport/-import mit Version und Validierung, lokale Historie, keine Zugangsdaten im Repository. |

## Stufen

1. Lesende Integration und Konfiguration (0.1.0).
2. Zentrale Visualisierung, gruppierte Konfiguration und dauerhaftes Entscheidungs-/Diagnoseprotokoll (0.2.0). Das Anlagenmodell nutzt weiterhin feste Referenzrollen.
3. Speicher- und Wärmequellenmodelle, Messqualitätsdiagnostik, zusätzliche Tests.
4. Zentrale Visualisierung und Konfiguration.
5. Heizkreise, TRVs, Warmwasser und Zirkulation als getrennte Module.
6. PV/Wärmepumpe, Prognose, Statistik und Optimierungsvorschläge.
7. Testinstallation und parallele Simulation unter realen Betriebsbedingungen.
8. Erst nach fachlicher Klärung und expliziter Freigabe: kontrollierte Entwicklung einer produktiven Regelung.

## Teststrategie

Pure Unit-Tests (Timer, Hysterese, fehlende Daten, Neustart), HA-Konfigurations-/Reload-Tests, simulierte Ausfälle, konkurrierende Anforderungen, Sensoralter/Einheiten, unabhängiger Regelungsadaptertest, HACS-Validierung, visuelle und manuelle Inbetriebnahmetests. Die tatsächlich verfügbare Wärme muss als Schätzung und nicht als gemessene Leistung gekennzeichnet werden.
