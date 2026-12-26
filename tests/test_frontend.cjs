const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const path=require("node:path");
let Panel;
class Elem {
  constructor(){this.isConnected=true;}
  attachShadow(){this.shadowRoot={innerHTML:"",addEventListener:()=>{},querySelector:()=>null};return this.shadowRoot;}
}
const context={HTMLElement:Elem,customElements:{get:()=>Panel,define:(name,cls)=>{Panel=cls;}},setInterval:()=>1,clearInterval:()=>{},document:{hidden:false},console};
vm.runInNewContext(fs.readFileSync(path.join(__dirname,"../custom_components/thermal_energy_manager/frontend/panel.js"),"utf8"),context);
const values={cellar_upper:57.4,cellar_lower:53.3,garage_upper:72.4,garage_middle:65.7,garage_lower:53,collector_house:0,collector_garage:-9.5,outdoor:2.1,wood_active:true,oil_enable:false,wood_pump:true,house_solar_pump:false,garage_solar_pump:false,garage_load_pump:false,garage_unload_pump:true,layer_pump:true,heating_pump_1:true,heating_pump_2:true,heating_pump_3:false,dhw_pump:null,grid_import:0,grid_export:null};
const roles={temperature:["cellar_upper","cellar_lower","garage_upper","garage_middle","garage_lower","collector_house","collector_garage","outdoor"],actor:["wood_pump","oil_enable","heating_pump_1","dhw_pump"],power:["grid_import","grid_export"],binary:["wood_active"]};
const labels={grid_import:"Netzbezug",grid_export:"Netzeinspeisung <script>alert(1)</script>"};
const snapshot={data:{values,initializing:false,readings:Object.fromEntries(Object.keys(values).map(k=>[k,{entity:"sensor."+k,raw:String(values[k]),unit:roles.power.includes(k)?"W":null,reported_at:"2026-12-21T18:31:46Z",age_s:2}])),quality:{grid_export:"HA-Messwert veraltet"},solar_house_delta:-53.3,solar_garage_delta:-62.5,garage_energy:25.87,grid_surplus:null,invalid:["grid_export"],warnings:[],updated_at:"2026-12-21T18:31:46Z",decisions:{solar_house:{state:false,detail:"Keine Anforderung"},solar_garage:{state:false,detail:"Keine Anforderung"},garage_release:{state:false,detail:"Wartezeit läuft",reason:"load_timer",remaining_s:300}}},version:"0.2.2",roles,labels,settings:{garage_volume:861,energy_reference:45,load_delay_s:600},coordinator_ok:true,events:[{at:"2026-12-21T18:31:46Z",key:"solar_house",title:"Solar Haus",detail:"Keine Anforderung",level:"info"},{at:"2026-12-21T18:31:46Z",key:"quality:grid_export",title:"Netzwert",detail:"Ungültig",level:"warning"}],event_count:2};
(async()=>{
const panel=new Panel();
panel._hass={callWS:async req=>{assert.equal(req.type,"thermal_energy_manager/snapshot");return snapshot;}};
snapshot.data.age_warnings=["cellar_upper","garage_middle"];
snapshot.data.quality.cellar_upper="Ältere HA-Meldung; Aktualität nicht bestätigt";
snapshot.data.heat_pump={enabled:false,running:null,enable:null,electric_w:null,thermal_w:null,inlet_c:null,outlet_c:null,nominal_electric_w:900,nominal_thermal_w:2000,cop:null};
snapshot.data.decisions.solar_house.age_unconfirmed=true;
await panel.refresh();
assert.match(panel.shadowRoot.innerHTML,/57,4 °C \*/);
assert.match(panel.shadowRoot.innerHTML,/Aktualität offen/);
assert.match(panel.shadowRoot.innerHTML,/Unverifizierte Simulation/);
assert.match(panel.shadowRoot.innerHTML,/Vorbereitet · nicht eingebunden/);
assert.match(panel.shadowRoot.innerHTML,/2\.000 W/);
assert.match(panel.shadowRoot.innerHTML,/900 W/);
assert.match(panel.shadowRoot.innerHTML,/Anlagenübersicht/);
assert.match(panel.shadowRoot.innerHTML,/25,9/);
assert.match(panel.shadowRoot.innerHTML,/53,3/);
assert.match(panel.shadowRoot.innerHTML,/Noch 300 s/);
panel.tab="log";panel.filter="warnings";panel.render();
assert.match(panel.shadowRoot.innerHTML,/Netzwert/);
assert.doesNotMatch(panel.shadowRoot.innerHTML,/Keine Anforderung/);
panel.tab="diagnostics";panel.diagnosticFilter="power";panel.render();
assert.match(panel.shadowRoot.innerHTML,/Netzeinspeisung &lt;script&gt;/);
assert.doesNotMatch(panel.shadowRoot.innerHTML,/<script>alert/);
assert.match(panel.shadowRoot.innerHTML,/HA-Messwert veraltet/);
panel.diagnosticFilter="older";panel.render();
assert.match(panel.shadowRoot.innerHTML,/sensor.cellar_upper/);
assert.doesNotMatch(panel.shadowRoot.innerHTML,/sensor.grid_export/);
assert.match(panel.shadowRoot.innerHTML,/Ältere HA-Meldung/);
snapshot.data.heat_pump={...snapshot.data.heat_pump,enabled:true,running:true,electric_w:900,thermal_w:2000,cop:2.22};
panel.tab="overview";panel.render();
assert.match(panel.shadowRoot.innerHTML,/HA meldet Betrieb/);
assert.match(panel.shadowRoot.innerHTML,/2,22/);
panel.tab="config";panel.render();
assert.match(panel.shadowRoot.innerHTML,/Integration öffnen/);
snapshot.data.grid={mode:"signed",positive_direction:"import",import_w:0,export_w:1520,net_w:-1520,surplus_w:1520,signed_raw_w:-1520,status:"Netzleistung berechnet"};
snapshot.data.grid_surplus=1520;snapshot.settings.grid_signed="sensor.ct";
snapshot.execution={configured:true,armed:false,remaining_s:0,model:"solar_house",helper:"input_boolean.tem_ausfuehrungstest",helper_state:"off",status:"Bereit",last_command:null};
panel.tab="overview";panel.render();
assert.match(panel.shadowRoot.innerHTML,/Bidirektionaler CT-Sensor/);
assert.match(panel.shadowRoot.innerHTML,/Positiv = Netzbezug/);
assert.match(panel.shadowRoot.innerHTML,/1\.520 W/);
assert.match(panel.shadowRoot.innerHTML,/input_boolean.tem_ausfuehrungstest/);
assert.match(panel.shadowRoot.innerHTML,/data-action="test-start" disabled/);
let calls=0;
panel._hass={callWS:async req=>{
    if(req.type==="thermal_energy_manager/snapshot")return snapshot;
    assert.equal(req.type,"thermal_energy_manager/execution_test");
    calls++;
    if(req.action==="start"){assert.equal(req.confirmed,true);snapshot.execution={...snapshot.execution,armed:true,remaining_s:900};}
    else snapshot.execution={...snapshot.execution,armed:false,remaining_s:0};
    return snapshot.execution;
}};
await panel.testAction("start");assert.equal(calls,0);
panel.testConfirmed=true;await panel.testAction("start");assert.equal(calls,1);
assert.match(panel.shadowRoot.innerHTML,/Ausführungstest aktiv/);
await panel.testAction("stop");assert.equal(calls,2);
assert.match(panel.shadowRoot.innerHTML,/Test bereit · nur lesend/);
panel.tab="overview";panel._hass={callWS:async()=>{throw new Error("Offline");}};await panel.refresh();
assert.match(panel.shadowRoot.innerHTML,/Aktuelle Daten nicht bestätigt/);
assert.match(panel.shadowRoot.innerHTML,/Offline/);
console.log("Frontend: Snapshot, Übersicht, Filter, Escape, Konfiguration, Fehlerstatus erfolgreich.");
})().catch(err=>{console.error(err);process.exit(1);});
