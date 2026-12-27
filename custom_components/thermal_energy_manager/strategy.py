"""Normal supervisory strategy. No physical safety inference from contact or model values."""
from dataclasses import dataclass, field
from .core import Differential, finite_number

LABELS = {
    "wood_pump": "Feststoffpumpe", "oil_enable": "Ölheizung", "layer_pump": "Schichtpumpe",
    "garage_load_pump":"Transfer Keller → Garage", "garage_unload_pump":"Transfer Garage → Keller",
    "heating_pump_1":"Heizkreis 1", "heating_pump_2":"Heizkreis 2", "heating_pump_3":"Heizkreis 3",
    "dhw_pump":"Warmwasserzirkulation", "heat_pump_enable":"Wärmepumpe",
}

def decision(state, reason, detail, roles=(), age_warnings=(), remaining=None):
    return {"state":state, "reason":reason, "detail":detail, "remaining_s":remaining,
            "age_unconfirmed":any(k in age_warnings for k in roles), "roles":list(roles)}

def aggregate_demand(states):
    """Known demand wins; no-demand only if every configured input confirms off."""
    if any(v is True for v in states):
        return True
    if states and all(v is False for v in states):
        return False
    return None

def in_window(hour, start, end):
    return start <= hour < end if start < end else hour >= start or hour < end if start > end else True

@dataclass
class PlantStrategy:
    diffs: dict = field(default_factory=lambda:{k:Differential() for k in ("layer","load","unload","oil")})
    pump_last: bool|None = None
    pump_changes: list = field(default_factory=list)
    transfer_baselines: dict = field(default_factory=dict)

    def differential(self,key,delta,now,on,off,delay,eligible):
        d=self.diffs[key]
        if eligible is not True:
            d.reset()
            return None if eligible is None else False
        return d.update(delta,now,on,off,delay,delay)

    def evaluate(self,cfg,now,hour,values,ages,release,grid,room_demands,initializing=False):
        result={}
        def add(key,state,reason,detail,roles=(),remaining=None):
            result[key]=decision(None if initializing else state,"initializing" if initializing else reason,
                                 "Initialisierung – keine Anforderung" if initializing else detail,roles,ages,remaining)
        upper,lower=values.get("cellar_upper"),values.get("cellar_lower")
        gu,gm,gl=(values.get(k) for k in ("garage_upper","garage_middle","garage_lower"))
        cellar=(upper,lower); garage=(gu,gm,gl)
        known=all(x is not None for x in (*cellar,*garage))
        target=values.get("heating_storage_target")
        heat=aggregate_demand(room_demands)
        wood=values.get("wood_active")
        oil=values.get("oil_enable")
        reserve=cfg["load_min"]
        if cfg["dynamic_reserve_enabled"] and heat is True and target is not None:
            reserve=max(reserve,target)
        day=in_window(hour,cfg["oil_day_start_h"],cfg["oil_day_end_h"])
        comfort=cfg["comfort_day"] if day else cfg["comfort_night"]
        # Wood never obtains an OFF command from the binary 60 C contact.
        actual=values.get("wood_pump")
        if type(actual) is bool:
            if type(self.pump_last) is bool and actual != self.pump_last:
                self.pump_changes.append(now)
            self.pump_last=actual
        else:
            self.pump_last=None
        self.pump_changes=[t for t in self.pump_changes if now-t<=cfg["wood_cycle_window_s"]]
        add("wood_pump",True if wood is True else None,"wood_contact",
            ("60-°C-Kontakt aktiv; Wärmeabfuhr durch lokale Regelung erforderlich." if wood is True
             else "Restwärme aus Binärkontakt nicht bestimmbar; keine Ausschaltentscheidung.")
            +f" Pumpenwechsel im Beobachtungsfenster: {len(self.pump_changes)}.",("wood_active",))
        layer_eligible=None if upper is None or lower is None else max(cellar)<cfg["solar_house_normal_max"]
        layer=self.differential("layer",lower-upper if layer_eligible else None,now,cfg["layer_on"],cfg["layer_off"],cfg["layer_delay_s"],False if initializing else layer_eligible)
        add("layer_pump",layer,"layer_delta","Modell: untere Kammer wärmer als obere; Schichtung nach Differenz und Verzögerung.",
            ("cellar_upper","cellar_lower"))
        # Direction model uses user-confirmed withdrawal from lower cellar, return from garage upper
        # only as an assumption; actual flow and garage withdrawal point remain to be verified.
        load_eligible=None
        unload_eligible=None
        if known:
            if release is not None and oil is not None and heat is not None and (not cfg["dynamic_reserve_enabled"] or heat is False or target is not None):
                # Preserve hysteretic 52 C pause when inactive demand; additional reserve only on heat request.
                reserve_ok = min(cellar) > cfg["load_pause"] and (not heat or min(cellar) >= reserve)
                load_eligible=bool(release and oil is False and reserve_ok and max(garage)<cfg["solar_garage_normal_max"])
            if heat is not None:
                unload_eligible=bool((heat or max(garage)>=cfg["garage_warning"]) and max(cellar)<cfg["solar_house_normal_max"])
        # Unload has priority over load only with a real positive source difference.
        unload=self.differential("unload",gu-lower if known else None,now,cfg["transfer_on"],cfg["transfer_off"],
                                 cfg["transfer_delay_s"],False if initializing else unload_eligible)
        load=self.differential("load",lower-gu if known else None,now,cfg["transfer_on"],cfg["transfer_off"],
                               cfg["transfer_delay_s"],False if initializing or unload is True else load_eligible)
        roles=("cellar_upper","cellar_lower","garage_upper","garage_middle","garage_lower")
        add("garage_load_pump",load,"transfer_load","Modell: erneuerbare Beladebereitschaft, Kellerreserve, kein Öl-Freigabesignal und positive Transferdifferenz.",roles)
        add("garage_unload_pump",unload,"transfer_unload","Modell: Garagenwärme bei Heizbedarf oder Warnschwelle und freier Kellerkapazität.",roles)
        for i,v in enumerate(room_demands,1):
            add(f"heating_pump_{i}",v,"room_demand",f"Komfortreferenz {comfort:g} °C; echte Thermostat-/Bedarfsmeldung, keine TRV-Sollwertänderung.")
        # Only heating-water demand. DHW hygiene is not inferred from buffer temperature.
        dhw=values.get("dhw_demand")
        need=None
        if wood is True:
            need=False
            msg="Feststoff hat Vorrang; normale Öl-Anforderung gesperrt."
        elif wood is not False:
            msg="Feststoffstatus unklar."
        elif dhw is True:
            msg="Trinkwarmwasserbedarf gemeldet; Trinkwasserhydraulik und Temperatur noch separat klären."
        elif not day:
            msg="Außerhalb normalem Öl-Heizfenster; Frost-/Warmwasserschutz nicht aus Heizwasser ableiten."
        elif heat is False and dhw is False:
            need=False
            msg="Kein gemeldeter Heiz- oder Warmwasserbedarf."
        elif heat is True and target is not None and upper is not None and dhw is False:
            need=self.differential("oil",target-upper,now,cfg["oil_hysteresis"],0,0,not initializing)
            msg="Heizwasser-Reservebedarf anhand des zugeordneten Sollwerts; keine Brennerfreigabe."
        else:
            msg="Heizbedarf, Sollwert oder Warmwassersignal fehlen."
        if msg != "Heizwasser-Reservebedarf anhand des zugeordneten Sollwerts; keine Brennerfreigabe." or initializing:
            self.diffs["oil"].reset()
        add("oil_enable",need,"oil_need",msg,("cellar_upper","heating_storage_target"))
        add("dhw_pump",values.get("dhw_circulation_demand"),"circulation_demand",
            "Zirkulationsbedarf aus separater Bedarfsmeldung; keine Hygiene- oder Desinfektionsregelung.")
        hp=None
        if cfg["heat_pump_enabled"] and heat is not None and wood is not None and upper is not None and target is not None and grid.get("surplus_w") is not None:
            hp=bool(heat and not wood and upper<target and grid["surplus_w"]>=cfg["heat_pump_nominal_electric"])
        add("heat_pump_enable",hp,"heat_pump_need","PV-/Heizbedarf als Modell, keine Wiedereinschaltung einer nicht freigegebenen Wärmepumpe.",("cellar_upper","heating_storage_target"))
        transfer=[]
        for actor,source,dest in (("garage_load_pump",lower,gu),("garage_unload_pump",gu,lower)):
            if values.get(actor) is not True or source is None or dest is None or any(k in ages for k in roles):
                self.transfer_baselines.pop(actor,None)
                continue
            base=self.transfer_baselines.setdefault(actor,(now,dest))
            if now-base[0]>=cfg["transfer_monitor_delay_s"]:
                transfer.append({"actor":actor,"destination_change_k":round(dest-base[1],1),
                                 "detail":"Temperaturtrend während gemeldetem Pumpenlauf; kein Durchflussnachweis."})
        return {"decisions":result,"comfort_target":comfort,"heat_demand":heat,"reserve_c":reserve,
                "wood_pump_changes":len(self.pump_changes),"transfer_monitor":transfer}
