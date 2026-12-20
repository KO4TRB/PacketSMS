let lastMaxId=null,soundEnabled=true,currentPeer="",appState={threads:{},tx_mode:"APRS-IS"},map=null,markers={},rawPackets=[];
const msgInput=document.getElementById("msgInput");
msgInput.addEventListener("input",()=>{document.getElementById("charCount").textContent=`${msgInput.value.length} / 67`;});

function switchTab(name,btn){
  document.querySelectorAll(".view").forEach(v=>v.classList.remove("active"));
  document.querySelectorAll(".tab-btn").forEach(b=>b.classList.remove("active"));
  document.getElementById("view-"+name).classList.add("active");
  btn.classList.add("active");
  if(name==="map"){initMap();setTimeout(()=>map.invalidateSize(),150);loadStations();}
  if(name==="stations") loadStations();
  if(name==="packets") loadPackets();
}

function initMap(){
  if(map) return;
  map=L.map("map").setView([36.475,-81.128],10);
  L.tileLayer("/tiles/{z}/{x}/{y}.png",{attribution:"© OpenStreetMap"}).addTo(map);
  L.circleMarker([36.475,-81.128],{radius:8,color:"#38bdf8",fillOpacity:0.9}).addTo(map).bindPopup("<b>KO4TRB-7</b><br>Home Station");
}

function msgStation(call){
  if(!appState.threads[call]) appState.threads[call]=[];
  currentPeer=call;
  switchTab("chat",document.querySelector(".tab-btn"));
  render();
}

async function loadStations(){
  const res=await fetch("/api/stations"),stns=await res.json(),tbody=document.getElementById("stnBody");
  tbody.innerHTML="";
  stns.forEach(s=>{
    let wx="";
    if(s.weather_json){try{const w=JSON.parse(s.weather_json);wx=`${w.temperature!=null?'🌡️'+Math.round(w.temperature*9/5+32)+'°F ':''}${w.wind_speed!=null?'💨'+Math.round(w.wind_speed*2.237)+'mph ':''}${w.humidity!=null?'💧'+w.humidity+'%':''}`;}catch(e){}}
    const tr=document.createElement("tr");
    tr.innerHTML=`<td><b>${s.callsign}</b></td><td class="${s.via==='RF'?'via-rf':'via-is'}">${s.via}</td><td>${s.lat?s.lat.toFixed(4)+', '+s.lon.toFixed(4):'-'}</td><td>${wx||'-'}</td><td>${s.comment||''}</td><td>${s.last_heard}</td><td><button class="macro-btn" onclick="msgStation('${s.callsign}')">Chat</button></td>`;
    tbody.appendChild(tr);
    if(map && s.lat && s.lon){
      const html=`<b>${s.callsign}</b> (${s.via})<br>${wx?wx+'<br>':''}${s.comment||''}<br><button onclick="msgStation('${s.callsign}')">Message</button>`;
      if(markers[s.callsign]) markers[s.callsign].setLatLng([s.lat,s.lon]).setPopupContent(html);
      else markers[s.callsign]=L.marker([s.lat,s.lon]).addTo(map).bindPopup(html);
    }
  });
}

async function loadPackets(){const r=await fetch("/api/packets");rawPackets=await r.json();renderPackets();}
function renderPackets(){
  const q=document.getElementById("pktFilter").value.toUpperCase(),box=document.getElementById("pktList");
  box.innerHTML="";
  rawPackets.filter(p=>!q||p.raw_tnc2.toUpperCase().includes(q)||p.pkt_type.toUpperCase().includes(q)).forEach(p=>{
    const d=document.createElement("div");d.className="raw-line";
    d.innerHTML=`<span class="${p.via.startsWith('RF')?'via-rf':'via-is'}">[${p.via}]</span> <span style="color:#94a3b8">${p.timestamp}</span> <b>(${p.pkt_type})</b> ${p.raw_tnc2}`;
    box.appendChild(d);
  });
}

async function toggleBeacon(){const r=await fetch("/api/beacon/toggle",{method:"POST"});const d=await r.json();updateBeaconUI(d.enabled);}
function updateBeaconUI(e){const b=document.getElementById("bcnBtn");if(b){b.textContent=e?"📍 Beacon: ON":"📍 Beacon: OFF";b.className="mode-btn"+(e?" active":"");}}
function toggleMute(){soundEnabled=!soundEnabled;const b=document.getElementById("muteBtn");b.textContent=soundEnabled?"🔔":"🔇";b.className="mode-btn"+(soundEnabled?" active":"");if(soundEnabled)playChime();}
function playChime(){if(!soundEnabled)return;try{const c=new(window.AudioContext||window.webkitAudioContext)();[659.25,880].forEach((f,i)=>{const o=c.createOscillator(),g=c.createGain();o.frequency.setValueAtTime(f,c.currentTime+i*0.12);g.gain.setValueAtTime(0.15,c.currentTime+i*0.12);g.gain.exponentialRampToValueAtTime(0.001,c.currentTime+i*0.12+0.35);o.connect(g);g.connect(c.destination);o.start(c.currentTime+i*0.12);o.stop(c.currentTime+i*0.12+0.35);});}catch(e){}}
async function setMode(mode){await fetch("/api/mode",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({mode})});pollState();}
function startThread(){const i=document.getElementById("newCallInput"),c=i.value.trim().toUpperCase();if(!c)return;if(!appState.threads[c])appState.threads[c]=[];currentPeer=c;i.value="";render();}
function quickFill(c,t){if(!appState.threads[c])appState.threads[c]=[];currentPeer=c;msgInput.value=t;document.getElementById("charCount").textContent=`${msgInput.value.length} / 67`;render();msgInput.focus();}
async function sendMessage(){if(!currentPeer)return alert("Select a callsign first.");const t=msgInput.value.trim();if(!t)return;msgInput.value="";document.getElementById("charCount").textContent="0 / 67";await fetch("/api/send",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({to:currentPeer,text:t})});pollState();}
function statusIcon(s){return s==="acked"?"✓ ACK":s==="retrying"?"↻ Sending...":s==="unacked"?"⚠ No ACK":s==="tx_error"?"✕ Link Offline":"";}

function render(){
  const l=document.getElementById("threadList");l.innerHTML="";const peers=Object.keys(appState.threads);
  if(!currentPeer&&peers.length>0)currentPeer=peers[peers.length-1];
  peers.forEach(p=>{const m=appState.threads[p],last=m[m.length-1],d=document.createElement("div");d.className="thread-item"+(p===currentPeer?" active":"");d.onclick=()=>{currentPeer=p;render();};d.innerHTML=`<div class="thread-call">${p}</div><div class="thread-preview">${last?last.body:"New conversation"}</div>`;l.appendChild(d);});
  document.getElementById("activePeer").textContent=currentPeer?`Chat with ${currentPeer}`:"Select or add a callsign";
  const box=document.getElementById("msgContainer");box.innerHTML="";
  (appState.threads[currentPeer]||[]).forEach(m=>{const b=document.createElement("div");b.className=`bubble ${m.dir}`;b.innerHTML=`<div>${m.body}</div><div class="meta">[${m.via}] ${m.ts} ${m.dir==='out'?'• '+statusIcon(m.status):''}</div>`;box.appendChild(b);});
  box.scrollTop=box.scrollHeight;
}
async function pollState(){
  try{
    const r=await fetch("/api/state"),d=await r.json();
    const isB=document.getElementById("isBadge");isB.textContent=d.is_connected?"APRS-IS Online":"APRS-IS Offline";isB.className="badge "+(d.is_connected?"online":"offline");
    const rfB=document.getElementById("rfBadge");rfB.textContent=d.rf_connected?"RF Online":"RF Offline";rfB.className="badge "+(d.rf_connected?"online":"offline");
    document.getElementById("btnIS").className="mode-btn"+(d.tx_mode==="APRS-IS"?" active":"");
    document.getElementById("btnRF").className="mode-btn"+(d.tx_mode==="RF"?" active":"");
    document.getElementById("sendBtn").textContent=`Send ${d.tx_mode}`;
    if(typeof d.beacon_enabled!=="undefined")updateBeaconUI(d.beacon_enabled);
    const allMsgs=Object.values(d.threads||{}).flat(),maxId=allMsgs.reduce((m,x)=>Math.max(m,x.id||0),0);
    if(lastMaxId!==null&&maxId>lastMaxId&&allMsgs.some(x=>x.id>lastMaxId&&x.dir==="in"))playChime();
    lastMaxId=maxId;appState.threads={...appState.threads,...d.threads};render();
    if(document.getElementById("view-map").classList.contains("active")||document.getElementById("view-stations").classList.contains("active"))loadStations();
    if(document.getElementById("view-packets").classList.contains("active"))loadPackets();
  }catch(e){}
}
setInterval(pollState,2500);pollState();

let trackLines={},ringsLayer=null,tracksLayer=null;
function setupMapOverlays(){
  if(!map || ringsLayer) return;
  ringsLayer=L.layerGroup().addTo(map);
  tracksLayer=L.layerGroup().addTo(map);
  [5,15,30].forEach(mi=>{
    L.circle([36.475,-81.128],{radius:mi*1609.34,color:"#38bdf8",weight:1,dashArray:"6,6",fill:false,interactive:false}).addTo(ringsLayer);
    L.marker([36.475+(mi/69), -81.128],{interactive:false,icon:L.divIcon({className:"",html:`<span style="color:#38bdf8;font-size:11px;font-weight:700;text-shadow:0 0 4px #000">${mi} mi</span>`})}).addTo(ringsLayer);
  });
  L.control.layers(null,{"📡 RF Range Rings (5/15/30 mi)":ringsLayer,"〰️ Station Breadcrumb Trails":tracksLayer},{collapsed:true}).addTo(map);
}

async function loadTracks(){
  if(!map) return;
  setupMapOverlays();
  const r=await fetch("/api/tracks"),data=await r.json();
  Object.entries(data).forEach(([call,info])=>{
    const col=info.via.startsWith("RF")?"#22c55e":"#38bdf8";
    if(trackLines[call]) trackLines[call].setLatLngs(info.pts);
    else trackLines[call]=L.polyline(info.pts,{color:col,weight:3,opacity:0.8}).addTo(tracksLayer).bindPopup(`<b>${call}</b> Trail (${info.pts.length} pts)`);
  });
}
const _origLoadStations=loadStations;
loadStations=async function(){await _origLoadStations();await loadTracks();};

let objLayer=null;
function enableObjectDrop(){
  if(!map || objLayer) return;
  objLayer=L.layerGroup().addTo(map);
  map.on("click",e=>{
    const lat=e.latlng.lat.toFixed(5),lon=e.latlng.lng.toFixed(5);
    const html=`<div style="min-width:210px;font-family:system-ui">
      <b>📍 Drop Tactical APRS Object</b><br>
      <small>${lat}, ${lon}</small><br><br>
      <input id="objName" placeholder="Name (max 9 chars)" maxlength="9" style="width:100%;padding:4px;margin-bottom:5px;text-transform:uppercase"><br>
      <select id="objSym" style="width:100%;padding:4px;margin-bottom:5px">
        <option value="/r">📻 Repeater (/r)</option>
        <option value="/;">⛺ POTA / Portable (/;)</option>
        <option value="/c">🚨 Incident / EOC (/c)</option>
        <option value="/+">🏥 Red Cross / Aid (/+)</option>
        <option value="/W">⛈️ Weather Alert (/W)</option>
      </select><br>
      <input id="objCmt" placeholder="Comment (freq, tone, POTA #)" maxlength="40" style="width:100%;padding:4px;margin-bottom:6px"><br>
      <button onclick="sendTacticalObj(${lat},${lon},true)" style="background:#0284c7;color:#fff;border:none;padding:5px 10px;border-radius:4px;cursor:pointer;font-weight:700">Beacon Object</button>
    </div>`;
    L.popup().setLatLng(e.latlng).setContent(html).openOn(map);
  });
}

async function sendTacticalObj(lat,lon,alive,presetName,presetSym,presetCmt){
  const name=(presetName||document.getElementById("objName").value).trim().toUpperCase();
  if(!name) return alert("Enter an object name (up to 9 chars).");
  const sym=presetSym||document.getElementById("objSym").value;
  const comment=presetCmt!==undefined?presetCmt:document.getElementById("objCmt").value.trim();
  const r=await fetch("/api/object",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({name,lat,lon,sym_table:sym[0],sym_code:sym[1],comment,alive})});
  const d=await r.json();
  map.closePopup();
  if(d.ok && alive){
    L.circleMarker([lat,lon],{radius:8,color:"#f59e0b",fillOpacity:0.9}).addTo(objLayer)
      .bindPopup(`<b>📌 ${name}</b> (Object)<br>${comment}<br><button onclick="sendTacticalObj(${lat},${lon},false,'${name}','${sym}','')">Kill Object</button>`).openPopup();
  }
}
const _origOverlays=setupMapOverlays;
setupMapOverlays=function(){_origOverlays();enableObjectDrop();};

async function deleteChat(peer,ev){
  if(ev) ev.stopPropagation();
  if(!confirm(`Delete entire chat history with ${peer}?`)) return;
  await fetch(`/api/thread/${encodeURIComponent(peer)}`,{method:"DELETE"});
  delete appState.threads[peer];
  if(currentPeer===peer) currentPeer="";
  render();
}

const _origRender=render;
render=function(){
  _origRender();
  document.querySelectorAll("#threadList .thread-item").forEach(div=>{
    const call=div.querySelector(".thread-call")?.textContent;
    if(!call || div.querySelector(".del-btn")) return;
    div.style.display="flex"; div.style.justifyContent="space-between"; div.style.alignItems="center";
    const wrap=document.createElement("div"); wrap.style.overflow="hidden";
    while(div.firstChild) wrap.appendChild(div.firstChild);
    const btn=document.createElement("button");
    btn.className="del-btn"; btn.textContent="🗑️"; btn.title="Delete Chat";
    btn.style.cssText="background:transparent;border:none;color:#ef4444;cursor:pointer;font-size:14px;padding:4px";
    btn.onclick=(e)=>deleteChat(call,e);
    div.appendChild(wrap); div.appendChild(btn);
  });
};

const HOME_LAT=36.475,HOME_LON=-81.128;
function calcDistBearing(lat2,lon2){
  const R=3958.8,toRad=d=>d*Math.PI/180,toDeg=r=>r*180/Math.PI;
  const dLat=toRad(lat2-HOME_LAT),dLon=toRad(lon2-HOME_LON);
  const a=Math.sin(dLat/2)**2+Math.cos(toRad(HOME_LAT))*Math.cos(toRad(lat2))*Math.sin(dLon/2)**2;
  const dist=2*R*Math.asin(Math.sqrt(a));
  const y=Math.sin(dLon)*Math.cos(toRad(lat2));
  const x=Math.cos(toRad(HOME_LAT))*Math.sin(toRad(lat2))-Math.sin(toRad(HOME_LAT))*Math.cos(toRad(lat2))*Math.cos(dLon);
  const brg=(Math.round(toDeg(Math.atan2(y,x)))+360)%360;
  const dirs=["N","NE","E","SE","S","SW","W","NW"];
  return {dist:dist.toFixed(1),brg,card:dirs[Math.round(brg/45)%8]};
}

loadStations=async function(){
  const res=await fetch("/api/stations"),stns=await res.json(),tbody=document.getElementById("stnBody");
  stns.forEach(s=>{s._db=(s.lat!=null&&s.lon!=null)?calcDistBearing(s.lat,s.lon):null;});
  stns.sort((a,b)=>(a._db?parseFloat(a._db.dist):9999)-(b._db?parseFloat(b._db.dist):9999));
  tbody.innerHTML="";
  stns.forEach(s=>{
    let wx="";
    if(s.weather_json){try{const w=JSON.parse(s.weather_json);wx=`${w.temperature!=null?'🌡️'+Math.round(w.temperature*9/5+32)+'°F ':''}${w.wind_speed!=null?'💨'+Math.round(w.wind_speed*2.237)+'mph ':''}${w.humidity!=null?'💧'+w.humidity+'%':''}`;}catch(e){}}
    const dbTxt=s._db?`<b>${s._db.dist} mi</b> • ${s._db.brg}° ${s._db.card}`:"-";
    const tr=document.createElement("tr");
    tr.innerHTML=`<td><b>${s.callsign}</b></td><td class="${s.via==='RF'?'via-rf':'via-is'}">${s.via}</td><td>${dbTxt}</td><td>${s.lat?s.lat.toFixed(4)+', '+s.lon.toFixed(4):'-'}</td><td>${wx||'-'}</td><td>${s.comment||''}</td><td>${s.last_heard}</td><td><button class="macro-btn" onclick="msgStation('${s.callsign}')">Chat</button></td>`;
    tbody.appendChild(tr);
    if(map && s.lat && s.lon){
      const html=`<b>${s.callsign}</b> (${s.via})<br>📏 ${dbTxt}<br>${wx?wx+'<br>':''}${s.comment||''}<br><button onclick="msgStation('${s.callsign}')">Message</button>`;
      if(markers[s.callsign]) markers[s.callsign].setLatLng([s.lat,s.lon]).setPopupContent(html);
      else markers[s.callsign]=L.marker([s.lat,s.lon]).addTo(map).bindPopup(html);
    }
  });
  await loadTracks();
};

async function loadBulletins(){
  const r=await fetch("/api/bulletins"),rows=await r.json(),tb=document.getElementById("blnBody");
  if(!tb) return;
  tb.innerHTML="";
  rows.forEach(b=>{
    const tr=document.createElement("tr");
    tr.innerHTML=`<td><b>${b.bln_id}</b></td><td>${b.from_call}</td><td class="${b.via.startsWith('RF')?'via-rf':'via-is'}">${b.via}</td><td>${b.timestamp}</td><td>${b.body}</td>`;
    tb.appendChild(tr);
  });
}

async function sendBulletin(){
  const bln_id=document.getElementById("blnSlot").value;
  const inp=document.getElementById("blnText"),body=inp.value.trim();
  if(!body) return;
  inp.value="";
  await fetch("/api/bulletins",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({bln_id,body})});
  loadBulletins();
}

const _origSwitchTab=switchTab;
switchTab=function(name,btn){
  _origSwitchTab(name,btn);
  if(name==="bulletins") loadBulletins();
};
const _origPoll=pollState;
pollState=async function(){
  await _origPoll();
  if(document.getElementById("view-bulletins")?.classList.contains("active")) loadBulletins();
};
