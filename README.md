# Thermal Energy Manager (TEM)

**Version 0.2.2 – Simulation und isolierter virtueller Ausführungstest**

Native Custom Integration für Home Assistant. Ziel: mehrere Wärmequellen, Speicher und Heizkreise anlagenabhängig koordinieren. Diese Version zeigt Messwerte und modellhafte Anforderungen an. Sie ersetzt keine vorhandenen Automationen. Optionaler, zeitbegrenzter Ausführungstest ausschließlich am isolierten virtuellen Helfer; keine realen Aktor-Schaltbefehle.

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
- Betriebsmodus: standardmäßig nur lesend; optionaler 15-Minuten-Ausführungstest eines ausgewählten Modells auf einem dedizierten, nicht mit der Anlage verbundenen HA-Helfer. Start nur nach expliziter Bestätigung, Stop oder Ablauf, Neustart/Reload beendet den Test. Kein physischer Aktorpfad.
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

### Update von 0.1.0 / 0.2.0 / 0.2.1

- Dateien im Repository aktualisieren, eine Version 0.2.2 veröffentlichen, anschließend in HACS aktualisieren und Home Assistant neu starten.
- Vorhandenen Integrationseintrag nicht löschen. Die bestehenden Sensor-IDs und gespeicherten Zuordnungen bleiben unverändert.
- Bei Bedarf den Browser neu laden. Unter **Diagnose** die tatsächlichen Messwerte und Entitätszuordnungen prüfen. Älteres Meldealter kann von konstanten Temperaturen oder einer unterbrochenen Übertragung stammen. Nicht als bestätigte Live-Messung Interpretieren. Keine vorhandene Automation deaktivieren.
- Falls die Seitenleiste nicht sichtbar ist, als Administrator anmelden und die HA-Protokolle auf TEM-Fehler prüfen.

### Bidirektionalen CT-Sensor konfigurieren

1. Integrationsoptionen → Netzstrom und PV → Netzleistungsmessung: **Ein bidirektionaler CT-Sensor**.
2. Sensor zuordnen. In HA und Solix anhand bekannter Bezugs- und Einspeisesituationen das Vorzeichen prüfen.
3. Positiv = Netzbezug oder positiv = Einspeisung wählen. Solange die Richtung nicht bestätigt ist, bleibt die Nettoberechnung unbekannt; Rohleistung bleibt sichtbar.
4. Überprüfen: Bezug und Einspeisung werden als nichtnegative Werte angezeigt. Netto-Netzleistung ist immer Bezug minus Einspeisung, bei Einspeisung also negativ. Rechnerischer Überschuss ist max(0, Einspeisung − Bezug). Alter, Verfügbarkeit und Einheit bleiben geprüft.
5. Die bisherigen getrennten Zuordnungen können erhalten bleiben; sie werden im CT-Modus nicht gelesen. Umgekehrt wird der CT-Sensor im getrennten Modus ignoriert.

### Isolierter Ausführungstest

- In Home Assistant unter Helfer einen **Schalter (input_boolean)** mit der exakten Entity-ID `input_boolean.tem_ausfuehrungstest` anlegen. Er darf mit **keiner Automation, keinem Skript und keinem realen Aktor** verknüpft sein. Den Helfer niemals an eine physische Steuerung anbinden.
- Integrationsoptionen → Betriebsmodus und Ausführungstest → **Ausführungstest – nur virtueller Helfer** und Modell (Solar Haus, Solar Garage oder Garagebeladung) auswählen. Anschließend bleibt der Test noch inaktiv.
- Im TEM-Panel → Übersicht → Betriebsmodus bestätigen, dass der Helfer keine Anlage steuert, und den Test für 15 Minuten starten.
- TEM spiegelt nur boolesche, hinsichtlich HA-Meldealter bestätigte Modellzustände in diesen Helfer, niemals in Anlagenaktoren. Bei unklarer Aktualität, fehlendem Wert, Ausfall oder Initialisierung kein Testbefehl. Bei Fehler/Rückmeldung fehlt: Stopp.
- Testende über die Schaltfläche, Zeitlimit, Reload oder Neustart; bereits ausgelöste Aktionen können noch abgeschlossen werden. Helfer bleibt im letzten Zustand. Konfigurierte Testbereitschaft bleibt erhalten, die Freigabe dagegen nicht.
- „Nur lesend“ wieder auswählen, wenn der Test abgeschlossen ist. Bestehende Automationen unverändert lassen. Eine produktive Heizungsregelung ist **nicht implementiert**.

Alternative manuelle Installation: Nur den Ordner `custom_components/thermal_energy_manager` mit seinen Unterordnern in das gleichnamige Verzeichnis unter dem HA-Konfigurationsordner kopieren und neu starten.

Die Version wurde auf eine HA-Version ab 2025.10.0 ausgerichtet. Die vollständige Laufzeitkompatibilität mit Home Assistant/HACS ist noch nicht verifiziert. Es wurde keine reale Anlage angeschlossen.

## Entwickeln

```bash
python -m unittest discover -s tests -v
python -m compileall -q custom_components
node --check custom_components/thermal_energy_manager/frontend/panel.js
node tests/test_frontend.cjs
```

Die Python-Kerntests und der Frontend-Test mit simulierten HA-Snapshots sind lokal ausgeführt. Vollständiger HA-Laufzeittest, visueller Browsertest und HACS-Validierung stehen für 0.2.2 noch aus. Die mitgelieferten GitHub-Actions sind dafür vorbereitet; das ist kein Nachweis bereits erfolgreicher CI.

## Dokumentation

- [Technische Roadmap](docs/ARCHITEKTUR.md)
- [Sicherheits- und Freigabegrenzen](SECURITY.md)
- [Änderungsprotokoll](CHANGELOG.md)

## Status

Die freie Modulanzahl, volle thermische Regelung, Heizkreis-/TRV-Bedarfsmodelle, Warmwasser/Zirkulation, Prognosen, Langzeitstatistik, automatische Benachrichtigungen, Export/Import und Optimierung mit Bestätigung sind **Roadmap**. Das aktuelle Panel zeigt das feste Referenzmodell; die Eingabe erfolgt über die Integrationsoptionen. Produktive Steuerung bleibt deaktiviert. HACS-Aufnahme in den Standardkatalog ist nicht erfolgt.

## Lizenz

MIT (vorgeschlagen für die spätere Veröffentlichung).
