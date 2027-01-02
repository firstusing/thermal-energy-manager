"""Shared configuration for the simulation and conditional live operation."""
DOMAIN = "thermal_energy_manager"
TEMPERATURE_ROLES = (
    "cellar_upper", "cellar_lower", "garage_upper", "garage_middle",
    "garage_lower", "collector_house", "collector_garage", "outdoor",
    "heat_pump_inlet", "heat_pump_outlet",
)
BINARY_ROLES = ("wood_active", "heat_pump_running")
ACTOR_ROLES = (
    "oil_enable", "wood_pump", "house_solar_pump", "garage_solar_pump",
    "garage_load_pump", "garage_unload_pump", "layer_pump",
    "heating_pump_1", "heating_pump_2", "heating_pump_3", "dhw_pump", "heat_pump_enable",
)
POWER_ROLES = ("grid_import", "grid_export", "grid_signed", "heat_pump_electric", "heat_pump_thermal")
HEAT_PUMP_ROLES = ("heat_pump_inlet", "heat_pump_outlet", "heat_pump_running", "heat_pump_enable", "heat_pump_electric", "heat_pump_thermal")
DEFAULTS = {
    "solar_house_on": 3.0, "solar_house_off": 2.0,
    "solar_house_start_s": 60, "solar_house_stop_s": 60,
    "solar_garage_on": 3.0, "solar_garage_off": 2.0,
    "solar_garage_start_s": 60, "solar_garage_stop_s": 60,
    "load_min": 55.0, "load_pause": 52.0, "load_delay_s": 600,
    "cellar_warning": 75.0, "garage_warning": 85.0,
    "stale_s": 180, "power_stale_s": 180, "startup_s": 60,
    "garage_volume": 861.0, "energy_reference": 45.0,
    "temperature_strict_age": False, "heat_pump_enabled": False,
    "heat_pump_nominal_electric": 900.0, "heat_pump_nominal_thermal": 2000.0,
    "grid_meter_mode": "separate", "grid_positive_direction": "unconfirmed",
    "operation_mode": "read_only", "live_stale_s": 60,
    "live_house_enabled": False, "live_house_confirmed": False,
    "live_garage_enabled": False, "live_garage_confirmed": False,
}

VERSION = "0.4.1"
PANEL_PATH = "thermal-energy-manager"
ROLE_LABELS = {'cellar_upper': 'Keller oben', 'cellar_lower': 'Keller unten', 'garage_upper': 'Garage oben', 'garage_middle': 'Garage Mitte', 'garage_lower': 'Garage unten', 'collector_house': 'Kollektor Haus', 'collector_garage': 'Kollektor Garage', 'outdoor': 'Außentemperatur', 'wood_active': 'Feststoff aktiv', 'oil_enable': 'Ölbrenner-Freigabe', 'wood_pump': 'Feststoffpumpe', 'house_solar_pump': 'Solarpumpe Haus', 'garage_solar_pump': 'Solarpumpe Garage', 'garage_load_pump': 'Transferpumpe zur Garage', 'garage_unload_pump': 'Transferpumpe von Garage', 'layer_pump': 'Schichtpumpe', 'heating_pump_1': 'Heizkreis 1', 'heating_pump_2': 'Heizkreis 2', 'heating_pump_3': 'Heizkreis 3', 'dhw_pump': 'Warmwasser-Zirkulation', 'grid_import': 'Netzbezug', 'grid_export': 'Netzeinspeisung', 'solar_house_on': 'Haus Ein-Differenz (K)', 'solar_house_off': 'Haus Aus-Differenz (K)', 'solar_house_start_s': 'Haus Ein-Verzögerung (s)', 'solar_house_stop_s': 'Haus Aus-Verzögerung (s)', 'solar_garage_on': 'Garage Ein-Differenz (K)', 'solar_garage_off': 'Garage Aus-Differenz (K)', 'solar_garage_start_s': 'Garage Ein-Verzögerung (s)', 'solar_garage_stop_s': 'Garage Aus-Verzögerung (s)', 'load_min': 'Keller Beladefreigabe (°C)', 'load_pause': 'Keller Beladepause (°C)', 'load_delay_s': 'Beladeverzögerung (s)', 'cellar_warning': 'Keller Warnschwelle (°C)', 'garage_warning': 'Garage Warnschwelle (°C)', 'stale_s': 'Maximales Alter HA-Messwert (s)', 'startup_s': 'Initialisierungszeit (s)', 'garage_volume': 'Garage Volumen (l, Annahme)', 'energy_reference': 'Wärmereserve Referenz (°C)', 'power_stale_s': 'Maximales Alter Netzleistung (s)'}

ROLE_LABELS.update({
    "temperature_strict_age": "Temperatur-Altersgrenze strikt anwenden (Modell)",
    "stale_s": "Temperatur-Meldealter: Hinweis ab (s)",
    "heat_pump_enabled": "Wärmepumpen-Monitoring aktiv",
    "heat_pump_inlet": "WP Eintritt (aus Keller unten)",
    "heat_pump_outlet": "WP Austritt (zu Keller oben)",
    "heat_pump_running": "WP tatsächliches Betriebssignal",
    "heat_pump_enable": "WP Freigabemeldung",
    "heat_pump_electric": "WP gemessene elektrische Leistung",
    "heat_pump_thermal": "WP gemessene Wärmeleistung",
    "heat_pump_nominal_electric": "WP Nennaufnahme (W)",
    "heat_pump_nominal_thermal": "WP Nennwärmeleistung (W)",
})

# Live control scope is deliberately limited to normal solar circulation.
LIVE_CHANNELS = ("house", "garage")
LIVE_PERMIT_ROLES = tuple(f"live_{c}_permit" for c in LIVE_CHANNELS)
LIVE_LIMIT_KEYS = tuple(f"live_{c}_{k}" for c in LIVE_CHANNELS for k in ("store_max", "collector_min", "collector_max"))
SELECT_OPTIONS = {
    "grid_meter_mode": {"separate": "Zwei Sensoren (Bezug + Einspeisung)", "signed": "Ein bidirektionaler CT-Sensor"},
    "grid_positive_direction": {"unconfirmed": "Noch nicht geprüft", "import": "Positiv = Netzbezug; negativ = Einspeisung", "export": "Positiv = Einspeisung; negativ = Netzbezug"},
    "operation_mode": {"read_only": "Simulation", "live": "Live"},
}
ROLE_LABELS.update({
    "grid_signed": "Bidirektionaler CT-Netzsensor",
    "grid_meter_mode": "Netzleistungsmessung",
    "grid_positive_direction": "Vorzeichenrichtung CT",
    "operation_mode": "Betriebsmodus",
    "live_stale_s": "Live: maximales HA-Meldealter (s)",
})
for c, title in (("house", "Solar Haus"), ("garage", "Solar Garage")):
    ROLE_LABELS.update({
        f"live_{c}_enabled": f"{title}: Schalten erlauben",
        f"live_{c}_confirmed": f"{title}: lokale Schutzfunktionen und alleinige Schaltzuständigkeit fachlich bestätigt",
        f"live_{c}_permit": f"{title}: echte lokale Reglerfreigabe",
        f"live_{c}_store_max": f"{title}: bestätigte Speicher-Obergrenze (°C)",
        f"live_{c}_collector_min": f"{title}: bestätigte Kollektor-Untergrenze (°C)",
        f"live_{c}_collector_max": f"{title}: bestätigte Kollektor-Obergrenze (°C)",
    })

def resolved_config(saved):
    cfg = {**DEFAULTS, **dict(saved)}
    # Older virtual-test mode is never interpreted as an authorization for live control.
    if cfg["operation_mode"] not in ("read_only", "live"):
        cfg["operation_mode"] = "read_only"
    cfg.pop("execution_model", None)
    return cfg

# Normal operating targets and comfort settings, not equipment safety limits.
DEFAULTS.update({
    "solar_house_normal_max": 75.0, "solar_garage_normal_max": 85.0,
    "transfer_on": 3.0, "transfer_off": 2.0, "transfer_delay_s": 60,
    "layer_on": 3.0, "layer_off": 2.0, "layer_delay_s": 60,
    "comfort_day": 22.0, "comfort_night": 20.0,
    "oil_day_start_h": 5, "oil_day_end_h": 22,
    "oil_hysteresis": 3.0, "wood_cycle_window_s": 600,
    "transfer_monitor_delay_s": 600, "dynamic_reserve_enabled": True,
})
DEMAND_ROLES = ("heating_demand_1", "heating_demand_2", "heating_demand_3", "dhw_demand", "dhw_circulation_demand")
CLIMATE_ROLES = ("climates_1", "climates_2", "climates_3")
TARGET_ROLES = ("heating_storage_target",)
ROLE_LABELS.update({
    "solar_house_normal_max": "Solar Haus: normale Ladezielgrenze (°C, keine Sicherheitsgrenze)",
    "solar_garage_normal_max": "Solar Garage: normale Ladezielgrenze (°C, keine Sicherheitsgrenze)",
    "transfer_on": "Speichertransfer Ein-Differenz (K)", "transfer_off": "Speichertransfer Aus-Differenz (K)",
    "transfer_delay_s": "Speichertransfer Differenzverzögerung (s)",
    "layer_on": "Schichtung Ein-Differenz (K)", "layer_off": "Schichtung Aus-Differenz (K)",
    "layer_delay_s": "Schichtpumpe Differenzverzögerung (s)",
    "comfort_day": "Komfort Tag (°C, Referenz)", "comfort_night": "Komfort Nacht (°C, Referenz)",
    "oil_day_start_h": "Öl – normales Heizzeitfenster Beginn (Stunde)",
    "oil_day_end_h": "Öl – normales Heizzeitfenster Ende (Stunde)",
    "oil_hysteresis": "Heizwasser-Sollwert Hysterese (K, Modell)",
    "wood_cycle_window_s": "Feststoff: Beobachtungsfenster Pumpentakten (s)",
    "transfer_monitor_delay_s": "Transfer: Beobachtungszeit Temperaturtrend (s)",
    "dynamic_reserve_enabled": "Dynamische Heizwasserreserve im Modell",
    "heating_storage_target": "Heizwasser-Solltemperatur (vorhandener HA-Helfer)",
    "dhw_demand": "Warmwasserbedarf (echtes Bedarfssignal)",
    "dhw_circulation_demand": "Zirkulationsbedarf (echtes Bedarfssignal)",
})
for i in range(1,4):
    ROLE_LABELS[f"heating_demand_{i}"] = f"Heizkreis {i}: lokales Heizbedarfssignal (optional)"
    ROLE_LABELS[f"climates_{i}"] = f"Heizkreis {i}: zugeordnete Raumthermostate"
# Only normal, explicitly confirmed circulation modules may execute. Wood has its own module (wood.py); boiler/DHW/HP remain read-only.
NORMAL_LIVE_ACTORS = ("layer_pump","garage_load_pump","garage_unload_pump","heating_pump_1","heating_pump_2","heating_pump_3")
# Always switched together, see transfer.py.
TRANSFER_PUMPS = ("garage_load_pump", "garage_unload_pump")
NORMAL_LIVE_PERMITS = tuple(f"live_{a}_permit" for a in NORMAL_LIVE_ACTORS)
for a in NORMAL_LIVE_ACTORS:
    DEFAULTS.update({f"live_{a}_enabled":False, f"live_{a}_confirmed":False})
    ROLE_LABELS.update({
        f"live_{a}_enabled": f"{ROLE_LABELS[a]}: Live erlauben",
        f"live_{a}_confirmed": f"{ROLE_LABELS[a]}: unabhängige Schutz-/Ausfallregelung und Hydraulik geprüft",
        f"live_{a}_permit": f"{ROLE_LABELS[a]}: echte lokale Reglerfreigabe",
    })
# Solid fuel boiler pump. Start values, adjustable in the options.
DEFAULTS.update({
    "live_wood_pump_enabled": False, "live_wood_pump_confirmed": False,
    "wood_start_s": 60, "wood_min_run_s": 600, "wood_stop_s": 300,
})
WOOD_LABELS = {
    "live_wood_pump_enabled": "Feststoffpumpe: Live erlauben",
    "live_wood_pump_confirmed": "Feststoffpumpe: lokale Notfallschaltung ohne HA/WLAN getestet, keine andere Steuerung aktiv",
    "wood_start_s": "Feststoffpumpe: Einschaltverzögerung (s, max. 120)",
    "wood_min_run_s": "Feststoffpumpe: Mindestlaufzeit (s)",
    "wood_stop_s": "Feststoffpumpe: Ausschaltverzögerung nach Kontakt AUS (s)",
}
ROLE_LABELS.update(WOOD_LABELS)

# Main plant control (plant.py): takes over the former automation.
SCHEDULE_ROLES = ("oil_schedule", "disinfection_schedule")
DEFAULTS.update({
    "plant_control_enabled": False, "oil_lower_start": 55.0, "disinfection_temp": 70.0, "plant_stale_s": 21600,
})
PLANT_LABELS = {
    "plant_control_enabled": "Anlagensteuerung verwenden (Simulation = Probelauf)",
    "legacy_controller": "Bisherige Heizungs-Automation (TEM schaltet nur, wenn sie aus ist)",
    "oil_schedule": "Zeitplan Ölheizung (leer = Heizzeitfenster)",
    "disinfection_schedule": "Zeitplan Legionellenschutz",
    "notify_targets": "Meldung nach Legionellenschutz an",
    "oil_lower_start": "Öl startet, wenn Keller unten kälter ist als (°C)",
    "disinfection_temp": "Legionellenschutz: Zieltemperatur Keller (°C)",
    "plant_stale_s": "Anlagensteuerung: Messwert gilt als fehlend nach (s)",
}
ROLE_LABELS.update(PLANT_LABELS)
