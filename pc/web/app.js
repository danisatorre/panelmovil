/* Panel Móvil. JavaScript sencillo (ES5) para que funcione en navegadores antiguos. */
(function () {
  'use strict';

  // ------------------------------------------------------------ token
  var token = null;
  (function () {
    var m = /[?&]token=([^&]+)/.exec(location.search);
    if (m) {
      token = decodeURIComponent(m[1]);
      try { localStorage.setItem('panel_token', token); } catch (e) {}
      if (history.replaceState) history.replaceState(null, '', '/');
    } else {
      try { token = localStorage.getItem('panel_token'); } catch (e) {}
    }
  })();

  function $(id) { return document.getElementById(id); }

  // ------------------------------------------------------------ peticiones
  var conectado = null;
  function marcarConexion(ok) {
    if (ok === conectado) return;
    conectado = ok;
    $('conexion').className = 'led ' + (ok ? 'ok' : 'mal');
  }

  function api(metodo, ruta, cuerpo, alTerminar) {
    var x = new XMLHttpRequest();
    x.open(metodo, ruta, true);
    x.timeout = 8000;
    x.setRequestHeader('X-Token', token || '');
    if (cuerpo) x.setRequestHeader('Content-Type', 'application/json');
    x.onreadystatechange = function () {
      if (x.readyState !== 4) return;
      var datos = null;
      try { datos = JSON.parse(x.responseText); } catch (e) {}
      if (x.status === 0) { marcarConexion(false); }
      else { marcarConexion(true); }
      if (x.status === 401) { $('sin-token').className = ''; }
      if (alTerminar) alTerminar(x.status, datos || {});
    };
    x.send(cuerpo ? JSON.stringify(cuerpo) : null);
  }

  // ------------------------------------------------------------ iconos (SVG propios, trazo)
  var ICONOS = {
    discord: '<path d="M8 5.5C6 6 4.8 6.8 4.8 6.8 3.2 9.6 2.6 12.6 2.8 16c1.6 1.4 3.4 2.2 5 2.5l1.1-1.8"/><path d="M16 5.5c2 .5 3.2 1.3 3.2 1.3 1.6 2.8 2.2 5.8 2 9.2-1.6 1.4-3.4 2.2-5 2.5l-1.1-1.8"/><path d="M7.5 16.2c2.8 1.3 6.2 1.3 9 0M8.6 7c2.2-.6 4.6-.6 6.8 0"/><circle cx="9" cy="12.3" r="1.2"/><circle cx="15" cy="12.3" r="1.2"/>',
    navegador: '<circle cx="12" cy="12" r="9.5"/><ellipse cx="12" cy="12" rx="4" ry="9.5"/><path d="M2.5 12h19M4 7h16M4 17h16"/>',
    mando: '<path d="M6.5 7h11a4 4 0 0 1 4 4.2l-.3 4.6a2.7 2.7 0 0 1-4.6 1.8L14.7 16H9.3l-1.9 1.6a2.7 2.7 0 0 1-4.6-1.8l-.3-4.6A4 4 0 0 1 6.5 7z"/><path d="M8 10v4M6 12h4"/><circle cx="15.5" cy="10.8" r=".6"/><circle cx="17.5" cy="12.8" r=".6"/>',
    carpeta: '<path d="M2.5 6.5a2 2 0 0 1 2-2h4.2l2 2.2h8.8a2 2 0 0 1 2 2V17.5a2 2 0 0 1-2 2h-15a2 2 0 0 1-2-2z"/><path d="M2.5 10h19"/>',
    claude: '<path d="M12 2.5v19M2.5 12h19M5.3 5.3l13.4 13.4M18.7 5.3L5.3 18.7"/><circle cx="12" cy="12" r="2.2"/>',
    codigo: '<path d="M8.5 7L3.5 12l5 5M15.5 7l5 5-5 5M13.5 4.5l-3 15"/>',
    terminal: '<rect x="2.5" y="4" width="19" height="16" rx="2.5"/><path d="M6.5 9.5l3 2.5-3 2.5M12 15h5.5"/>',
    camara: '<path d="M3 8.5a2 2 0 0 1 2-2h2.5L9.3 4h5.4l1.8 2.5H19a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><circle cx="12" cy="13" r="3.8"/>',
    micro: '<rect x="9" y="2.5" width="6" height="11.5" rx="3"/><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5v4M8.5 21.5h7"/>',
    auriculares: '<path d="M3.5 17v-4.5a8.5 8.5 0 0 1 17 0V17"/><rect x="2.5" y="13.5" width="5" height="7" rx="1.8"/><rect x="16.5" y="13.5" width="5" height="7" rx="1.8"/>',
    pantalla: '<rect x="2.5" y="3.5" width="19" height="13" rx="2"/><path d="M8 20.5h8M12 16.5v4M12 13V7.5M9.3 10L12 7.3l2.7 2.7"/>',
    apagar: '<path d="M12 2.8v8.4"/><path d="M6.4 6.1a8 8 0 1 0 11.2 0"/>',
    musica: '<path d="M9 18V5.5l11-2V16"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="17.5" cy="16" r="2.5"/>',
    volumen: '<path d="M4 9.5h3.5L12.5 5v14l-5-4.5H4z"/><path d="M16 9a4 4 0 0 1 0 6M18.5 6.5a7.5 7.5 0 0 1 0 11"/>',
    play: '<path d="M7 4.5v15l12.5-7.5z"/>',
    web: '<circle cx="12" cy="12" r="9.5"/><path d="M2.5 12h19M12 2.5c2.6 2.6 3.8 6 3.8 9.5s-1.2 6.9-3.8 9.5c-2.6-2.6-3.8-6-3.8-9.5S9.4 5.1 12 2.5z"/>',
    estrella: '<path d="M12 3l2.8 5.8 6.2.9-4.5 4.4 1.1 6.2L12 17.4l-5.6 2.9 1.1-6.2L3 9.7l6.2-.9z"/>',
    lapiz: '<path d="M4 20h4L19.5 8.5a2.8 2.8 0 0 0-4-4L4 16z"/><path d="M13.5 6.5l4 4M14 20h6"/>',
    lupa: '<circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5L21 21"/>',
    paquete: '<path d="M12 2.8l8.5 4.6v9.2L12 21.2l-8.5-4.6V7.4z"/><path d="M3.5 7.4L12 12l8.5-4.6M12 12v9.2M7.8 5.1l8.4 4.6"/>',
    avion: '<path d="M21.5 2.5L10.5 13.5"/><path d="M21.5 2.5l-7 19-4-8-8-4z"/>',
    docker: '<rect x="3" y="11" width="4" height="3.5"/><rect x="7.5" y="11" width="4" height="3.5"/><rect x="12" y="11" width="4" height="3.5"/><rect x="7.5" y="7" width="4" height="3.5"/><rect x="12" y="7" width="4" height="3.5"/><path d="M2.5 14.5h17c1.5 0 2.3-1.3 2.5-2.5-1-.6-2.3-.5-3 0-.3-1.3-1-2-2-2.5M2.5 14.5c.5 3.5 3.5 6 8 6 5 0 8.2-2.5 9-6"/>',
    reiniciar: '<path d="M20 11a8 8 0 1 0-2.3 5.7"/><path d="M20 4.5V11h-6.5"/>',
    parar: '<rect x="6" y="6" width="12" height="12" rx="1.5"/>',
    lista: '<path d="M8 6h13M8 12h13M8 18h13M3.5 6h.01M3.5 12h.01M3.5 18h.01"/>',
    github: '<path d="M9 19c-4.5 1.5-4.5-2.5-6.5-3M15 21.5v-3.5c0-1 .1-1.4-.5-2 2.8-.3 5.5-1.4 5.5-6a4.6 4.6 0 0 0-1.3-3.2 4.2 4.2 0 0 0-.1-3.2s-1-.3-3.4 1.3a11.6 11.6 0 0 0-6.2 0C6.6 3.3 5.6 3.6 5.6 3.6a4.2 4.2 0 0 0-.1 3.2A4.6 4.6 0 0 0 4.2 10c0 4.6 2.7 5.7 5.5 6-.6.6-.6 1.2-.5 2v3.5"/>',
    git: '<circle cx="6" cy="5.5" r="2.5"/><circle cx="6" cy="18.5" r="2.5"/><circle cx="18" cy="8" r="2.5"/><path d="M6 8v8M18 10.5c0 4-6 3-11 6"/>'
  };
  function svg(nombre) {
    return '<svg viewBox="0 0 24 24">' + (ICONOS[nombre] || ICONOS.estrella) + '</svg>';
  }

  // ------------------------------------------------------------ páginas y deslizamiento
  var TITULOS = ['Botonera', 'PC'];
  var ULTIMA = TITULOS.length - 1;
  var P_PC = 1;
  var pagina = 0;
  var tira = $('tira');
  var visor = $('visor');
  var arrastre = null;
  var ultimoArrastre = 0;

  function mover(px, animar) {
    tira.className = animar ? 'animando' : '';
    var t = 'translate3d(' + px + 'px,0,0)';
    tira.style.webkitTransform = t;
    tira.style.transform = t;
  }

  function irA(n) {
    pagina = Math.max(0, Math.min(ULTIMA, n));
    mover(-pagina * visor.offsetWidth, true);
    var puntos = $('puntos').children;
    for (var i = 0; i < puntos.length; i++) puntos[i].className = 'punto' + (i === pagina ? ' activo' : '');
    $('titulo').innerHTML = TITULOS[pagina];
    try { localStorage.setItem('panel_pagina', String(pagina)); } catch (e) {}
    if (pagina === P_PC) { redibujarGraficas(); }
  }

  visor.addEventListener('touchstart', function (e) {
    var t = e.touches[0];
    arrastre = { x: t.clientX, y: t.clientY, t: Date.now(), dx: 0, horizontal: null };
  }, { passive: true });

  visor.addEventListener('touchmove', function (e) {
    if (!arrastre) return;
    var t = e.touches[0];
    var dx = t.clientX - arrastre.x, dy = t.clientY - arrastre.y;
    if (arrastre.horizontal === null && (Math.abs(dx) > 10 || Math.abs(dy) > 10)) {
      arrastre.horizontal = Math.abs(dx) > Math.abs(dy);
    }
    if (arrastre.horizontal) {
      arrastre.dx = dx;
      var base = -pagina * visor.offsetWidth;
      // resistencia en los extremos
      if ((pagina === 0 && dx > 0) || (pagina === ULTIMA && dx < 0)) dx = dx / 3;
      mover(base + dx, false);
    }
  }, { passive: true });

  visor.addEventListener('touchend', function () {
    if (!arrastre) return;
    if (arrastre.horizontal) {
      ultimoArrastre = Date.now();
      var dx = arrastre.dx, rapido = Math.abs(dx) / Math.max(1, Date.now() - arrastre.t) > 0.4;
      if ((dx < -visor.offsetWidth * 0.2 || (rapido && dx < -30))) irA(pagina + 1);
      else if ((dx > visor.offsetWidth * 0.2 || (rapido && dx > 30))) irA(pagina - 1);
      else irA(pagina);
    }
    arrastre = null;
  });

  // flechas del teclado (útil para probar en el PC)
  document.addEventListener('keydown', function (e) {
    if (e.keyCode === 37) irA(pagina - 1);
    if (e.keyCode === 39) irA(pagina + 1);
  });
  window.addEventListener('resize', function () { irA(pagina); redibujarGraficas(); });

  // ------------------------------------------------------------ avisos y confirmación
  var temporizadorAviso = null;
  function aviso(texto, accion, alPulsar, duracion) {
    $('aviso-texto').innerHTML = texto;
    var b = $('aviso-accion');
    if (accion) {
      b.innerHTML = accion;
      b.className = '';
      b.onclick = function () { ocultarAviso(); alPulsar(); };
    } else {
      b.className = 'oculto';
    }
    $('aviso').className = '';
    clearTimeout(temporizadorAviso);
    temporizadorAviso = setTimeout(ocultarAviso, duracion || 3500);
  }
  function ocultarAviso() { $('aviso').className = 'oculto'; }

  function confirmar(texto, siSi) {
    $('modal-texto').innerHTML = texto;
    $('modal').className = '';
    $('modal-si').onclick = function () { $('modal').className = 'oculto'; siSi(); };
    $('modal-no').onclick = function () { $('modal').className = 'oculto'; };
  }

  function escapar(s) {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  // ------------------------------------------------------------ botonera
  var botones = [];

  function cargarBotones() {
    api('GET', '/api/botones', null, function (st, d) {
      if (st !== 200) { setTimeout(cargarBotones, 3000); return; }
      botones = d.botones || [];
      modoNoche = d.modo_noche || {};
      pintarBotones(d.columnas || 4);
    });
  }

  function pintarBotones(columnas) {
    var filas = Math.ceil(botones.length / columnas) || 1;
    var html = '';
    for (var i = 0; i < botones.length; i++) {
      var b = botones[i];
      html += '<div class="boton" data-n="' + i + '" style="width:' + (100 / columnas) + '%;height:' + (100 / filas) + '%">' +
        '<div class="cara" style="background:' + escapar(b.color) + '">' + svg(b.icono) +
        '<div class="texto">' + escapar(b.texto) + '</div>' +
        (b.confirmar ? '<span class="peligro"></span>' : '') + '</div></div>';
    }
    var rej = $('rejilla');
    rej.innerHTML = html;
    for (var j = 0; j < rej.children.length; j++) prepararBoton(rej.children[j]);
  }

  function prepararBoton(nodo) {
    var n = parseInt(nodo.getAttribute('data-n'), 10);
    nodo.addEventListener('touchstart', function () { nodo.className = 'boton pulsado'; }, { passive: true });
    nodo.addEventListener('touchend', function () { setTimeout(function () { nodo.className = 'boton'; }, 120); });
    nodo.addEventListener('click', function () {
      if (Date.now() - ultimoArrastre < 400) return; // era un deslizamiento
      var b = botones[n];
      if (b.confirmar) confirmar(escapar(b.confirmar), function () { pulsar(n, nodo, true); });
      else pulsar(n, nodo, false);
    });
  }

  function pulsar(n, nodo, confirmado) {
    var b = botones[n];
    api('POST', '/api/boton/' + n, { confirmado: confirmado }, function (st, d) {
      var ok = st === 200 && d.ok;
      nodo.className = 'boton ' + (ok ? 'exito' : 'error');
      setTimeout(function () { nodo.className = 'boton'; }, 700);
      if (!ok) { aviso(escapar(d.error || 'No se pudo conectar con el PC'), null, null, 5000); return; }
      if (d.mensaje && d.mensaje !== 'OK') aviso(escapar(d.mensaje), null, null, 5000);
      if (b.deshacer) {
        aviso(escapar(b.texto) + ' en marcha', 'Deshacer', function () {
          api('POST', '/api/boton/' + n, { deshacer: true }, function (st2) {
            aviso(st2 === 200 ? 'Cancelado' : 'No se pudo deshacer');
          });
        }, 28000);
      }
    });
  }

  // ------------------------------------------------------------ gráficas
  var HISTORIAL = 60;
  var hist = { cpu: [], cpuT: [], gpu: [], gpuT: [] };
  function anotar(lista, v) { lista.push(v === null || v === undefined ? null : v); if (lista.length > HISTORIAL) lista.shift(); }

  function dibujar(id, series) {
    var c = $(id);
    if (!c || pagina !== P_PC) return;
    var r = window.devicePixelRatio || 1;
    var w = c.offsetWidth, h = c.offsetHeight;
    if (c.width !== Math.round(w * r)) { c.width = Math.round(w * r); c.height = Math.round(h * r); }
    var ctx = c.getContext('2d');
    ctx.setTransform(r, 0, 0, r, 0, 0);
    ctx.clearRect(0, 0, w, h);
    for (var s = 0; s < series.length; s++) {
      var datos = series[s].datos, color = series[s].color;
      ctx.beginPath();
      var empezado = false;
      for (var i = 0; i < datos.length; i++) {
        if (datos[i] === null) { empezado = false; continue; }
        var x = w - (datos.length - 1 - i) * (w / (HISTORIAL - 1));
        var y = h - 2 - Math.min(100, Math.max(0, datos[i])) / 100 * (h - 4);
        if (!empezado) { ctx.moveTo(x, y); empezado = true; } else { ctx.lineTo(x, y); }
      }
      ctx.strokeStyle = color; ctx.lineWidth = 2; ctx.stroke();
      if (series[s].relleno) {
        ctx.lineTo(w, h); ctx.lineTo(w - (datos.length - 1) * (w / (HISTORIAL - 1)), h); ctx.closePath();
        ctx.fillStyle = series[s].relleno; ctx.fill();
      }
    }
  }
  function redibujarGraficas() {
    dibujar('g-cpu', [{ datos: hist.cpu, color: '#3d8bfd', relleno: 'rgba(61,139,253,.15)' }, { datos: hist.cpuT, color: '#f39c12' }]);
    dibujar('g-gpu', [{ datos: hist.gpu, color: '#2ecc71', relleno: 'rgba(46,204,113,.15)' }, { datos: hist.gpuT, color: '#f39c12' }]);
  }

  // ------------------------------------------------------------ hardware del PC
  function num(v, dec) { return (v === null || v === undefined) ? '--' : Number(v).toFixed(dec || 0); }
  function claseTemp(t, aviso1, aviso2) { return t === null || t === undefined ? '' : t >= aviso2 ? 'rojo' : t >= aviso1 ? 'amarillo' : 'verde'; }
  function porcentajeBarra(id, pct) {
    var el = $(id);
    el.style.width = Math.max(0, Math.min(100, pct || 0)) + '%';
    el.style.background = pct >= 90 ? '#e74c3c' : pct >= 75 ? '#f1c40f' : '#3d8bfd';
  }
  function texto(id, t, clase) { var el = $(id); el.innerHTML = t; if (clase !== undefined) el.className = el.className.replace(/ ?(verde|amarillo|rojo|gris)/g, '') + (clase ? ' ' + clase : ''); }

  function pedirHardware() {
    api('GET', '/api/hardware', null, function (st, d) {
      if (st !== 200) return;
      var cpu = d.cpu || {}, gpu = d.gpu || {}, ram = d.ram || {};
      anotar(hist.cpu, cpu.uso); anotar(hist.cpuT, cpu.temp);
      anotar(hist.gpu, gpu.uso); anotar(hist.gpuT, gpu.temp);
      texto('cpu-nombre', escapar(cpu.nombre || ''));
      texto('cpu-uso', num(cpu.uso) + '%');
      texto('cpu-temp', num(cpu.temp) + '°', claseTemp(cpu.temp, 70, 85));
      texto('gpu-nombre', escapar((gpu.nombre || '').replace('NVIDIA GeForce ', '')));
      texto('gpu-uso', num(gpu.uso) + '%');
      texto('gpu-temp', num(gpu.temp) + '°', claseTemp(gpu.temp, 72, 83));
      texto('ram-txt', num(ram.usada, 1) + ' / ' + num(ram.total, 1) + ' GB');
      porcentajeBarra('ram-barra', ram.uso !== null && ram.uso !== undefined ? ram.uso : (ram.total ? ram.usada / ram.total * 100 : 0));
      var vu = gpu.vram_usada, vt = gpu.vram_total;
      texto('vram-txt', vu !== null && vu !== undefined ? num(vu / 1024, 1) + ' / ' + num(vt / 1024, 1) + ' GB' : '--');
      porcentajeBarra('vram-barra', vt ? vu / vt * 100 : 0);
      texto('potencia-txt', num(cpu.potencia) + ' W / ' + num(gpu.potencia) + ' W');
      var f = d.ventiladores || [], html = '';
      for (var i = 0; i < f.length && i < 10; i++) {
        var v = f[i].rpm !== undefined ? num(f[i].rpm) + ' rpm' : num(f[i].pct) + ' %';
        html += '<div class="item"><span>' + escapar(f[i].nombre) + '</span><span>' + v + '</span></div>';
      }
      $('fans').innerHTML = html || '<div class="etq">Sin datos (abre LibreHardwareMonitor como administrador)</div>';
      texto('fps', d.fps ? num(d.fps) : '--', d.fps ? (d.fps < 30 ? 'rojo' : d.fps < 60 ? 'amarillo' : 'verde') : '');
      texto('fps-app', d.fps_error ? '<span class="amarillo">' + escapar(d.fps_error) + '</span>' :
        d.fps_app ? escapar(d.fps_app.replace(/\.exe$/i, '')) : 'Sin juego en primer plano');
      texto('fuente-hw', 'Fuente: ' + escapar(d.fuente || ''));
      redibujarGraficas();
    });
  }

  // ------------------------------------------------------------ reloj, modo noche y anti quemado
  var modoNoche = {};
  var nocheHastaToque = 0;
  function minutos(hhmm) { var p = String(hhmm || '0:0').split(':'); return parseInt(p[0], 10) * 60 + parseInt(p[1] || 0, 10); }
  function esDeNoche(ahora) {
    if (!modoNoche.activado) return false;
    var m = ahora.getHours() * 60 + ahora.getMinutes(), a = minutos(modoNoche.desde), b = minutos(modoNoche.hasta);
    return a < b ? (m >= a && m < b) : (m >= a || m < b);
  }
  $('noche').addEventListener('click', function () { nocheHastaToque = Date.now() + 2 * 60 * 1000; $('noche').className = 'oculto'; });

  function tic() {
    var a = new Date();
    $('reloj').innerHTML = (a.getHours() < 10 ? '0' : '') + a.getHours() + ':' + (a.getMinutes() < 10 ? '0' : '') + a.getMinutes();
    $('noche').className = esDeNoche(a) && Date.now() > nocheHastaToque ? '' : 'oculto';
  }

  // Muchos móviles tienen pantalla AMOLED: movemos todo 1-3 px cada pocos minutos para evitar marcas
  function desplazarPixeles() {
    var x = Math.round(Math.random() * 6 - 3), y = Math.round(Math.random() * 4 - 2);
    $('app').style.webkitTransform = 'translate(' + x + 'px,' + y + 'px)';
    $('app').style.transform = 'translate(' + x + 'px,' + y + 'px)';
  }

  // ------------------------------------------------------------ arranque
  if (!token) { $('sin-token').className = ''; return; }

  var guardada = 0;
  try { guardada = parseInt(localStorage.getItem('panel_pagina') || '0', 10) || 0; } catch (e) {}
  irA(guardada);
  cargarBotones();
  pedirHardware();
  tic();
  setInterval(tic, 15000);
  setInterval(desplazarPixeles, 3 * 60 * 1000);
  setInterval(function () { if (!document.hidden) pedirHardware(); }, 2000);
  // si se pierde la conexión con el PC, reintenta cargar la botonera
  setInterval(function () { if (!botones.length) cargarBotones(); }, 5000);

  // Service worker: solo funciona en localhost/HTTPS (necesario para "Instalar app")
  if ('serviceWorker' in navigator && (location.hostname === 'localhost' || location.protocol === 'https:')) {
    navigator.serviceWorker.register('/sw.js').catch(function () {});
  }
})();
