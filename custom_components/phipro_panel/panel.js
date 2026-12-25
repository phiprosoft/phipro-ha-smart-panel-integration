// Nur für das isolierte TLS-Labor. Kein HA-Konto, keine persistente Sitzung.
const el = id => document.getElementById(id)
const cards = document.querySelector('section')
const nav = document.querySelector('nav')
let token, timer, active, deadline, expiry, retry = 0, selected = null, uncertain = false
let generation = 0
let rendered = null, grant = null

function clearData(){
  rendered = grant = null
  nav.replaceChildren()
  nav.hidden = true
  cards.replaceChildren()
}
function closeSession(){
  generation++
  clearTimeout(timer)
  clearTimeout(expiry)
  active?.abort()
  active = token = selected = null
  retry = 0
  uncertain = false
  clearData()
  el('toolbar').hidden = true
  el('status').className = 'warning'
  el('leave').hidden = true
  el('pairing').hidden = false
  el('status').textContent = 'Getrennt · Stand prüfen. Zum Widerruf den Eintrag in HA entfernen.'
}
async function send(action, body, key = token) {
  const request = active = new AbortController()
  const timeout = setTimeout(()=>request.abort(),3500)
  try {
    const response = await fetch(action,{
      method:'POST',credentials:'omit',cache:'no-store',redirect:'error',
      headers:{'Content-Type':'application/json','X-PhiPro':key},
      body:JSON.stringify(body),signal:request.signal
    })
    if(!response.ok){
      if(request===active) closeSession()
      throw Error()
    }
    const result = await response.json()
    if(request!==active) throw Error()
    return result
  } finally {clearTimeout(timeout)}
}
function disable(){
  clearTimeout(timer)
  for(const button of document.querySelectorAll('nav button,article button')) button.disabled = true
}
function reconnect(){
  if(!token || Date.now() >= deadline) return closeSession()
  clearData()
  clearTimeout(timer)
  el('status').className = 'status offline'
  el('status').textContent = 'Offline · Schalten gesperrt. Neuer Abruf läuft automatisch.'
  timer = setTimeout(()=>refresh(),1000*2**Math.min(retry++,3))
}
async function switchLight(id,state,ticket,version){
  if(generation!==version || !token || Date.now()>=deadline) return
  disable()
  el('status').className = 'status pending'
  el('status').textContent = 'Bestätigung ausstehend …'
  try {
    await send('switch',{ticket,entity:id})
    if(generation===version) await refresh({id,value:state==='on'?'off':'on',until:Date.now()+5000})
  } catch {
    if(generation===version){uncertain=true;reconnect()}
  }
}
function navigation(rows,pending){
  const rooms = new Map()
  for(const row of rows) if(row.area?.id) rooms.set(row.area.id,row.area.name)
  if(!rooms.has(selected)) selected = null
  const scroll = nav.scrollLeft
  nav.replaceChildren()
  nav.hidden = rooms.size===0
  for(const [id,title] of [[null,'Alle Geräte'],...rooms]){
    const button = document.createElement('button')
    button.textContent = title
    button.setAttribute('aria-current',selected===id?'page':'false')
    button.disabled = pending || id===selected
    button.onclick = ()=>{selected=id;refresh()}
    nav.append(button)
  }
  nav.scrollLeft = scroll
}
async function refresh(expected){
  if(!token || Date.now() >= deadline) return closeSession()
  const version = generation
  const focused = document.activeElement?.dataset.entity
  disable()
  try {
    const {rows,ticket} = await send('read',{})
    if(version!==generation) return
    const confirmed = !expected || rows.some(r=>r.entity_id===expected.id && r.fresh && r.state===expected.value)
    if(!confirmed && Date.now()>expected.until){
      uncertain=true
      return reconnect()
    }
    retry = 0
    // Ein neues Einmalticket gehört zum letzten vollständigen, autorisierten Abruf.
    grant = ticket
    const signature = JSON.stringify([selected,confirmed,uncertain,rows.map(r=>
      [r.entity_id,r.state,r.fresh,r.attributes,r.area])])
    if(confirmed && !expected && rendered===signature){
      for(const button of document.querySelectorAll('nav button,article button'))
        button.disabled = button.getAttribute('aria-current')==='page'
      if(focused) for(const button of cards.querySelectorAll('button'))
        if(button.dataset.entity===focused) button.focus({preventScroll:true})
      timer=setTimeout(()=>refresh(),2000)
      return
    }
    navigation(rows,!confirmed)
    const fragment = document.createDocumentFragment()
    for(const row of rows){
      if(selected && selected!==row.area?.id) continue
      const {entity_id:id,attributes:a,state} = row
      const light = id.startsWith('light.')
      const valid = row.fresh && !['unknown','unavailable',''].includes(state)
      const card = document.createElement('article')
      const title = document.createElement('h2')
      const fallback = id.split('.').slice(1).join(' ').replaceAll('_',' ')
      title.textContent = a.friendly_name || fallback.charAt(0).toUpperCase()+fallback.slice(1)
      if(!a.friendly_name) title.title=id
      title.className = 'heading'
      Calm.icon(title,light?'bulb':a.device_class==='temperature'?'climate':'status')
      card.classList.toggle('lit',light && valid && state==='on')
      const value = document.createElement('b')
      value.textContent = !valid ? 'Nicht aktuell' : light ?
        ({on:'An',off:'Aus'}[state] || 'Unbekannt') : state+' '+(a.unit_of_measurement || '')
      const climate = a.device_class==='temperature' && a.unit_of_measurement==='°C'
      card.classList.toggle('climate',climate)
      card.classList.toggle('stale',!valid)
      card.classList.toggle('light',light)
      if(valid && climate && /^-?\d+(\.\d+)?$/.test(state)){
        value.textContent=Number(state).toLocaleString('de-DE',{minimumFractionDigits:1,maximumFractionDigits:6})+' °C'
      }
      card.append(title,value)
      const note = document.createElement('small')
      note.textContent = [row.area?.name, !light || !a.phipro_control ? 'Nur Anzeige' : ''].filter(Boolean).join(' · ')
      if(note.textContent) card.append(note)
      if(valid && light && a.phipro_control===true && ['on','off'].includes(state) && confirmed){
        const button = document.createElement('button')
        button.className = 'primary'
        button.dataset.entity = id
        button.textContent = state==='on'?'Ausschalten':'Einschalten'
        Calm.icon(button,'power')
        button.onclick = ()=>switchLight(id,state,grant,version)
        card.append(button)
      }
      fragment.append(card)
    }
    cards.replaceChildren(fragment)
    rendered = signature
    for(const button of cards.querySelectorAll('button'))
      if(button.dataset.entity===focused) button.focus({preventScroll:true})
    el('status').className = !rows.length || uncertain || !confirmed ? 'status pending':'status'
    el('status').textContent = !confirmed ? 'Bestätigung ausstehend …' :
      uncertain ? 'Stand geladen · Letzter Befehl unbestätigt' :
      rows.length ? 'Verbunden · Nur freigegebene Geräte' : 'Keine Geräte sichtbar · Freigaben in Home Assistant prüfen'
    uncertain = false
    timer = setTimeout(()=>refresh(confirmed?null:expected),confirmed?2000:350)
  } catch {
    if(generation!==version) return
    if(expected) uncertain=true
    reconnect()
  }
}
el('pair').onclick = async ()=>{
  const code = el('code').value
  el('code').value = ''
  if(!code.trim()){el('code').focus();return}
  el('status').className = 'status pending'
  el('status').textContent = 'Kopplung läuft …'
  el('pairing').hidden = true
  const version = ++generation
  try {
    deadline = Date.now()+900000
    const result = await send('pair',{},code)
    if(version!==generation) return
    token = result.token
    expiry = setTimeout(closeSession,Math.max(0,deadline-Date.now()))
    el('toolbar').hidden = false
    el('leave').hidden = false
    await refresh()
  } catch {if(version===generation) closeSession()}
}
el('leave').onclick = async ()=>{
  generation++
  disable()
  active?.abort()
  clearData()
  el('toolbar').hidden = true
  el('status').className = 'warning'
  el('leave').hidden = true
  try {await send('leave',{})} catch {} finally {closeSession()}
}
el('code').onkeydown = event=>{
  if(event.key==='Enter' && !event.repeat) el('pair').click()
}
addEventListener('pagehide',closeSession)
