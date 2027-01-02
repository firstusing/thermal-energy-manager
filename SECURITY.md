# Sicherheit

TEM 0.4.0 bietet Simulation und bedingten Live-Betrieb für acht normale Pumpen (Solarthermie, Schichtung, Transfer, Heizkreise). Dazu kommt die Feststoffpumpe mit eigenen Regeln (docs/FESTSTOFFPUMPE.md): Sie setzt eine getestete lokale Notfallschaltung voraus, braucht aber keine Reglerfreigabe und keine Temperaturgrenzen. Öl, Trinkwasserzirkulation und Wärmepumpe sind bewusst nicht im Schreibpfad. Live erfordert nachweislich unabhängige lokale Schutz- und Ausfallregelung, fachliche Bestätigung, aktuelle lokale Freigabe, gültige Temperaturgrenzen und klare Schaltzuständigkeit. Alle Bestätigungen sind zunächst deaktiviert, Betriebsgrenzen fehlen bewusst. Software allein ist keine unabhängige Sicherheitseinrichtung.

Vor späterem produktivem Betrieb müssen insbesondere folgende Bedingungen fachlich überprüft werden:
- Feststoffkessel: unabhängige reguläre Wärmeabfuhr auch bei HA-/Netzwerkausfall, Sicherheit bei Stromausfall, thermische Ablaufsicherung, Drucksicherung, Herstelleranforderungen an Rücklauftemperatur.
- Trinkwasser: tatsächliche Medientrennung und Temperaturen, Hygiene- und Verbrühungsschutzkonzept; keine automatisierte thermische Desinfektion allein aus Heizungswasserwerten.
- Solarthermie: vorhandene Schutzmaßnahmen für Frost, Stagnation und Übertemperatur; tatsächliche Frostschutztemperatur der Flüssigkeit.
- Speichergrenzen/Volumina, hydraulische Anschlüsse und Mindestvolumenstrom der Heizkreise.
- Lokale Aktorsteuerung, Rückmeldung und Fehlerfälle. Eine USV am HA-Server schützt nicht zwangsläufig die Pumpen.
- Keine bestehende Sicherheitsfunktion umgehen. Simulationswerte sind weder Bedienanweisung noch Anlagenfreigabe.

Sicherheitsprobleme bitte vertraulich über die vom Repository-Eigentümer bereitgestellte Kontaktmöglichkeit melden. Keine persönlichen Anlagendaten in öffentlichen Issues posten.

Das Panel und die Snapshot-Schnittstelle sind auf HA-Administratoren beschränkt. Ereignisse werden lokal im HA-Speicher gehalten. Angezeigte Schaltmeldungen bestätigen weder den realen Pumpenlauf noch den Durchfluss.

Ältere HA-Temperaturmeldungen werden explizit als nicht aktuell bestätigt gekennzeichnet. Bei der optionalen strikten Prüfung werden solche Werte nicht in Modellrechnungen benutzt. Die Anzeige oder ein Modellzustand dürfen niemals als verifizierte Ist-Messung oder Aktorfreigabe verwendet werden.

Die Software kann die Herkunft einer Reglerfreigabe und Wirksamkeit physischer Schutzmaßnahmen nicht verifizieren. Es darf keine synthetische Freigabe verwendet werden. Außerhalb zulässiger Betriebsbedingungen, bei unklaren Daten, fehlender lokaler Freigabe oder Wechsel auf Simulation werden keine neuen TEM-Schaltbefehle gesendet. Ein bereits begonnener Befehl kann noch abgeschlossen werden; die lokale Steuerung muss unabhängig sicheren Betrieb gewährleisten. TEM schaltet nicht pauschal aus, da auch dies eine Schutzfunktion beeinträchtigen könnte.

Die von TEM vorgeschlagenen normalen Ladezielwerte 75/85 °C sind keine Herstellergrenzen. Eine 60-°C-Binärmeldung vom Feststoffkessel reicht nicht aus, um Restwärme oder einen sicheren Abschaltzeitpunkt festzustellen. TEM schaltet die Pumpe deshalb nach Zeit und nicht nach gemessener Restwärme ab. Eine unabhängige Wärmeabfuhr darf TEM nicht ersetzen oder sperren. Heizkreis-Bedarfsmeldungen sind kein Nachweis von Volumenstrom; Transfer-Temperaturtrends sind ebenfalls kein Durchflussnachweis.
