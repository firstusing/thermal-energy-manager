# Sicherheit

TEM 0.2.2 ist ein **Simulationsprojekt mit optionalem isoliertem Ausführungstest**. Bestehende Steuerungen und hardwareseitige Schutzfunktionen bleiben unverändert. Die einzige Schreibmöglichkeit ist der feste virtuelle HA-Testhelfer; keinerlei Schaltpfad oder Freigabemöglichkeit für automatische Anlagensteuerung.

Vor späterem produktivem Betrieb müssen insbesondere folgende Bedingungen fachlich überprüft werden:
- Feststoffkessel: unabhängige reguläre Wärmeabfuhr auch bei HA-/Netzwerkausfall, Sicherheit bei Stromausfall, thermische Ablaufsicherung, Drucksicherung, Herstelleranforderungen an Rücklauftemperatur.
- Trinkwasser: tatsächliche Medientrennung und Temperaturen, Hygiene- und Verbrühungsschutzkonzept; keine automatisierte thermische Desinfektion allein aus Heizungswasserwerten.
- Solarthermie: vorhandene Schutzmaßnahmen für Frost, Stagnation und Übertemperatur; tatsächliche Frostschutztemperatur der Flüssigkeit.
- Speichergrenzen/Volumina, hydraulische Anschlüsse und Mindestvolumenstrom der Heizkreise.
- Lokale Aktorsteuerung, Rückmeldung und Fehlerfälle. Eine USV am HA-Server schützt nicht zwangsläufig die Pumpen.
- Keine bestehende Sicherheitsfunktion umgehen. Simulationswerte sind weder Bedienanweisung noch Anlagenfreigabe.

Sicherheitsprobleme bitte vertraulich über die vom Repository-Eigentümer bereitgestellte Kontaktmöglichkeit melden. Keine persönlichen Anlagendaten in öffentlichen Issues posten.

Das Panel, die Snapshot- und Test-Schnittstelle sind auf HA-Administratoren beschränkt. Ereignisse werden lokal im HA-Speicher gehalten. Angezeigte Schaltmeldungen bestätigen weder den realen Pumpenlauf noch den Durchfluss.

Ältere HA-Temperaturmeldungen werden explizit als nicht aktuell bestätigt gekennzeichnet. Bei der optionalen strikten Prüfung werden solche Werte nicht in Modellrechnungen benutzt. Die Anzeige oder ein Modellzustand dürfen niemals als verifizierte Ist-Messung oder Aktorfreigabe verwendet werden.

Der Testhelfer `input_boolean.tem_ausfuehrungstest` darf niemals als Auslöser einer realen Automation, eines Skripts oder einer Anlagensteuerung eingesetzt werden. TEM kann externe Verknüpfungen nicht zuverlässig prüfen. Freigabe des virtuellen Tests ist nicht persistent; Stop/Fristablauf verhindert weitere Befehle, kann jedoch einen bereits begonnenen Befehl nicht rückgängig machen. Eine produktive Freigabe ist nicht enthalten.
