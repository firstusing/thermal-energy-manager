# Anlagensteuerung (Hauptsystem)

TEM prüft alle 10 s und sofort bei Änderung des Feststoffkontakts. Die Regeln entsprechen der bisherigen Automation.

| Gruppe | EIN | AUS | Wenn ein Wert fehlt |
|---|---|---|---|
| Feststoffpumpe | siehe [Feststoffpumpe](FESTSTOFFPUMPE.md) | | bleibt an |
| Ölheizung | Zeitplan aktiv, Keller oben unter Solltemperatur **und** unten unter 55 °C | Feststoff aktiv, außerhalb Zeitplan oder Keller oben auf Solltemperatur | aus |
| Ölheizung, Legionellenschutz | Zeitplan Legionellenschutz aktiv und eine Kellerzone unter 70 °C | Feststoff aktiv oder beide Zonen auf 70 °C | aus |
| Beide Transferpumpen | Feststoff aktiv, Legionellenschutz heizt auf, oder Garage oben mehr als 3 K wärmer als Keller oben (60 s) | Differenz unter 2 K (60 s) | Speicherwert fehlt: aus, außer bei Feststoff; Kontakt fehlt: bleibt |
| Solar Haus und Schichtpumpe | Kollektor mehr als 3 K wärmer als Keller unten (60 s) | Differenz unter 2 K (60 s) oder Keller oben 75 °C | bleibt |
| Solar Garage | Kollektor mehr als 3 K wärmer als Garage unten (60 s) | Differenz unter 2 K (60 s) | bleibt |

Fehlt der Solltemperatur-Helfer, gelten 60 °C. Ein Messwert gilt nach 6 h ohne Meldung als fehlend, weil die Sensoren bei gleichbleibender Temperatur nicht senden. Alle Werte sind einstellbar.

Wird eine Pumpe von Hand geschaltet, stellt TEM den berechneten Zustand wieder her. Bleibt eine Schaltmeldung aus, wiederholt TEM den Befehl, nach drei Versuchen alle 60 s mit Warnung.

Die Heizkreispumpen gehören nicht dazu. Fällt Home Assistant aus, behalten die Relais ihren letzten Zustand, auch die Ölheizung. Kesselthermostat und Sicherheitseinrichtungen müssen unabhängig davon arbeiten.

## Probelauf

1. Integrationsoptionen → Betriebsmodus: **Simulation**. Bisherige Automation bleibt **an**.
2. Integrationsoptionen → Anlagensteuerung: einschalten, bisherige Automation, beide Zeitpläne und den Solltemperatur-Helfer zuordnen.
3. Laufen lassen, möglichst mit Ölstart, Legionellenschutz und Sonne. Abweichungen stehen unter **Entscheidungen** in der Liste „Probelauf: Abweichungen“, dazu je Gruppe die verglichene Zeit und die Zahl der Einschaltungen.

Die Feststoffpumpe ist nicht Teil des Vergleichs: TEM schaltet sie absichtlich verzögert.

## Umschalten

1. Live-Freigabe Feststoffpumpe: beide Schalter aktivieren. Ohne sie schaltet die Anlagensteuerung nicht.
2. Betriebsmodus: **Live**. TEM wartet, solange die Automation an ist.
3. Bisherige Automation ausschalten. Nach der Initialisierung übernimmt TEM sofort.

## Zurück

Bisherige Automation einschalten. TEM hört sofort auf zu schalten.
