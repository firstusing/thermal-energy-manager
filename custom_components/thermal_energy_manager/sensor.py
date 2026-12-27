"""Native Home Assistant advisory sensors."""
from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.helpers.device_registry import DeviceInfo
from .const import DOMAIN, VERSION
from .strategy import LABELS


DESCRIPTIONS = (
    ("mode", "Betriebsmodus", None, "mdi:flask-outline"),
    ("solar_house_delta", "Solardifferenz Haus", "K", "mdi:thermometer"),
    ("solar_garage_delta", "Solardifferenz Garage", "K", "mdi:thermometer"),
    ("solar_house_demand", "Solar Haus – Modellanforderung", None, "mdi:solar-power"),
    ("solar_garage_demand", "Solar Garage – Modellanforderung", None, "mdi:solar-power"),
    ("garage_release", "Garage – temperaturbasierte Beladefreigabe (Modell)", None, "mdi:database-arrow-up"),
    ("garage_energy", "Garage – geschätzte Wärmereserve", "kWh", "mdi:heat-wave"),
    ("grid_surplus", "Rechnerischer Netzstromüberschuss", "W", "mdi:transmission-tower-export"),
    ("grid_import_power", "Netzbezug (TEM)", "W", "mdi:transmission-tower-import"),
    ("grid_export_power", "Netzeinspeisung (TEM)", "W", "mdi:transmission-tower-export"),
    ("grid_net_power", "Netto-Netzleistung (Bezug positiv)", "W", "mdi:transmission-tower"),
    ("health", "Messwertdiagnose", None, "mdi:shield-search"),
)

DESCRIPTIONS += tuple(("strategy_"+k, label+" – Modell", None, "mdi:state-machine") for k,label in LABELS.items())


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(ThermalSensor(coordinator, entry.entry_id, row) for row in DESCRIPTIONS)


class ThermalSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, entry_id, description):
        super().__init__(coordinator)
        self.key, self._attr_name, self._attr_native_unit_of_measurement, self._attr_icon = description
        self._attr_unique_id = f"{entry_id}_{self.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)}, name="Thermal Energy Manager",
            manufacturer="TEM", model="Heizungsmanagement", sw_version=VERSION)
        if self.key in ("solar_house_delta", "solar_garage_delta", "garage_energy", "grid_surplus", "grid_import_power", "grid_export_power", "grid_net_power"):
            self._attr_state_class = "measurement"

    @property
    def native_value(self):
        data = self.coordinator.data
        if self.key == "mode":
            return "Initialisierung" if data["initializing"] else "Live" if data["live"]["mode"] == "live" else "Simulation"
        if self.key == "health":
            if data["warnings"] or data["invalid"] or data["age_warnings"] or self.coordinator.journal_error or (data["grid"]["mode"] == "signed" and data["grid"]["net_w"] is None) or (data["live"]["mode"]=="live" and any(m["enabled"] and m["status"].startswith("Gesperrt") for m in data["live"]["modules"].values())):
                return "Hinweise vorhanden"
            if not any(value is not None for value in data["values"].values()):
                return "Keine Daten"
            return "Keine erkannten Hinweise"
        value = data["strategy"]["decisions"].get(self.key[9:],{}).get("state") if self.key.startswith("strategy_") else data.get(self.key)
        if isinstance(value, bool):
            return "Bedingung erfüllt" if value else "Bedingung nicht erfüllt"
        return value

    @property
    def extra_state_attributes(self):
        if self.key.startswith("strategy_"):
            d=self.coordinator.data["strategy"]["decisions"].get(self.key[9:],{})
            return {"begruendung":d.get("detail"),"aktualitaet_offen":d.get("age_unconfirmed"),"aussage":"Modellentscheidung, keine Sicherheitsfreigabe."}
        if self.key == "health":
            data = self.coordinator.data
            return {"messwerte": data["values"], "status": data["quality"], "hinweise": data["warnings"],
                    "ungueltig": data["invalid"], "aktualitaet_offen": data["age_warnings"], "quellen": {key: {k: info[k] for k in ("entity", "raw", "unit")} for key, info in data["readings"].items()},
                    "protokollfehler": self.coordinator.journal_error, "aussage": "Keine sicherheitstechnische Freigabe."}
        if self.key in ("grid_surplus", "grid_import_power", "grid_export_power", "grid_net_power"):
            grid = self.coordinator.data["grid"]
            return {"messmodus":grid["mode"], "ct_vorzeichen":grid["positive_direction"], "status":grid["status"]}
        if self.key == "garage_energy":
            return {"methode":"Drei gleich große Zonen, ohne Verluste", "volumen_l":self.coordinator.config["garage_volume"],
                    "referenz_c":self.coordinator.config["energy_reference"],
                    "aktualitaet_offen":any(k in self.coordinator.data["age_warnings"] for k in ("garage_upper", "garage_middle", "garage_lower"))}
        if self.key in ("garage_release", "solar_house_demand", "solar_garage_demand"):
            mapping = {"garage_release":"garage_release", "solar_house_demand":"solar_house", "solar_garage_demand":"solar_garage"}
            return {"modus":"Nur Modell, keine vollständige Betriebs- oder Sicherheitsfreigabe",
                    "aktualitaet_offen":self.coordinator.data["decisions"][mapping[self.key]].get("age_unconfirmed", False)}
        return None
