# Feststoffpumpe

## Regelung in TEM

| Vorgang | Bedingung | Startwert |
|---|---|---|
| EIN | 60-°C-Kontakt durchgehend aktiv | 60 s (0–120 s) |
| AUS | Mindestlaufzeit abgelaufen **und** Kontakt durchgehend inaktiv | 10 min und 5 min |

TEM prüft alle 10 s, die Schaltung kann also bis zu etwa 10 s später erfolgen. Ist der Kontakt unbekannt, schaltet TEM nicht aus. Nach einem HA-Neustart beginnt die Mindestlaufzeit einer laufenden Pumpe neu.

## Lokale Notfallschaltung auf dem Shelly 1PM Gen3

Sie schaltet die Pumpe ein, wenn der Kontakt 180 s aktiv ist und die Pumpe steht, zum Beispiel weil Home Assistant oder WLAN ausgefallen ist. Im Normalbetrieb greift sie nicht ein. Bei Stromausfall hilft sie nicht.

1. Eingang des Shelly auf **Detached** stellen.
2. Andere Aktionen, Zeitpläne, Auto-Off-Timer und Automationen für diese Pumpe deaktivieren.
3. Skript anlegen, starten und **Run on startup** aktivieren:

```javascript
let n = 0;
Timer.set(5000, true, function () {
  let hot = Shelly.getComponentStatus("input:0").state === true;
  let pump = Shelly.getComponentStatus("switch:0").output === true;
  n = (hot && !pump) ? n + 1 : 0;
  if (n >= 36) { // 36 x 5 s = 180 s
    Shelly.call("Switch.Set", { id: 0, on: true });
    n = 0;
  }
});
```

Das Skript erwartet, dass der Eingang bei Hitze `true` meldet. Bei umgekehrter Meldung den Eingang im Shelly invertieren; TEM erwartet ebenfalls `on` = heiß.

## Test vor der Freigabe

1. Home Assistant stoppen, Kontakt auslösen: Die Pumpe muss nach etwa 3 Minuten anlaufen.
2. Test ohne WLAN wiederholen.
3. Shelly stromlos machen und wieder einschalten, Test noch einmal wiederholen. So ist geprüft, dass das Skript von selbst startet.

## Freigabe

1. Integrationsoptionen → Wärmeerzeuger: Kontakt als „Feststoff aktiv“ und Schalter als „Feststoffpumpe“ zuordnen.
2. Integrationsoptionen → Live-Freigabe Feststoffpumpe: beide Schalter aktivieren.
3. Integrationsoptionen → Betriebsmodus: **Live**.
