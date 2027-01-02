/* Thermal Energy Manager 0.4.1 — only reads the authenticated snapshot. */
const esc = value => String(value ?? "—").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const number = (v, digits=1) => typeof v === "number" && Number.isFinite(v) ? v.toLocaleString("de-DE",{minimumFractionDigits:digits,maximumFractionDigits:digits}) : "—";
const reading = (v, unit="", digits=1) => typeof v === "number" && Number.isFinite(v) ? `${number(v,digits)}${unit ? " "+unit : ""}` : "—";
const state = v => v === true ? "Ein" : v === false ? "Aus" : "Unbekannt";
const date = value => {
  const d = new Date(value);
  return value && Number.isFinite(d.getTime()) ? d.toLocaleString("de-DE",{dateStyle:"short", timeStyle:"medium"}) : "—";
};
const icons = {
  energy:'<path d="M13 2 4 14h7l-1 8 10-12h-7z"/>',
  heat:'<path d="M12 22c4 0 7-3 7-7 0-3-2-5-3-6 0 3-2 4-3 4 1-5-2-9-5-11 0 5-4 8-4 13 0 4 4 7 8 7z"/>',
  sun:'<circle cx="12" cy="12" r="4"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3M5 5l2 2m10 10 2 2M19 5l-2 2M7 17l-2 2"/>',
  tank:'<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/>',
  pump:'<circle cx="12" cy="12" r="9"/><path d="m9 7 8 5-8 5z"/>',
  home:'<path d="m3 10 9-7 9 7v11H3zM9 21v-7h6v7"/>',
  list:'<path d="M8 5h13M8 12h13M8 19h13M3 5h1M3 12h1M3 19h1"/>',
  shield:'<path d="M12 2 3 6v6c0 5 5 8 9 10 4-2 9-5 9-10V6zM12 8v5m0 4h.01"/>',
  refresh:'<path d="M20 7a9 9 0 1 0 1 8M20 2v5h-5"/>',
  setting:'<circle cx="12" cy="12" r="3"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3M5 5l2 2m10 10 2 2M19 5l-2 2M7 17l-2 2"/>',
  grid:'<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>'
};
const icon = name => `<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${icons[name] || icons.grid}</svg>`;

const CSS = `
:host{display:block;color:var(--primary-text-color,#202a35);background:var(--primary-background-color,#f4f7fa);font-family:var(--paper-font-body1_-_font-family,system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif);height:100%;min-height:100%;overflow:auto;--tem-panel:var(--card-background-color,#fff);--tem-muted:var(--secondary-text-color,#607080);--tem-border:var(--divider-color,#dce3ea);--tem-accent:#2998bb;--tem-hot:#e88b48;--tem-cold:#3a9ac5;--tem-ok:#16866e;--tem-warn:#d59a3d;--tem-radius:15px;box-sizing:border-box}
*{box-sizing:border-box}button,a,select,input{font:inherit}button{cursor:pointer}button:focus-visible,a:focus-visible,select:focus-visible,input:focus-visible{outline:2px solid var(--tem-accent);outline-offset:3px}a{color:inherit;text-decoration:none}
.shell{max-width:1600px;margin:0 auto;padding:24px 32px 38px}.header{display:flex;align-items:center;justify-content:space-between;gap:18px;margin-bottom:20px}.brand{display:flex;align-items:center;gap:13px;min-width:0}.brand .mark{border-radius:13px;background:#1f4050;color:#e6f4f9;width:47px;height:47px;display:grid;place-items:center;flex:none}.mark .icon{width:26px;height:26px}.eyebrow{font-size:11px;font-weight:650;letter-spacing:.07em;color:var(--tem-muted)}h1{font-size:27px;line-height:1.15;letter-spacing:-.8px;margin:3px 0 0}h2{font-size:18px;letter-spacing:-.3px;margin:0}h3{font-size:14px;font-weight:650;margin:0}.header-right{display:flex;align-items:center;gap:12px;flex-wrap:wrap;justify-content:flex-end}.mode{font-size:12px;border:1px solid #2998bb70;background:#2998bb12;display:inline-flex;align-items:center;gap:7px;padding:8px 11px;border-radius:30px;font-weight:650;white-space:nowrap}.dot{display:inline-block;width:8px;height:8px;border-radius:50%;background:#87939a;flex:none}.dot.on{background:#2dbb92;box-shadow:0 0 0 3px #2dbb9220}.dot.wait{background:#d59a3d}.dot.bad{background:#dc6b59}.updated{font-size:11px;color:var(--tem-muted);text-align:right}.btn{border:1px solid var(--tem-border);background:var(--tem-panel);color:inherit;border-radius:9px;padding:9px 13px;display:inline-flex;align-items:center;gap:7px;justify-content:center;min-height:39px;font-weight:550;font-size:13px}.btn:hover{border-color:var(--tem-accent)}.btn.primary{border-color:var(--tem-accent);background:#2998bb;color:white}.icon{width:19px;height:19px;flex-shrink:0;vertical-align:middle}.tabs{display:flex;gap:3px;border-bottom:1px solid var(--tem-border);margin-bottom:20px;overflow-x:auto;scrollbar-width:thin}.nav{color:var(--tem-muted);border:0;background:none;display:flex;align-items:center;gap:8px;padding:12px 16px 13px;white-space:nowrap;border-bottom:3px solid transparent;font-size:14px;font-weight:600}.nav[aria-selected="true"]{color:var(--primary-text-color,#202a35);border-color:var(--tem-accent)}.nav:hover{background:#2998bb0a}.kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:13px;margin:0 0 16px}.kpi,.panel{background:var(--tem-panel);border:1px solid var(--tem-border);border-radius:var(--tem-radius);min-width:0}.kpi{padding:17px 18px;min-height:115px;position:relative;overflow:hidden}.kpi-head{display:flex;justify-content:space-between;align-items:center;color:var(--tem-muted);gap:7px;font-size:12px;font-weight:600}.kpi-head .icon{color:var(--tem-accent)}.metric{font-size:29px;font-weight:710;letter-spacing:-1px;margin:7px 0 4px;line-height:1.1;font-variant-numeric:tabular-nums}.unit{font-size:14px;font-weight:600;letter-spacing:0;color:var(--tem-muted)}.caption{color:var(--tem-muted);font-size:12px;line-height:1.45}.main-grid{display:grid;grid-template-columns:minmax(0,2.1fr) minmax(295px,1fr);gap:16px;align-items:start}.panel-head{padding:17px 19px 13px;display:flex;align-items:center;justify-content:space-between;gap:10px}.panel-body{padding:0 19px 18px}.mobile-zones{display:none}.schematic-wrap{padding:2px 10px 0;overflow:auto;scrollbar-width:thin}.schematic{display:block;width:100%;min-width:570px;height:auto;max-height:620px}.legend{display:flex;flex-wrap:wrap;gap:14px;font-size:11px;align-items:center;padding:12px 19px;color:var(--tem-muted);border-top:1px solid var(--tem-border)}.legend .line{display:inline-block;width:21px;height:0;border-top:3px dashed var(--tem-accent);vertical-align:middle;margin-right:5px}.legend .idle{border-color:var(--tem-muted);opacity:.5}.legend .unknown{border-style:dotted;border-color:var(--tem-warn)}.diagram text{fill:var(--primary-text-color,#202a35);font-family:inherit}.diagram .muted{fill:var(--tem-muted)}.diagram .component{fill:var(--tem-panel);stroke:var(--tem-border);stroke-width:1.4}.diagram .pipe{stroke-width:3;stroke-linecap:round;stroke-linejoin:round;fill:none;stroke:var(--tem-muted);opacity:.35}.diagram .pipe.running{stroke:var(--tem-hot);stroke-dasharray:8 7;opacity:1;animation:pulse 1.7s linear infinite}.diagram .pipe.cool.running{stroke:var(--tem-cold)}.diagram .pipe.unconfirmed{stroke:var(--tem-warn);stroke-dasharray:2 6;opacity:.7}.diagram .pump{fill:var(--tem-panel);stroke:var(--tem-muted);stroke-width:2}.diagram .pump.running{stroke:var(--tem-hot);fill:#e88b4820}.diagram .pump.unconfirmed{stroke:var(--tem-warn);stroke-dasharray:2 3}.diagram .pumptext{font-size:9px;font-weight:650}.diagram .value{font-size:24px;font-weight:700;letter-spacing:-.6px}.diagram .label{font-size:12px;font-weight:650}.diagram .mini{font-size:10px}.diagram .area{fill:#2998bb05;stroke:var(--tem-border);stroke-dasharray:5 4}.diagram .zone{stroke:var(--tem-border);stroke-width:1}.diagram .zone.hot{fill:#e88b4820}.diagram .zone.mid{fill:#bda05a16}.diagram .zone.cool{fill:#3a9ac51b}@keyframes pulse{to{stroke-dashoffset:-30}}@media(prefers-reduced-motion:reduce){.diagram .pipe.running{animation:none}}.side{display:grid;gap:16px}.decision{border-top:1px solid var(--tem-border);padding:13px 0}.decision:first-child{border-top:0;padding-top:0}.decision-title{display:flex;align-items:center;gap:7px;font-weight:650;font-size:13px;justify-content:space-between}.decision-title>span:first-child{display:flex;align-items:center;gap:7px}.tag{display:inline-flex;align-items:center;font-size:11px;font-weight:650;white-space:nowrap;border-radius:5px;padding:4px 7px;background:#87939a20;color:var(--tem-muted)}.tag.good{color:var(--tem-ok);background:#2dbb9218}.tag.warn{color:#d39a40;background:#d59a3d18}.tag.bad{color:#dc6b59;background:#dc6b5919}.detail{font-size:12px;color:var(--tem-muted);margin:7px 0 0;line-height:1.5}.meter{height:5px;border-radius:5px;background:var(--tem-border);margin-top:9px;overflow:hidden}.meter>div{height:100%;background:var(--tem-accent);border-radius:5px}.notice{display:flex;gap:10px;align-items:flex-start;padding:12px 13px;border:1px solid #d59a3d50;background:#d59a3d0b;border-radius:10px;font-size:12px;line-height:1.5;margin:0 0 10px}.notice .icon{color:var(--tem-warn)}.notice:last-child{margin-bottom:0}.notice.ok{border-color:var(--tem-border);background:transparent}.notice.ok .icon{color:var(--tem-accent)}.bottom{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr);gap:16px;margin-top:16px}.pumps{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.pump-row{display:flex;justify-content:space-between;gap:8px;align-items:center;border:1px solid var(--tem-border);padding:10px;border-radius:9px;font-size:12px}.pump-row .labelgroup{display:flex;align-items:center;gap:7px;min-width:0}.pump-row .labelgroup span{overflow-wrap:anywhere}.pump-row .icon{width:15px;height:15px;color:var(--tem-muted)}.event{display:grid;grid-template-columns:24px minmax(0,1fr) auto;gap:10px;padding:12px 0;border-top:1px solid var(--tem-border);align-items:start}.event:first-child{border-top:0;padding-top:0}.event b{font-size:13px;font-weight:650}.event time{font-size:11px;color:var(--tem-muted);white-space:nowrap}.event .symbol{border-radius:7px;background:#2998bb12;color:var(--tem-accent);width:24px;height:24px;display:grid;place-items:center}.event .symbol.warn{background:#d59a3d13;color:var(--tem-warn)}.event .symbol .icon{width:15px;height:15px}.filters{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:14px}.filters button{min-height:34px;padding:6px 12px}.filters button.selected{border-color:var(--tem-accent);color:var(--tem-accent)}.empty{text-align:center;color:var(--tem-muted);padding:35px 14px;font-size:14px}.tablewrap{overflow:auto;scrollbar-width:thin}table{width:100%;border-collapse:collapse;font-size:12px;text-align:left}th{font-size:11px;text-transform:uppercase;letter-spacing:.03em;color:var(--tem-muted);font-weight:620;white-space:nowrap}td,th{padding:13px 10px;border-bottom:1px solid var(--tem-border);vertical-align:top}tr:last-child td{border-bottom:0}td .entity{max-width:320px;overflow-wrap:anywhere;font-family:monospace;font-size:11px;color:var(--tem-muted)}td strong{font-weight:650}.diagnose-stats{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:14px}.config-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}.config-row{display:flex;align-items:flex-start;justify-content:space-between;gap:12px;border-top:1px solid var(--tem-border);padding:10px 0;font-size:13px}.config-row:first-child{border-top:0;padding-top:0}.config-row span:last-child{text-align:right;font-weight:600;overflow-wrap:anywhere;max-width:56%}.foot{margin-top:15px;color:var(--tem-muted);font-size:11px;text-align:center}.global-error{padding:12px;border:1px solid #dc6b59;border-radius:9px;background:#dc6b5910;margin-bottom:16px;font-size:13px}.loading{padding:36px 0;text-align:center}
@media(min-width:1200px){.shell{padding:28px 36px 48px}}@media(max-width:1050px){.shell{padding:20px}.main-grid{grid-template-columns:1fr}.side{grid-template-columns:1fr 1fr}.bottom{grid-template-columns:1fr 1fr}.kpi{padding:14px}.metric{font-size:25px}.schematic{max-height:545px}}@media(max-width:700px){.shell{padding:12px}.header{align-items:flex-start;gap:10px;flex-wrap:wrap}.brand{flex:1}.brand .mark{width:38px;height:38px}h1{font-size:21px}.eyebrow{font-size:10px}.header-right{justify-content:flex-start;gap:8px}.updated{text-align:left}.tabs{margin-bottom:14px}.nav{padding:10px 11px;font-size:12px}.nav .icon{width:16px;height:16px}.kpis{grid-template-columns:1fr 1fr;gap:8px}.kpi{min-height:96px;padding:12px}.kpi-head{font-size:11px}.metric{font-size:24px}.main-grid,.bottom,.side,.config-grid{grid-template-columns:1fr;gap:12px}.panel-head{padding:14px;flex-wrap:wrap}.panel-body{padding:0 14px 14px}.schematic-wrap{padding-left:6px;padding-right:6px}.schematic{min-width:650px}.mobile-zones{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:7px;padding:0 12px 12px}.mobile-zones .mobile-zone{border:1px solid var(--tem-border);padding:10px;border-radius:8px}.mobile-zones strong{display:block;font-size:17px;margin-top:3px}.pumps{grid-template-columns:1fr 1fr}.event{grid-template-columns:24px minmax(0,1fr)}.event time{grid-column:2}.notice{font-size:11px}.mode{font-size:11px}.legend{font-size:10px;padding:12px}.mobile-menu{display:block}}@media(max-width:380px){.pumps{grid-template-columns:1fr}.metric{font-size:22px}}
`;

class TEMPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({mode:"open"});
    this.tab = "overview";
    this.filter = "all";
    this.diagnosticFilter = "all";
    this.snapshot = null;
    this.error = null;
    this.inflight = false;
    this.timer = null;
    this.shadowRoot.addEventListener("click", e => {
      const button = e.target.closest("button[data-action]");
      if (!button) return;
      const action = button.dataset.action;
      if (action === "tab") {this.tab=button.dataset.value;this.render();}
      if (action === "filter") {this.filter=button.dataset.value;this.render();}
      if (action === "diagnostic-filter") {this.diagnosticFilter=button.dataset.value;this.render();}
      if (action === "refresh") this.refresh();
    });
  }
  set hass(value) {
    this._hass = value;
    if (this.isConnected && !this.snapshot && !this.inflight && !this.error) this.refresh();
    const menu=this.shadowRoot.querySelector("ha-menu-button");
    if(menu){menu.hass=value;menu.narrow=this._narrow;}
  }
  get hass(){return this._hass;}
  set narrow(value){this._narrow=value;const menu=this.shadowRoot.querySelector("ha-menu-button");if(menu)menu.narrow=value;}
  connectedCallback(){
    this.render();
    this.refresh();
    this.timer=setInterval(()=>{if(!document.hidden)this.refresh();},10000);
  }
  disconnectedCallback(){clearInterval(this.timer);this.timer=null;}
  async refresh(){
    if(!this._hass || this.inflight || !this.isConnected)return;
    this.inflight=true;
    try{
      const data=await this._hass.callWS({type:"thermal_energy_manager/snapshot"});
      if(!data || !data.data || !data.roles) throw new Error("Unvollständige TEM-Antwort");
      this.snapshot=data;this.error=null;
    }catch(error){this.error=String(error?.message||"TEM konnte nicht erreicht werden.");}
    finally{this.inflight=false;if(this.isConnected)this.render();}
  }
  label(role){return this.snapshot?.labels?.[role]||role;}
  val(role){return this.snapshot?.data?.values?.[role];}
  older(role){return (this.snapshot?.data?.age_warnings||[]).includes(role);}
  model(key){return this.snapshot?.data?.decisions?.[key]||{};}
  tag(v){return `<span class="tag ${v===true?"good":v===null||v===undefined?"warn":""}">${state(v)}</span>`;}
  kpi(label,value,unit,foot,ic){
    return `<article class="kpi"><div class="kpi-head"><span>${esc(label)}</span>${icon(ic)}</div><div class="metric">${esc(value)} ${unit?`<span class="unit">${esc(unit)}</span>`:""}</div><div class="caption">${esc(foot)}</div></article>`;
  }
  pipe(role, d, cool=false){
    const value=(this.error||!this.snapshot?.coordinator_ok)?null:this.val(role), cls=value===true?"running":value===false?"":"unconfirmed";
    return `<path class="pipe ${cls} ${cool?"cool":""}" d="${d}"/>`;
  }
  pump(role,x,y,label){
    const value=(this.error||!this.snapshot?.coordinator_ok)?null:this.val(role);
    const cls=value===true?"running":value===false?"":"unconfirmed";
    return `<g transform="translate(${x} ${y})"><circle class="pump ${cls}" r="11"/><path d="M-3 -5 L6 0 L-3 5 Z" fill="${value===true?"#e88b48":"#87939a"}"/><text class="pumptext muted" y="24" text-anchor="middle">${esc(label)}</text></g>`;
  }
  diagram(){
    const t=k=>esc(reading(this.val(k),"°C")+(this.older(k)?" *":""));
    const hp=this.snapshot.data.heat_pump||{};
    const hpState=hp.enabled?(hp.running==null?"Unbekannt":state(hp.running)):"Vorbereitet";
    const on=k=>esc(state(this.val(k)));
    const source=(x,y,w,h,title,role,temperature,ic)=>`<g><rect class="component" x="${x}" y="${y}" width="${w}" height="${h}" rx="10"/><text x="${x+12}" y="${y+20}" class="label">${esc(title)}</text><text x="${x+12}" y="${y+43}" class="value" fill="#e88b48">${temperature?t(role):on(role)}</text><text x="${x+12}" y="${y+h-9}" class="mini muted">${temperature?"Kollektorfühler":esc(ic)}</text></g>`;
    return `<div class="mobile-zones">${["cellar_upper","cellar_lower","garage_upper","garage_middle","garage_lower","collector_house","collector_garage","outdoor"].map(k=>`<div class="mobile-zone"><span class="caption">${esc(this.label(k))}</span><strong>${t(k)}</strong></div>`).join("")}</div><div class="schematic-wrap"><svg class="schematic diagram" viewBox="0 0 900 512" role="img" aria-label="Funktionale Anlagenübersicht mit aktuellen Temperatur- und Pumpenmeldungen">
      <rect x="12" y="12" width="576" height="373" rx="13" class="area"/><text x="27" y="33" class="mini muted">KELLER UND HAUSDACH</text>
      <rect x="663" y="12" width="225" height="373" rx="13" class="area"/><text x="679" y="33" class="mini muted">GARAGE</text>
      ${this.pipe("house_solar_pump","M147 105 H239 V285 H285")} ${this.pump("house_solar_pump",239,139,"Solar Haus")}
      ${this.pipe("wood_pump","M157 267 H213 V326 H285")} ${this.pump("wood_pump",213,267,"Holz")}
      ${this.pipe("oil_enable","M157 182 H285")}
      <path class="pipe ${hp.enabled?(hp.running===true&&!this.error&&this.snapshot.coordinator_ok?"running":hp.running===false?"":"unconfirmed"):"unconfirmed"} cool" d="M437 350 H558 V122"/>
      <path class="pipe ${hp.enabled?(hp.running===true&&!this.error&&this.snapshot.coordinator_ok?"running":hp.running===false?"":"unconfirmed"):"unconfirmed"}" d="M477 122 V181 H437"/>
      ${this.pipe("layer_pump","M437 304 H493 V130 H437")} ${this.pump("layer_pump",493,212,"Schichtung")}
      ${this.pipe("garage_load_pump","M437 337 H617 V121 H688")}
      ${this.pipe("garage_unload_pump","M688 337 H637 V275 H437",true)}
      ${this.pump("garage_load_pump",617,337,"Zur Garage")} ${this.pump("garage_unload_pump",637,275,"Zum Keller")}
      ${this.pipe("garage_solar_pump","M776 106 V115 H840 V245 H861")} ${this.pump("garage_solar_pump",839,157,"Solar")}
      ${this.pipe("heating_pump_1","M338 359 V406 H171 V432",true)}
      ${this.pipe("heating_pump_2","M359 359 V432",true)}
      ${this.pipe("heating_pump_3","M380 359 V406 H554 V432",true)}
      ${this.pipe("dhw_pump","M285 129 H267 V411 H749 V432")}
      ${source(27,51,120,67,"Solar Haus","collector_house",true)}
      ${source(27,142,130,72,"Ölbrenner","oil_enable",false,"Nur Freigabe")}
      ${source(27,231,130,72,"Feststoffkessel","wood_active",false,"Temperatursignal")}
      <rect x="285" y="48" width="152" height="311" rx="15" class="component"/><text x="361" y="72" class="label" text-anchor="middle">Kellerspeicher</text>
      <rect x="296" y="84" width="130" height="100" rx="9" class="zone hot"/>
      <text x="308" y="104" class="mini muted">OBEN</text><text x="308" y="138" class="value">${t("cellar_upper")}</text><text x="308" y="163" class="mini muted">Speicherfühler</text>
      <rect x="296" y="196" width="130" height="151" rx="9" class="zone cool"/><text x="308" y="218" class="mini muted">UNTEN</text><text x="308" y="259" class="value">${t("cellar_lower")}</text><text x="308" y="323" class="mini muted">Speicherfühler</text>
      <g><rect x="454" y="48" width="124" height="74" rx="10" class="component"/><text x="466" y="68" class="label">Wärmepumpe</text><text x="466" y="89" class="label">${esc(hpState)}</text><text x="466" y="106" class="mini muted">${hp.enabled?"Betriebssignal":"Nicht eingebunden"}</text></g>
      ${source(688,45,171,67,"Solar Garage","collector_garage",true)}
      <rect x="688" y="115" width="174" height="244" rx="14" class="component"/>
      ${["garage_upper","garage_middle","garage_lower"].map((k,i)=>`<rect x="698" y="${125+i*75}" width="154" height="72" rx="7" class="zone ${["hot","mid","cool"][i]}"/><text x="709" y="${142+i*75}" class="mini muted">${["OBEN","MITTE","UNTEN"][i]}</text><text x="709" y="${173+i*75}" class="value">${t(k)}</text>`).join("")}
      <text x="775" y="377" class="mini muted" text-anchor="middle">Garagenspeicher · ${esc(number(this.snapshot.settings.garage_volume,0))} l Modell</text>
      <text x="18" y="417" class="mini muted">VERBRAUCHER / SCHALTMELDUNGEN</text>
      ${["heating_pump_1","heating_pump_2","heating_pump_3","dhw_pump"].map((k,i)=>{const x=85+i*193;return `<g><rect x="${x}" y="432" width="172" height="66" rx="9" class="component"/><circle cx="${x+15}" cy="452" r="4" fill="${this.val(k)===true?"#2dbb92":this.val(k)===false?"#87939a":"#d59a3d"}"/><text x="${x+25}" y="456" class="label">${i===3?"Warmwasser-Zirk.":"Heizkreis "+(i+1)}</text><text x="${x+12}" y="481" class="mini muted">Pumpe: ${on(k)}</text></g>`;}).join("")}
    </svg></div><div class="legend"><span><span class="line" style="border-color:var(--tem-hot)"></span>HA meldet Ein</span><span><span class="line idle"></span>Aus</span><span><span class="line unknown"></span>Unbekannt</span><span>Schema: funktional, kein bestätigter Durchfluss.</span><span>* Ältere HA-Meldung; Aktualität offen.</span></div>`;
  }
  decision(key,title,ic){
    const m=this.model(key);
    const s=m.state;
    const label=m.age_unconfirmed&&s!=null?"Unverifizierte Simulation":s===true?"Bedingung erfüllt":s===false?"Nicht erfüllt":"Unbekannt";
    const delay = key==="garage_release"?this.snapshot.settings.load_delay_s:
      this.snapshot.settings[key+(m.reason==="stop_timer"?"_stop_s":"_start_s")];
    const progress=typeof m.remaining_s==="number"&&delay>0?Math.max(0,Math.min(100,(1-m.remaining_s/delay)*100)):null;
    return `<div class="decision"><div class="decision-title"><span>${icon(ic)} ${esc(title)}</span><span class="tag ${m.age_unconfirmed?"warn":s===true?"good":s===null?"warn":""}">${label}</span></div><div class="detail">${esc(m.detail||"Noch keine Modellentscheidung.")}</div>${progress!==null?`<div class="meter"><div style="width:${progress}%"></div></div><div class="caption" style="margin-top:5px">Noch ${esc(m.remaining_s)} s</div>`:""}</div>`;
  }
  warningPanel(){
    const d=this.snapshot.data;
    const notices=[];
    for(const k of d.warnings||[])notices.push(k==="wood_pump_unconfirmed"?"Feststoffsignal aktiv, Pumpenschaltmeldung nicht bestätigt.":`${this.label(k)}: betriebliche Warnschwelle erreicht.`);
    if(d.age_warnings?.length)notices.push(`${d.age_warnings.length} ältere Temperaturmeldung(en); unverändert oder keine neue Meldung. Werte bleiben sichtbar.`);
    if(d.invalid?.length)notices.push(`${d.invalid.length} zugeordnete Entität(en) mit ungültigem Messwert.`);
    if(d.grid?.mode==="signed"&&d.grid.net_w==null)notices.push(d.grid.status);
    if(this.snapshot.journal_error)notices.push(this.snapshot.journal_error);
    if(!notices.length)notices.push("Keine Hinweise in der aktuellen Momentaufnahme. Dies ist keine Sicherheitsfreigabe.");
    return notices.map(s=>`<div class="notice ${d.warnings?.length||d.invalid?.length||d.age_warnings?.length||(d.grid?.mode==="signed"&&d.grid.net_w==null)||this.snapshot.journal_error?"":"ok"}">${icon("shield")}<span>${esc(s)}</span></div>`).join("");
  }
  heatPump(){
    const h=this.snapshot.data.heat_pump||{};
    const status=!h.enabled?"Vorbereitet · nicht eingebunden":h.running==null?"Betriebssignal unbekannt":h.running?"HA meldet Betrieb":"HA meldet Stillstand";
    const temp=(v,role)=>reading(v,"°C")+(this.older(role)?" *":"");
    return `<section class="panel" style="margin-top:14px"><div class="panel-head"><div><h2>Wärmepumpe</h2><div class="caption">Hydraulik: Keller unten unten → WP → Keller oben unten</div></div><span class="tag ${h.enabled&&h.running===true?"good":h.enabled&&h.running==null?"warn":""}">${esc(status)}</span></div><div class="panel-body"><div class="config-grid">
      <div><div class="caption">Installierte Nennwerte (Konfiguration)</div><div class="config-row"><span>Wärmeleistung</span><strong>${esc(reading(h.nominal_thermal_w,"W",0))}</strong></div><div class="config-row"><span>Elektrische Aufnahme</span><strong>${esc(reading(h.nominal_electric_w,"W",0))}</strong></div></div>
      <div><div class="caption">Gemeldete Leistung / Temperatur</div><div class="config-row"><span>Elektrische Leistung</span><strong>${esc(reading(h.electric_w,"W",0))}</strong></div><div class="config-row"><span>Wärmeleistung</span><strong>${esc(reading(h.thermal_w,"W",0))}</strong></div><div class="config-row"><span>Eintritt / Austritt</span><strong>${esc(temp(h.inlet_c,"heat_pump_inlet"))} / ${esc(temp(h.outlet_c,"heat_pump_outlet"))}</strong></div><div class="config-row"><span>Momentanes Leistungsverhältnis (COP, rechnerisch)</span><strong>${esc(number(h.cop,2))}</strong></div><div class="config-row"><span>Freigabemeldung (kein Laufnachweis)</span><strong>${esc(h.enabled?state(h.enable):"Nicht eingebunden")}</strong></div></div>
      </div><div class="caption" style="margin-top:10px">Nennwerte sind keine Messdaten. Keine Freigabe, keine Schaltung, keine automatische WP-Anforderung. ${h.enabled?"":'Monitoring später über die TEM-Integrationsoptionen aktivieren und Entitäten zuordnen.'}</div></div></section>`;
  }
  gridPanel(){
    const g=this.snapshot.data.grid||{};
    const configured=g.mode==="signed"?this.snapshot.settings.grid_signed:
      [this.snapshot.settings.grid_import,this.snapshot.settings.grid_export].filter(Boolean).join(" / ");
    const sign=g.positive_direction==="import"?"Positiv = Netzbezug":g.positive_direction==="export"?"Positiv = Einspeisung":"Vorzeichenrichtung offen";
    return `<section class="panel" style="margin-top:14px"><div class="panel-head"><div><h2>Netzleistung</h2><div class="caption">${g.mode==="signed"?"Bidirektionaler CT-Sensor · "+esc(sign):"Getrennte Sensoren für Bezug und Einspeisung"}</div></div><span class="tag ${g.net_w==null?"warn":"good"}">${esc(g.status||"Unbekannt")}</span></div><div class="panel-body"><div class="config-grid">
    <div><div class="config-row"><span>Netzbezug</span><strong>${esc(reading(g.import_w,"W",0))}</strong></div><div class="config-row"><span>Netzeinspeisung</span><strong>${esc(reading(g.export_w,"W",0))}</strong></div></div>
    <div><div class="config-row"><span>Netto-Netzleistung (Bezug positiv)</span><strong>${esc(reading(g.net_w,"W",0))}</strong></div><div class="config-row"><span>Rechnerischer Überschuss</span><strong>${esc(reading(g.surplus_w,"W",0))}</strong></div></div>
    </div>${g.mode==="signed"?`<div class="config-row"><span>CT-Rohleistung (vorzeichenbehaftet)</span><strong>${esc(reading(g.signed_raw_w,"W",0))}</strong></div>`:""}<div class="entity" style="margin-top:8px">${esc(configured||"Noch nicht zugeordnet")}</div></div></section>`;
  }
  livePanel(){
    const x=this.snapshot.data.live||{mode:"read_only",modules:{}};
    const states=x.modules||{};
    return `<section class="panel" style="margin-top:14px"><div class="panel-head"><div><h2>Betriebsmodus</h2><div class="caption">${x.mode==="live"?"Reale Schaltbefehle nur für freigegebene Solar-, Speicher-, Heizkreis- und Feststoffpumpen sowie die Anlagensteuerung.":"Keine TEM-Schaltbefehle."}</div></div><span class="tag ${x.mode==="live"?"warn":""}">${x.mode==="live"?"Live":"Simulation"}</span></div><div class="panel-body">${this.snapshot.data.plant_unattended?`<div class="notice"><strong>Achtung: Niemand steuert die Anlage. Die bisherige Automation ist aus und TEM schaltet nicht.</strong></div>`:""}<div class="config-grid">${Object.keys(states).map(c=>{const m=states[c]||{};return `<div><div class="config-row"><strong>${esc(m.label||(c==="house"?"Solarthermie Haus":c==="garage"?"Solarthermie Garage":this.label(c)))}</strong><span class="tag ${m.fault?"warn":""}">${esc(m.status||"Simulation")}</span></div>${c==="wood_pump"||c.startsWith("plant_")?`<div class="config-row"><span>Restzeit</span><strong>${m.remaining_s==null?"—":esc(m.remaining_s)+" s"}</strong></div>`:`<div class="config-row"><span>Lokale Reglerfreigabe</span><strong>${esc(state(m.permit))}</strong></div>`}${m.detail?`<div class="detail">${esc(m.detail)}</div>`:""}<div class="config-row"><span>Letzter TEM-Befehl</span><strong>${esc(m.last_command||"—")}</strong></div><div class="entity">${esc(m.entity||"Nicht zugeordnet")}</div></div>`;}).join("")}</div><div class="caption" style="margin-top:12px">Warmwasser und WP sind weiterhin Modell/Monitoring, Öl schaltet nur die Anlagensteuerung. Wechsel zu Simulation beendet weitere TEM-Befehle, übergibt aber nicht automatisch die Regelung an alte Automationen.</div><a class="btn" style="margin-top:10px;display:inline-flex" href="/config/integrations/integration/thermal_energy_manager">Betriebsmodus ändern</a></div></section>`;
  }
  strategyPanel(){
    const s=this.snapshot.data.strategy||{}, decisions=s.decisions||{};
    const names={wood_pump:"Feststoffpumpe",oil_enable:"Ölheizung",layer_pump:"Schichtpumpe",garage_load_pump:"Keller → Garage",garage_unload_pump:"Garage → Keller",heating_pump_1:"Heizkreis 1",heating_pump_2:"Heizkreis 2",heating_pump_3:"Heizkreis 3",dhw_pump:"Warmwasserzirkulation",heat_pump_enable:"Wärmepumpe"};
    return `<section class="panel" style="margin-top:14px"><div class="panel-head"><div><h2>Regelungsmodelle</h2><div class="caption">Modellanforderungen, nicht tatsächliche Aktorzustände.</div></div></div><div class="panel-body"><div class="config-grid">
    <div><div class="config-row"><span>Dynamische Kellerreserve</span><strong>${esc(reading(s.reserve_c,"°C"))}</strong></div><div class="config-row"><span>Komfortreferenz</span><strong>${esc(reading(s.comfort_target,"°C"))}</strong></div></div>
    <div><div class="config-row"><span>Heizbedarf gesamt</span><strong>${esc(state(s.heat_demand))}</strong></div><div class="config-row"><span>Feststoffpumpen-Zustandswechsel</span><strong>${esc(s.wood_pump_changes??"—")}</strong></div></div>
    </div><div class="config-grid" style="margin-top:12px">${Object.entries(decisions).map(([k,m])=>`<div class="notice"><div style="width:100%"><div class="config-row"><strong>${esc(names[k]||k)}</strong><span class="tag ${m.state===true?"good":m.state==null?"warn":""}">${m.age_unconfirmed?"Aktualität offen":m.state===true?"Anforderung":m.state===false?"Keine Anforderung":"Unbekannt"}</span></div><div class="detail">${esc(m.detail)}</div></div></div>`).join("")}</div>${(s.transfer_monitor||[]).map(t=>`<div class="config-row"><span>${esc(names[t.actor]||t.actor)} · Zieltemperaturtrend</span><strong>${esc(reading(t.destination_change_k,"K"))}</strong></div>`).join("")}</div></section>`;
  }
  eventList(events){
    if(!events.length)return '<div class="empty">Keine passenden Ereignisse vorhanden.</div>';
    return events.map(e=>`<div class="event"><span class="symbol ${e.level==="warning"?"warn":""}">${icon(e.level==="warning"?"shield":"list")}</span><div><b>${esc(e.title)}</b><div class="detail">${esc(e.detail)}</div></div><time>${esc(date(e.at))}</time></div>`).join("");
  }
  overview(){
    const d=this.snapshot.data;
    const mapped=this.snapshot.roles.actor.filter(k=>k!=="heat_pump_enable"||d.heat_pump?.enabled);
    const active=mapped.filter(k=>d.values[k]===true).length;
    const known=mapped.filter(k=>typeof d.values[k]==="boolean").length;
    return `<div class="kpis">
      ${this.kpi("Garage · Wärmereserve",number(d.garage_energy,1),"kWh",`Schätzung über ${number(this.snapshot.settings.energy_reference,0)} °C${["garage_upper","garage_middle","garage_lower"].some(k=>this.older(k))?" · Aktualität offen":""}`,"tank")}
      ${this.kpi("Keller oben",number(d.values.cellar_upper),"°C",this.older("cellar_upper")?"Letzte HA-Meldung · Aktualität offen":"HA-Messwert","heat")}
      ${this.kpi("Netzstromüberschuss",number(d.grid_surplus,0),"W",d.grid_surplus==null?(d.grid?.status||"Netzmesswerte prüfen"):(d.grid?.mode==="signed"?"Aus bidirektionalem CT-Sensor":"Rechnerisch aus Bezug und Einspeisung"),"energy")}
      ${this.kpi("Schaltmeldungen Ein",known?active+" / "+known:"—","","Nur bekannte Aktor-Zustände","pump")}
    </div>
    <div class="main-grid"><section class="panel"><div class="panel-head"><div><h2>Anlagenübersicht</h2><div class="caption">HA-Messwerte · funktionale Verbindungen</div></div><span class="tag">${d.live?.mode==="live"?"Live":"Simulation"}</span></div>${this.diagram()}</section>
    <div class="side"><section class="panel"><div class="panel-head"><h2>Modellentscheidungen</h2></div><div class="panel-body">${this.decision("solar_house","Solar Haus","sun")}<div class="caption" style="margin-top:-5px;margin-bottom:9px">ΔT: ${esc(reading(d.solar_house_delta,"K"))}</div>${this.decision("solar_garage","Solar Garage","sun")}<div class="caption" style="margin-top:-5px;margin-bottom:9px">ΔT: ${esc(reading(d.solar_garage_delta,"K"))}</div>${this.decision("garage_release","Garagebeladung","tank")}</div></section>
    <section class="panel"><div class="panel-head"><h2>Messwertdiagnose</h2><button class="btn" data-action="tab" data-value="diagnostics">Details</button></div><div class="panel-body">${this.warningPanel()}</div></section></div></div>
    ${this.gridPanel()}
    ${this.strategyPanel()}
    ${this.livePanel()}
    ${this.heatPump()}
    <div class="bottom"><section class="panel"><div class="panel-head"><h2>Pumpen und Aktoren</h2><span class="caption">Gemeldete Zustände</span></div><div class="panel-body pumps">${mapped.map(k=>`<div class="pump-row"><div class="labelgroup">${icon(k==="oil_enable"?"heat":"pump")}<span>${esc(this.label(k))}</span></div>${this.tag(this.val(k))}</div>`).join("")}</div></section>
    <section class="panel"><div class="panel-head"><h2>Letzte Ereignisse</h2><button class="btn" data-action="tab" data-value="log">Protokoll</button></div><div class="panel-body">${this.eventList((this.snapshot.events||[]).slice(0,6))}</div></section></div>`;
  }
  trialPanel(){
    const t=this.snapshot.trial;
    if(!t)return "";
    const names={oil:"Ölheizung",transfer:"Transferpumpen (Paar)",solar_house:"Solar Haus mit Schichtpumpe",solar_garage:"Solar Garage"};
    const list=[...(t.deviations||[])].reverse();
    const rows=Object.entries(t.groups||{}).map(([g,v])=>`<div class="config-row"><span>${esc(names[g]||g)}</span><strong>${esc(number(v.compared_s/3600))} h verglichen · ${esc(v.starts)}× eingeschaltet · ${list.filter(d=>d.group===g).length} Abweichungen</strong></div>`).join("");
    const items=list.map(d=>{
      const min=d.end?Math.max(1,Math.round((Date.parse(d.end)-Date.parse(d.start))/60000)):null;
      const end=d.open?"dauert an":min===null?"Ende unbekannt (Neustart)":`${min} min`;
      return `<div class="event"><span class="symbol warn">${icon("shield")}</span><div><b>${esc(names[d.group]||d.group)}: TEM wollte ${d.target?"EIN":"AUS"}</b><div class="detail">${esc(d.detail)} · ${esc(end)}</div></div><time>${esc(date(d.start))}</time></div>`;
    }).join("");
    return `<section class="panel" style="margin-bottom:14px"><div class="panel-head"><div><h2>Probelauf: Abweichungen</h2><div class="caption">${t.started?`Vergleich seit ${esc(date(t.started))}`:"Noch kein Vergleich"} · Abweichungen ab 150 s · letzte 200</div></div></div><div class="panel-body">${rows}${items||`<div class="empty">${t.started?"Keine Abweichungen.":"Noch keine Daten."}</div>`}</div></section>`;
  }
  log(){
    const all=this.snapshot.events||[];
    const events=all.filter(e=>this.filter==="all"||(this.filter==="warnings"&&e.level==="warning")||(this.filter==="switch"&&(e.key.startsWith("switch:")||e.key.startsWith("live:")))||(this.filter==="model"&&(["solar_house","solar_garage","garage_release","mode"].includes(e.key)||e.key.startsWith("strategy:"))));
    return `${this.trialPanel()}<section class="panel"><div class="panel-head"><div><h2>Entscheidungsprotokoll</h2><div class="caption">${esc(this.snapshot.event_count)} lokale Einträge · maximal 90 Tage / 10.000 Ereignisse · letzte 200 angezeigt</div></div></div><div class="panel-body"><div class="filters">${[["all","Alle"],["model","Modell"],["warnings","Warnungen"],["switch","Schaltmeldungen"]].map(([k,l])=>`<button class="btn ${this.filter===k?"selected":""}" data-action="filter" data-value="${k}">${l}</button>`).join("")}</div>${this.eventList(events)}</div></section>`;
  }
  diagnostics(){
    const d=this.snapshot.data, rows=Object.entries(d.readings||{}).filter(([k,r])=>!r.inactive&&(!k.startsWith("heat_pump_")||d.heat_pump?.enabled));
    const valid=rows.filter(([k,r])=>r.entity&&d.values[k]!==null).length;
    const unassigned=rows.filter(([k,r])=>!r.entity).length;
    const selected=rows.filter(([k,r])=>this.diagnosticFilter==="all"||(this.diagnosticFilter==="older"&&this.older(k))||(this.diagnosticFilter==="invalid"&&r.entity&&d.values[k]==null)||(this.diagnosticFilter==="unassigned"&&!r.entity)||(this.diagnosticFilter==="power"&&this.snapshot.roles.power.includes(k)&&k.startsWith("grid_")));
    return `<section class="panel"><div class="panel-head"><div><h2>Messwertdiagnose</h2><div class="caption">Rohwerte, Einheiten, Quellen und HA-Zeitstempel</div></div></div><div class="panel-body"><div class="diagnose-stats"><span class="tag good">${valid} lesbar</span><span class="tag warn">${d.invalid.length} ungültig</span><span class="tag warn">${(d.age_warnings||[]).length} Aktualität offen</span><span class="tag">${unassigned} nicht konfiguriert</span></div><div class="filters">${[["all","Alle"],["invalid","Ungültig"],["older","Ältere Meldung"],["unassigned","Nicht zugeordnet"],["power","Netzstrom"]].map(([k,l])=>`<button class="btn ${this.diagnosticFilter===k?"selected":""}" data-action="diagnostic-filter" data-value="${k}">${l}</button>`).join("")}</div>
    <div class="tablewrap"><table><thead><tr><th>Messstelle / Quelle</th><th>Verarbeitet</th><th>Rohwert</th><th>HA gemeldet</th><th>Bewertung</th></tr></thead><tbody>
    ${selected.map(([k,r])=>{const val=d.values[k];const u=this.snapshot.roles.temperature.includes(k)?"°C":this.snapshot.roles.power.includes(k)?"W":"";return `<tr><td><strong>${esc(this.label(k))}</strong><div class="entity">${esc(r.entity||"Nicht zugeordnet")}</div></td><td>${esc(typeof val==="boolean"?state(val):reading(val,u,u==="W"?0:1))}</td><td>${esc(r.raw)} ${esc(r.unit||"")}</td><td>${esc(date(r.reported_at))}<div class="caption">${r.age_s!=null?esc(r.age_s)+" s alt":""}</div></td><td><span class="tag ${this.older(k)?"warn":val==null?r.entity?"warn":"":"good"}">${this.older(k)?"Aktualität offen":val==null?r.entity?"Ungültig":"Offen":"Lesbar"}</span><div class="detail">${esc(d.quality[k])}</div></td></tr>`;}).join("")}
    </tbody></table></div>${selected.length?"":'<div class="empty">Keine passenden Messstellen.</div>'}
    <div class="caption" style="margin-top:14px">Ältere Meldungen bleiben sichtbar: HA hat keinen neuen Zeitstempel erhalten. Das kann bei konstanten Werten normal sein, bestätigt aber keine aktuelle physische Messung. „Lesbar“ bestätigt nur die HA-Datenqualität. Bei erneut veröffentlichten, veralteten Buswerten oder falsch kalibrierten Sensoren kann die reale Messqualität trotzdem beeinträchtigt sein.</div></div></section>`;
  }
  config(){
    const cfg=this.snapshot.settings;
    const groups=[
      ["Speicher",["load_min","load_pause","load_delay_s","garage_volume","energy_reference","transfer_on","transfer_off","transfer_delay_s","layer_on","layer_off","layer_delay_s","dynamic_reserve_enabled"]],
      ["Solar Haus",["solar_house_on","solar_house_off","solar_house_start_s","solar_house_stop_s","solar_house_normal_max"]],
      ["Solar Garage",["solar_garage_on","solar_garage_off","solar_garage_start_s","solar_garage_stop_s","solar_garage_normal_max"]],
      ["Wärmepumpe",["heat_pump_enabled","heat_pump_nominal_electric","heat_pump_nominal_thermal"]],
      ["Netzstrom",["grid_meter_mode","grid_positive_direction","grid_signed","grid_import","grid_export"]],
      ["Wärmeerzeuger",["oil_day_start_h","oil_day_end_h","oil_hysteresis","wood_cycle_window_s","heating_storage_target"]],
      ["Raumkomfort",["comfort_day","comfort_night"]],
      ["Betriebsmodus",["operation_mode"]],
      ["Anlagensteuerung",["plant_control_enabled","legacy_controller","oil_schedule","disinfection_schedule","oil_lower_start","disinfection_temp","plant_stale_s"]],
      ["Diagnose",["cellar_warning","garage_warning","stale_s","temperature_strict_age","power_stale_s","startup_s"]]
    ];
    const textValue=v=>({separate:"Zwei Sensoren",signed:"Ein bidirektionaler CT-Sensor",unconfirmed:"Noch nicht geprüft",import:"Positiv = Netzbezug",export:"Positiv = Einspeisung",read_only:"Simulation",live:"Live"})[v]||v;
    return `<section class="panel" style="margin-bottom:14px"><div class="panel-head"><div><h2>Konfiguration</h2><div class="caption">Parameter und Entitätszuordnung werden in den Integrationsoptionen bearbeitet.</div></div><a class="btn primary" href="/config/integrations/integration/thermal_energy_manager">${icon("setting")} Integration öffnen</a></div><div class="panel-body"><div class="caption">Die vorhandenen Zuordnungen aus v0.1.0 bleiben erhalten. Die Konfigurationsbereiche Speicher, Solarthermie, Wärmeerzeuger, Wärmepumpe, Heizkreise, Netzstrom, Betriebsmodus und Diagnose sind getrennt auswählbar. Entitäten sind optional.</div></div></section><div class="config-grid">${groups.map(([name,keys])=>`<section class="panel"><div class="panel-head"><h2>${esc(name)}</h2></div><div class="panel-body">${keys.map(k=>`<div class="config-row"><span>${esc(this.label(k))}</span><span>${esc(typeof cfg[k]==="boolean"?(cfg[k]?"Ja":"Nein"):typeof cfg[k]==="string"?textValue(cfg[k]):number(cfg[k],Number.isInteger(cfg[k])?0:1))}</span></div>`).join("")}</div></section>`).join("")}</div>`;
  }
  render(){
    const d=this.snapshot?.data;
    const bad=this.error||(this.snapshot&&!this.snapshot.coordinator_ok);
    const mode=d?.initializing?"Initialisierung":d?.live?.mode==="live"?"Live":"Simulation";
    const nav=[["overview","Übersicht","grid"],["log","Entscheidungen","list"],["diagnostics","Diagnose","shield"],["config","Konfiguration","setting"]];
    const body=!this.snapshot?'<div class="panel loading">Warte auf TEM-Messwerte …</div>':this.tab==="log"?this.log():this.tab==="diagnostics"?this.diagnostics():this.tab==="config"?this.config():this.overview();
    this.shadowRoot.innerHTML=`<style>${CSS}</style><main class="shell">
      <header class="header"><div class="brand"><ha-menu-button></ha-menu-button><div class="mark">${icon("heat")}</div><div><div class="eyebrow">THERMAL ENERGY MANAGER</div><h1>Heizungsmanagement</h1></div></div><div class="header-right"><span class="mode"><span class="dot ${bad?"bad":d?.initializing?"wait":"on"}"></span>${esc(mode)}</span><div class="updated">v${esc(this.snapshot?.version||"0.4.1")}<br>${d?.updated_at?"Stand "+esc(date(d.updated_at)):"Keine Momentaufnahme"}</div><button class="btn" data-action="refresh" aria-label="Momentaufnahme aktualisieren">${icon("refresh")}</button></div></header>
      ${bad?`<div class="global-error"><strong>Aktuelle Daten nicht bestätigt.</strong> ${esc(this.error||"Letzte Koordinator-Aktualisierung fehlgeschlagen.")} ${d?"Die letzte Momentaufnahme wird noch angezeigt.":""}</div>`:""}
      <nav class="tabs" aria-label="TEM Bereiche" role="tablist">${nav.map(([key,label,ic])=>`<button class="nav" role="tab" aria-selected="${this.tab===key}" data-action="tab" data-value="${key}">${icon(ic)}${label}</button>`).join("")}</nav>
      ${body}<div class="foot">Live nur für fachlich freigegebene normale Pumpen · Keine Sicherheitsfreigabe durch TEM</div>
    </main>`;
    const menu=this.shadowRoot.querySelector("ha-menu-button");if(menu){menu.hass=this._hass;menu.narrow=this._narrow;}
  }
}
if(!customElements.get("tem-energy-panel"))customElements.define("tem-energy-panel",TEMPanel);
