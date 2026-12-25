  const ICONS = {
    home: '<path d="M3 10.5L12 3l9 7.5"/><path d="M5.5 9.5V20h13V9.5"/><path d="M9.5 20v-5.5h5V20"/>',
    energy: '<path d="M13 2L4.5 13H12l-1 9 8.5-11H12l1-9z"/>',
    sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2.5 12h2M19.5 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    moon: '<path d="M20.5 14.5A8.5 8.5 0 0 1 9.5 3.5a8.5 8.5 0 1 0 11 11z"/>',
    rooms: '<rect x="3" y="3" width="8" height="8" rx="2"/><rect x="13" y="3" width="8" height="5" rx="2"/><rect x="13" y="10" width="8" height="11" rx="2"/><rect x="3" y="13" width="8" height="8" rx="2"/>',
    climate: '<path d="M14 14.5V4.5a2 2 0 1 0-4 0v10a4 4 0 1 0 4 0z"/><path d="M12 10v6"/>',
    status: '<path d="M12 3l7.5 3v6c0 4.8-3.2 8.2-7.5 9.5C7.7 20.2 4.5 16.8 4.5 12V6L12 3z"/><path d="M9 12l2 2 4-4"/>',
    shield: '<path d="M12 3l7.5 3v6c0 4.8-3.2 8.2-7.5 9.5C7.7 20.2 4.5 16.8 4.5 12V6L12 3z"/>',
    lock: '<rect x="5" y="11" width="14" height="10" rx="2.5"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
    unlock: '<rect x="5" y="11" width="14" height="10" rx="2.5"/><path d="M8 11V8a4 4 0 0 1 7.6-1.7"/>',
    bulb: '<path d="M9 18h6M10 21h4M12 3a6.5 6.5 0 0 0-4 11.6c.7.6 1 1.4 1 2.2V17h6v-.2c0-.8.3-1.6 1-2.2A6.5 6.5 0 0 0 12 3z"/>',
    shade: '<rect x="3" y="3" width="18" height="18" rx="2.5"/><path d="M3 8h18M3 12h18M3 16h18"/>',
    car: '<path d="M5 15l2-5.5A2 2 0 0 1 8.9 8h6.2a2 2 0 0 1 1.9 1.5L19 15v4a1 1 0 0 1-1 1h-1a1 1 0 0 1-1-1v-1H8v1a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1v-4z"/><circle cx="7.8" cy="14.5" r="1"/><circle cx="16.2" cy="14.5" r="1"/>',
    battery: '<rect x="3" y="7" width="16" height="10" rx="2"/><path d="M21 10.5v3"/><path d="M7 10v4M11 10v4"/>',
    window: '<rect x="4" y="4" width="16" height="16" rx="2"/><path d="M12 4v16M4 12h16"/>',
    door: '<path d="M6 21V5a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v16"/><path d="M3 21h18"/><circle cx="14.5" cy="12" r="0.8"/>',
    wind: '<path d="M3 9h10.5a2.5 2.5 0 1 0-2.5-2.5"/><path d="M3 13h14.5a2.5 2.5 0 1 1-2.5 2.5"/><path d="M3 17h7"/>',
    wifi: '<path d="M5 12.5a10 10 0 0 1 14 0"/><path d="M8.5 16a5 5 0 0 1 7 0"/><circle cx="12" cy="19.5" r="0.8"/>',
    settings: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.6 1.6 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.6 1.6 0 0 0-1.8-.3 1.6 1.6 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.6 1.6 0 0 0-1-1.5 1.6 1.6 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.6 1.6 0 0 0 .3-1.8 1.6 1.6 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.6 1.6 0 0 0 1.5-1 1.6 1.6 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.6 1.6 0 0 0 1.8.3h.1a1.6 1.6 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.6 1.6 0 0 0 1 1.5 1.6 1.6 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.6 1.6 0 0 0-.3 1.8v.1a1.6 1.6 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.6 1.6 0 0 0-1.5 1z"/>',
    sliders: '<path d="M4 7h10M18 7h2M4 12h4M12 12h8M4 17h12M20 17h0"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="12" r="2"/><circle cx="18" cy="17" r="2"/>',
    edit: '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/>',
    expand: '<path d="M15 3h6v6M9 21H3v-6M21 3l-7 7M3 21l7-7"/>',
    arrowUpRight: '<path d="M7 17L17 7M9 7h8v8"/>',
    sidebar: '<rect x="3" y="4" width="18" height="16" rx="2.5"/><path d="M9 4v16"/>',
    chevronRight: '<path d="M9 18l6-6-6-6"/>',
    chevronLeft: '<path d="M15 18l-6-6 6-6"/>',
    chevronDown: '<path d="M6 9l6 6 6-6"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    undo: '<path d="M9 14L4 9l5-5"/><path d="M4 9h11a5 5 0 0 1 0 10h-2"/>',
    redo: '<path d="M15 14l5-5-5-5"/><path d="M20 9H9a5 5 0 0 0 0 10h2"/>',
    more: '<circle cx="5" cy="12" r="1.5"/><circle cx="12" cy="12" r="1.5"/><circle cx="19" cy="12" r="1.5"/>',
    close: '<path d="M18 6L6 18M6 6l12 12"/>',
    check: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    alert: '<path d="M10.3 3.9L2.5 17.5a2 2 0 0 0 1.7 3h15.6a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><path d="M12 9v4M12 17h.01"/>',
    eye: '<path d="M2 12s3.8-6.5 10-6.5S22 12 22 12s-3.8 6.5-10 6.5S2 12 2 12z"/><circle cx="12" cy="12" r="2.8"/>',
    palette: '<path d="M12 3a9 9 0 1 0 0 18h1.5a2 2 0 0 0 0-4H12a2 2 0 0 1 0-4h4.5a4.5 4.5 0 0 0 0-9H12z"/>',
    sparkles: '<path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3z"/>',
    copy: '<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h10"/>',
    trash: '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/>',
    download: '<path d="M12 3v12M7 10l5 5 5-5M4 19h16"/>',
    layers: '<path d="M12 3l9 5-9 5-9-5 9-5z"/><path d="M3 13l9 5 9-5"/>',
    plug: '<path d="M9 7V3M15 7V3M7 7h10v4a5 5 0 0 1-10 0V7zM12 16v5"/>',
    up: '<path d="M6 15l6-6 6 6"/>',
    down: '<path d="M6 9l6 6 6-6"/>',
    stop: '<rect x="7" y="7" width="10" height="10" rx="1.5"/>',
    flame: '<path d="M12 3s5 4.5 5 10a5 5 0 0 1-10 0c0-2.3 1.4-4.5 2.5-5.8-.2 1.8.8 2.8 2 2.8 1.2 0 1.8-1 1.8-2.4C13.3 6.2 12.6 4.4 12 3z"/>',
    coffee: '<path d="M4 8h12v6a5 5 0 0 1-5 5H9a5 5 0 0 1-5-5V8z"/><path d="M16 10h2a2.5 2.5 0 0 1 0 5h-2"/>',
    sunset: '<path d="M12 5v2M5.6 8.6l1.4 1.4M18.4 8.6L17 10M3 17h18M7 17a5 5 0 0 1 10 0"/>',
    grid: '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
    info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/>'
  };
  const phiMarkSvg = (size = 19) =>
    `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 11L12 4l8 7"/><path d="M6.5 10.5V19h11v-8.5"/><circle cx="12" cy="14" r="1.7" fill="currentColor" stroke="none"/></svg>`;

// PhiPro Web
const Calm = (()=>{
  const icons = {
    ...ICONS,
    sofa:'<path d="M5 11V8a3 3 0 0 1 3-3h8a3 3 0 0 1 3 3v3M5 19v2m14-2v2M5 15h14v-2a2 2 0 0 1 4 0v4a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2v-4a2 2 0 0 1 4 0z"/>',
    desk:'<rect x="3" y="4" width="18" height="13" rx="2"/><path d="M12 17v4M8 21h8"/>',
    star:'<path d="m12 3 3 6 6.5 1-4.7 4.5 1.1 6.5-5.9-3-5.9 3 1.1-6.5L2.5 10 9 9z"/>',
    power:'<path d="M12 2v10M6.5 5.5a9 9 0 1 0 11 0"/>'
  }
  function glyph(name){
    const node=document.createElement('span')
    node.className = 'glyph'
    node.setAttribute('aria-hidden','true')
    node.innerHTML = name==='brand'?phiMarkSvg(22):'<svg viewBox="0 0 24 24">'+(icons[name]||icons.info)+'</svg>'
    return node
  }
  function icon(node,name){
    if(node.dataset.drawn===name && node.firstElementChild?.classList.contains('glyph')) return
    node.querySelector(':scope > .glyph')?.remove()
    node.prepend(glyph(name))
    node.dataset.drawn=name
  }
  const system=matchMedia('(prefers-color-scheme: dark)')
  const limited=navigator.deviceMemory<=2 || navigator.hardwareConcurrency<=2
  const root=document.documentElement
  function apply(){
    const mode=localStorage.getItem('phi-mode')||'auto'
    const night=mode==='dark'||(mode==='auto'&&system.matches)
    root.dataset.theme=night?'dark':'light'
    root.dataset.low=String(limited||localStorage.getItem('phi-calm')==='yes')
    const toggle=document.querySelector('#theme')
    if(toggle){
      icon(toggle,night?'sun':'moon')
      toggle.title=toggle.ariaLabel=night?'Tagmodus':'Nachtmodus'
    }
    const picker=document.querySelector('#mode')
    if(picker) picker.value=mode
    const motion=document.querySelector('#motion')
    if(motion){motion.checked=root.dataset.low==='true';motion.disabled=limited}
    dispatchEvent(new Event('phi-theme'))
  }
  function choose(mode){localStorage.setItem('phi-mode',mode);apply()}
  for(const node of document.querySelectorAll('[data-icon]')) icon(node,node.dataset.icon)
  document.querySelector('#theme')?.addEventListener('click',()=>choose(root.dataset.theme==='dark'?'light':'dark'))
  document.querySelector('#mode')?.addEventListener('change',e=>choose(e.target.value))
  document.querySelector('#motion')?.addEventListener('change',e=>{
    localStorage.setItem('phi-calm',e.target.checked?'yes':'no'); apply()
  })
  system.addEventListener('change',apply)
  apply()
  const clock=document.querySelector('time')
  if(clock){
    const tick=()=>{clock.textContent=new Date().toLocaleTimeString('de-DE',{hour:'2-digit',minute:'2-digit'})}
    tick();setInterval(tick,15000)
  }
  for(const button of document.querySelectorAll('[data-open]')){
    button.onclick=()=>document.getElementById(button.dataset.open).showModal()
  }
  for(const button of document.querySelectorAll('[data-close]')) button.onclick=()=>button.closest('dialog').close()
  return {glyph,icon}
})()
