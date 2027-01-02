# Thermal Energy Manager (TEM)

**Version 0.4.1 – Simulation / Live**

Native Custom Integration für Home Assistant. Ziel: mehrere Wärmequellen, Speicher und Heizkreise anlagenabhängig koordinieren. Im Modus Simulation werden keine Anlagenaktoren geschaltet. Im Live-Modus kann TEM die ausdrücklich freigegebenen normalen Pumpenregelungen für Solarthermie, Schichtung, Speichertransfer, Heizkreise und die Feststoffpumpe übernehmen, ausschließlich unter unabhängig wirksamer lokaler Schutz- und Ausfallregelung. Öl, Trinkwasser und Wärmepumpe bleiben Modell/Monitoring.

## Was bereits enthalten ist

- Zentrale deutschsprachige Seitenleiste **Thermal Energy Manager** (nur für HA-Administratoren) mit Live-Anlagenbild, Übersicht, Entscheidungen, Diagnose und Konfiguration.
- Lesende Darstellung der tatsächlichen HA-Schaltmeldungen getrennt von modellhaften Anforderungen; Aktualisierung ca. alle 10 s.
- Messwertdiagnose mit Rohwert, Einheit, Meldezeit, Alter und Fehlergrund; W/kW und °C/°F werden normalisiert.
- Ältere HA-Temperaturmeldungen bleiben in der Anzeige erhalten, sofern Wert und Einheit plausibel sind. Die Aktualität ist dann offen; betroffene Modelle sind gekennzeichnet (Simulation). Optional kann die Altersgrenze für Modellberechnungen strikt angewendet werden. Die Netzleistungsprüfung bleibt unverändert streng.
- Optionales Wärmepumpen-Monitoring (standardmäßig deaktiviert), hydraulisch Keller unten unten → Wärmepumpe → Keller oben unten. Konfigurierbare Nennwerte 900 W elektrisch / 2.000 W thermisch; optionale Entitäten für Ein-/Austritt, Betrieb, Freigabe und gemessene Leistung. Keine Leistungsangaben werden aus Nennwerten als Messdaten erfunden.
- Lokal gespeichertes Entscheidungsprotokoll: bis zu 90 Tage und 10.000 Ereignisse (je nachdem, welche Grenze zuerst erreicht ist); die Oberfläche zeigt die neuesten 200.
- Deutschsprachige Konfigurationsmaske und nach Themen gruppierte Optionen, keine fest eingebauten Anlagen-Entity-IDs.
- Lesende Zuordnung von Temperatur-, Leistungs-, Binär- und Schaltentitäten.
- Zwei unabhängige Solar-Differenzmodelle (3/2 K, je 60 s voreingestellt).
- Temperaturbasierte Modellfreigabe für Überschussbeladung (beide Kellerzonen 55 °C über 10 min, Pause bei 52 °C).
- Geschätzte Wärmereserve aus drei gleich großen Garagen-Speicherzonen; vorläufiger Volumenwert 861 l ist editierbar, kein Messwert.
- Wahlweise getrennte positive Netzbezugs-/Einspeisewerte oder ein vorzeichenbehafteter bidirektionaler CT-Netzsensor (W/kW). Nur die gewählte Quelle wird genutzt. Vorzeichenrichtung muss bestätigt werden; keine automatische Annahme. Der Messpunkt muss in beiden Modi den gesamten Netzanschlusspunkt erfassen. Native Sensoren für Bezug, Einspeisung und Netto-Netzleistung (Bezug positiv).
- Betriebsmodus: zwei Optionen, Simulation oder Live. Keine virtuellen Helfer, kein Zeitlimit. Live-Schaltpfade für beide Solarpumpen, die Schichtpumpe, zwei Transferpumpen und drei Heizkreispumpen nach separater fachlicher Freigabe und eindeutiger Zuordnung. Kein Befehl bei unklaren Daten oder Schutz-/Grenzwertverletzung.
- Native Diagnose- und Modellsensoren mit Status-Attributen. Unbekannte oder unplausible Werte sowie zu alte Leistungswerte werden nicht durch Null ersetzt.
- Unabhängig testbarer Python-Kern, CI-Konfiguration, HACS-Metadaten.

Die Temperatur-, Zeit- und Volumenvorgaben sind Modellparameter, **keine sicheren Betriebsgrenzen**. Eine erfüllte Modellbedingung ist keine Pumpenfreigabe. Die Rohdaten-Aktualität am Feldbus, tatsächlicher Volumenstrom und unabhängige Sicherheitseinrichtungen werden dadurch nicht nachgewiesen.

## Installation zum Testen

1. Bestehende Automationen unverändert lassen. HA-Konfiguration sichern.
2. Repository [firstusing/thermal-energy-manager](https://github.com/firstusing/thermal-energy-manager) mit den Dateien dieses Projekts befüllen.
3. In HACS das Repository als benutzerdefiniertes Repository vom Typ **Integration** hinzufügen. Bei einem privaten Repository ist eine zugriffsberechtigte GitHub-Authentifizierung nötig; siehe [HACS private repositories](https://www.hacs.xyz/docs/faq/private_repositories/).
4. Herunterladen und Home Assistant neu starten.
5. Einstellungen > Geräte & Dienste > Integration hinzufügen > Thermal Energy Manager.
6. Sensoren und Aktoren über die Liste zuordnen. Nicht vorhandene Entitäten können leer bleiben. Unbedingt unverfälschte Temperaturmesswerte wählen; insbesondere keine Sollwertanhebung auf Sensortemperaturen addieren.
7. Parameter und Entitätszuordnung sind in den Optionen der Integration änderbar.
8. Die erzeugten Entities erscheinen beim Gerät „Thermal Energy Manager“. Das TEM-Panel ist in der Seitenleiste für Administratoren sichtbar. Die Konfigurationsansicht verlinkt auf die nativen HA-Integrationsoptionen.

### Update von 0.1.0 bis 0.3.0

- Dateien im Repository aktualisieren, eine Version 0.4.1 veröffentlichen, anschließend in HACS aktualisieren und Home Assistant neu starten.
- Vorhandenen Integrationseintrag nicht löschen. Die bestehenden Sensor-IDs und gespeicherten Zuordnungen bleiben unverändert.
- Bei Bedarf den Browser neu laden. Unter **Diagnose** die tatsächlichen Messwerte und Entitätszuordnungen prüfen. Älteres Meldealter kann von konstanten Temperaturen oder einer unterbrochenen Übertragung stammen. Nicht als bestätigte Live-Messung Interpretieren. Keine vorhandene Automation deaktivieren.
- Falls die Seitenleiste nicht sichtbar ist, als Administrator anmelden und die HA-Protokolle auf TEM-Fehler prüfen.

### Bidirektionalen CT-Sensor konfigurieren

1. Integrationsoptionen → Netzstrom und PV → Netzleistungsmessung: **Ein bidirektionaler CT-Sensor**.
2. Sensor zuordnen. In HA und Solix anhand bekannter Bezugs- und Einspeisesituationen das Vorzeichen prüfen.
3. Positiv = Netzbezug oder positiv = Einspeisung wählen. Solange die Richtung nicht bestätigt ist, bleibt die Nettoberechnung unbekannt; Rohleistung bleibt sichtbar.
4. Überprüfen: Bezug und Einspeisung werden als nichtnegative Werte angezeigt. Netto-Netzleistung ist immer Bezug minus Einspeisung, bei Einspeisung also negativ. Rechnerischer Überschuss ist max(0, Einspeisung − Bezug). Alter, Verfügbarkeit und Einheit bleiben geprüft.
5. Die bisherigen getrennten Zuordnungen können erhalten bleiben; sie werden im CT-Modus nicht gelesen. Umgekehrt wird der CT-Sensor im getrennten Modus ignoriert.

### Betriebsmodus Simulation / Live

- Die ehemalige Einstellung Ausführungstest aus 0.2.2 wird als Simulation behandelt. Kein bisheriger virtueller Test aktiviert reale Aktoren.
- Integrationsoptionen → Betriebsmodus: **Simulation** oder **Live**. Keine zweite Laufzeituhr und kein manueller Testhelfer. Auswahl bleibt über Neustarts erhalten, Initialisierung und Freigabeprüfungen laufen erneut.
- Für die Live-Schaltung sind unter **Live-Freigaben Solarthermie** pro gewünschtem Modul die fachlich bestätigte Schutz-/Ausfallregelung, alleinige normale Schaltzuständigkeit, eine tatsächliche lokale Reglerfreigabe als binary_sensor (mit aktueller Meldung) und fachlich bestätigte normale Betriebsgrenzen erforderlich. Diese Werte sind absichtlich nicht voreingestellt. Keine künstliche oder ständig wahre Freigabequelle verwenden. Die unabhängige lokale Regelung muss auch bei HA-/Netzwerkausfall jederzeit Vorrang haben und beide Schaltzustände absichern.
- Unter Solarthermie muss der richtige, eindeutige real schaltbare Pumpenaktor bereits zugeordnet sein. Nicht parallel zu bisherigen Automationen oder einer anderen normalen Steuerung betreiben. Übergabe mit fachkundiger Person klären; bestehende Schutzfunktionen nicht abschalten.
- TEM schaltet nur innerhalb aller bestätigten Grenzen und mit aktuellen Messwerten, unter Nutzung der konfigurierten Ein-/Aus-Differenzverzögerungen. Bei fehlender Freigabe oder Grenzverletzung werden keine weiteren Befehle gesendet; lokale Regelung muss übernehmen. Kein Zwangs-Aus, weil dies Schutzfunktionen unterlaufen könnte. Bei unbekannter Rückmeldung/konkurrierendem Schaltzustand wird das Modul gesperrt.
- Der Wechsel auf Simulation stoppt neue TEM-Befehle, führt aber keinen pauschalen Ausschaltbefehl aus und reaktiviert keine anderen Automationen. Bereits begonnene Befehle können noch abgeschlossen werden. Geregelte Rückübernahme durch die bisher zuständige Steuerung ist erforderlich.
- Unter **Live-Freigaben Speicher und Heizkreise** sind zusätzliche normale Pumpen einzeln zuordenbar und freigebbar. Dieselben Anforderungen an nachgewiesene lokale Schutz-/Ausfallregelung, lokale Freigabe, Schaltzuständigkeit und bestätigte Speichergrenzen gelten auch hier. Die Kellergrenze und Garagengrenze befinden sich in den Solar-Live-Optionen. Bei Transfer zusätzlich hydraulische Anschlüsse/Flussrichtung, Aufnahmefähigkeit, keine konkurrierende Steuerung und unabhängige Schutz- und Verriegelungsfunktionen bestätigen. Beide Transferpumpen laufen immer gemeinsam, siehe unten; eine Verriegelung der Anlage gegen gleichzeitigen Lauf darf es daher nicht geben. Eine Temperaturänderung zeigt keinen sicheren Durchfluss an.
- Transferpumpen: TEM schaltet beide als Paar ein und aus, sobald eine Richtung angefordert wird. Beide müssen zugeordnet, freigegeben und bestätigt sein und je eine lokale Freigabe haben, sonst schaltet TEM keine von beiden. Wird eine Pumpe von außen geschaltet, zieht TEM die andere sofort nach (ein wie aus), auch bei fehlenden Messwerten oder erreichten Speichergrenzen. Ausnahme: Meldet eine lokale Freigabe AUS, wird nicht eingeschaltet. Nach einer externen Schaltung bleibt die Modellsteuerung wie bei den anderen Pumpen gesperrt, bis die Integration neu geladen wird; die Kopplung läuft weiter. Melden nach drei Versuchen nicht beide EIN, werden beide ausgeschaltet.
- Heizkreise: je Kreis ein echtes lokales Bedarfssignal oder mehrere `climate`-Entitäten mit tatsächlichem `hvac_action` auswählen. Es erfolgt keine TRV-Sollwertänderung. Den erforderlichen Mindestvolumenstrom und die lokale Pumpenfreigabe unabhängig von TEM sicherstellen. Unbekannter Bedarf sperrt Live für das betreffende Modul; Transfer erfordert aktuellen Bedarf aller drei Kreise.
- Feststoffpumpe: TEM schaltet sie nach dem 60-°C-Kontakt mit Einschaltverzögerung, Mindestlaufzeit und Ausschaltverzögerung. Voraussetzung ist die lokale Notfallschaltung auf dem Shelly, siehe [Feststoffpumpe](docs/FESTSTOFFPUMPE.md).
- **Anlagensteuerung (Hauptsystem):** übernimmt Ölheizung mit Legionellenschutz, Transferpumpen, Solar Haus mit Schichtpumpe und Solar Garage von der bisherigen Automation. Sie ersetzt für diese Pumpen die einzelnen Live-Freigaben; eine lokale Reglerfreigabe ist dafür nicht nötig. Siehe [Anlagensteuerung](docs/ANLAGENSTEUERUNG.md).
- Ohne Anlagensteuerung wird der Ölbrenner nicht geschaltet. Warmwasserzirkulation und Wärmepumpe werden nie geschaltet.

### Normale Startwerte in 0.4.1

| Parameter | Startwert |
|---|---|
| Solar Haus und Garage, Ein/Aus | 3 K / 2 K, je 60 s |
| Normale Ladeziele, Haus-Keller / Garage | 75 °C / 85 °C (Vorschlag aus Warnschwellen, keine bestätigten Herstellergrenzen) |
| Speicherbeladung | beide Kellerzonen mindestens 55 °C über 10 min; Pause bei 52 °C |
| Schichtung und Transferdifferenz | 3 K / 2 K, 60 s (vorgeschlagen) |
| Feststoffpumpe | Ein nach 60 s, Mindestlaufzeit 10 min, Aus nach 5 min Kontakt AUS |
| Komfortreferenz Tag / Nacht | 22 °C / 20 °C |
| Normales Öl-Heizzeitfenster | 05:00–22:00, nur Modell |
| WP Nennwerte | 900 W elektrisch / 2.000 W thermisch, nur Modell |

Die normalen Zielwerte sind vorbelegt, die tatsächlichen Hersteller-/Anlagengrenzen und lokalen Freigaben nicht. Die dynamische Reserve nutzt einen vorhandenen zugeordneten Heizwasser-Sollwert (z. B. einen geeigneten `input_number` mit Temperatureinheit) und die gemeldeten Heizkreisanforderungen. Sie setzt diesen Sollwert nicht selbst. Kein Legionellenprogramm, keine Frostregelung, keine autonome Brenner- oder WP-Ansteuerung. PV-Überschuss wird anhand des konfigurierten Netzsensors als Wärmepumpen-Modellanforderung verwendet; zukünftiger Solarertrag ist noch kein Steuerungseingang.


Alternative manuelle Installation: Nur den Ordner `custom_components/thermal_energy_manager` mit seinen Unterordnern in das gleichnamige Verzeichnis unter dem HA-Konfigurationsordner kopieren und neu starten.

Die Version wurde auf eine HA-Version ab 2025.10.0 ausgerichtet. Die vollständige Laufzeitkompatibilität mit Home Assistant/HACS ist noch nicht verifiziert. Es wurde keine reale Anlage angeschlossen.

## Entwickeln

```bash
python -m unittest discover -s tests -v
python -m compileall -q custom_components
node --check custom_components/thermal_energy_manager/frontend/panel.js
node tests/test_frontend.cjs
```

Die Python-Kerntests und der Frontend-Test mit simulierten HA-Snapshots sind lokal ausgeführt. Vollständiger HA-Laufzeittest, visueller Browsertest und HACS-Validierung stehen für 0.4.1 noch aus. Die mitgelieferten GitHub-Actions sind dafür vorbereitet; das ist kein Nachweis bereits erfolgreicher CI.

## Dokumentation

- [Feststoffpumpe und Shelly-Notfall-Skript](docs/FESTSTOFFPUMPE.md)
- [Technische Roadmap](docs/ARCHITEKTUR.md)
- [Sicherheits- und Freigabegrenzen](SECURITY.md)
- [Änderungsprotokoll](CHANGELOG.md)

## Status

Die freie Modulanzahl, vollständige thermische Regelung, Raum-Sollwertsteuerung, Trinkwasserregelung, Prognosen, Langzeitstatistik, automatische Benachrichtigungen, Export/Import und Optimierung mit Bestätigung sind **Roadmap**. Das aktuelle Panel zeigt das feste Referenzmodell; die Eingabe erfolgt über die Integrationsoptionen. Vollständige produktive Anlagensteuerung bleibt Entwicklungsziel; normale Pumpen-Live-Anforderungen sind nur unter den beschriebenen unabhängigen Freigaben möglich. HACS-Aufnahme in den Standardkatalog ist nicht erfolgt.

## Lizenz

MIT (vorgeschlagen für die spätere Veröffentlichung).
