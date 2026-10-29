// Карта господарства (план «стиль A», К2): супутникова підкладка Esri через
// кеш програми (`/плитка/супутник/…`), контури полів з `/api/контури-господарства`
// і точка місця господарства. Поле без контуру на карту не ставиться — це
// сказано підписом, а не промовчано.
'use strict';

const _КОНТУРИ = {};

function контури_господарства(ключ) {
  if (!_КОНТУРИ[ключ]) {
    _КОНТУРИ[ключ] = fetch('/api/' + encodeURIComponent('контури-господарства') + '?господарство='
      + encodeURIComponent(ключ)).then(в => в.json()).catch(() => ({поля: [], без_контуру: null}));
  }
  return _КОНТУРИ[ключ];
}

// місце: елемент; опції: {господарство, місце:{lat,lon}, вибране, на_поле(ключ), клік(latlng), без_контурів}
function карта_господарства(місце, опції) {
  if (typeof L === 'undefined') {
    місце.innerHTML = '<div class="карта-збій">карта не завантажилась</div>';
    return null;
  }
  місце.innerHTML = '';
  const карта = L.map(місце, {zoomControl: false, attributionControl: true, scrollWheelZoom: true});
  L.control.zoom({position: 'topright'}).addTo(карта);
  L.tileLayer('/плитка/супутник/{z}/{x}/{y}.png', {maxZoom: 19, attribution: '© Esri, Maxar, Earthstar Geographics'})
    .addTo(карта);
  L.control.scale({imperial: false, position: 'bottomleft'}).addTo(карта);
  карта.setView([49.0, 31.4], 6);  // Україна, доки не відомо більше
  const стан = {карта, шар: null, точка: null};
  if (опції.місце && опції.місце.lat != null) {
    стан.точка = поставити_точку(стан, [опції.місце.lat, опції.місце.lon], опції.підпис_точки || 'Місце господарства');
    карта.setView([опції.місце.lat, опції.місце.lon], 12);
  }
  if (опції.клік) карта.on('click', е => опції.клік(е.latlng, стан));
  if (опції.господарство && !опції.без_контурів) {
    контури_господарства(опції.господарство).then(д => {
      // Група компаній (ГС-16): `лише_ключі` — поля вибраного товариства; решта контурів не малюється.
      if (д && опції.лише_ключі) {
        const свої = (д.поля || []).filter(п => опції.лише_ключі.has(п.ключ));
        д = Object.assign({}, д, {поля: свої, без_контуру: опції.лише_ключі.size - свої.length});
      }
      const поля = (д && д.поля) || [];
      if (поля.length) {
        стан.за_ключем = {};
        стан.шар = L.geoJSON({type: 'FeatureCollection', features: поля.map(п => ({type: 'Feature',
          properties: {ключ: п.ключ, назва: п.назва, площа_га: п.площа_га}, geometry: п.геометрія}))}, {
          // Поля господарства бувають розкидані на десятки кілометрів: заливка
          // має бути видна й на такому масштабі, а не лише тонка межа.
          style: ф => ({color: ф.properties.ключ === опції.вибране ? '#9ff0dd' : '#ffffff', weight: ф.properties.ключ === опції.вибране ? 3 : 1.5,
            fillColor: ф.properties.ключ === опції.вибране ? '#087f7b' : '#2bc4a8', fillOpacity: ф.properties.ключ === опції.вибране ? .6 : .45}),
          onEachFeature: (ф, шар) => {
            стан.за_ключем[ф.properties.ключ] = шар;
            шар.bindTooltip(ф.properties.назва + (ф.properties.площа_га ? ' · ' + ф.properties.площа_га + ' га' : ''), {sticky: true});
            if (опції.на_поле) шар.on('click', () => опції.на_поле(ф.properties.ключ));
          },
        }).addTo(карта);
        if (!опції.не_вписувати) карта.fitBounds(стан.шар.getBounds(), {padding: [24, 24]});
        if (опції.підписи) {
          // Підписи полів — лише зблизька: на масштабі господарства вони злипаються.
          стан.мітки = L.layerGroup(поля.map(п => L.marker(L.geoJSON(п.геометрія).getBounds().getCenter(), {interactive: false,
            icon: L.divIcon({className: 'карта-мітка', html: '<span>' + String(п.назва).split(' · ')[0].replace(/</g, '&lt;') + '</span>', iconSize: null})})));
          const мітки = () => { if (карта.getZoom() >= 14) стан.мітки.addTo(карта); else стан.мітки.remove(); };
          карта.on('zoomend', мітки);
          мітки();
        }
      }
      if (опції.підпис) опції.підпис(д);
    });
  }
  setTimeout(() => карта.invalidateSize(), 60);
  // Розмір контейнера змінюється й після першого малювання — згорнули чи розгорнули ліві панелі (A07):
  // карта перераховує свій розмір, центр і вибір лишаються. Без довгих таймерів.
  if (typeof ResizeObserver === 'function') {
    const спостерігач = new ResizeObserver(() => { if (document.body.contains(місце)) карта.invalidateSize({pan: false});
                                                  else спостерігач.disconnect(); });
    спостерігач.observe(місце);
  }
  return стан;
}

function поставити_точку(стан, latlng, підпис) {
  if (стан.точка) стан.карта.removeLayer(стан.точка);
  стан.точка = L.circleMarker(latlng, {radius: 9, color: '#ffffff', weight: 3, fillColor: '#087f7b', fillOpacity: 1})
    .addTo(стан.карта);
  if (підпис) стан.точка.bindTooltip(підпис, {permanent: true, direction: 'right', offset: [12, 0], className: 'карта-підпис'});
  return стан.точка;
}

// Вибір поля на карті ззовні (рядок таблиці → контур): підсвітити й наблизити.
function вибрати_на_карті(стан, ключ, наблизити) {
  if (!стан || !стан.за_ключем) return false;
  Object.entries(стан.за_ключем).forEach(([к, шар]) => шар.setStyle(к === ключ
    ? {color: '#9ff0dd', weight: 3, fillColor: '#087f7b', fillOpacity: .6} : {color: '#ffffff', weight: 1.5, fillColor: '#2bc4a8', fillOpacity: .45}));
  const шар = стан.за_ключем[ключ];
  if (!шар) return false;
  шар.bringToFront();
  if (наблизити) стан.карта.fitBounds(шар.getBounds(), {padding: [60, 60], maxZoom: 15});
  return true;
}

// Малювання контуру поля (К3): клік — вершина, подвійний клік або «Завершити» —
// замкнути полігон. Повертає {завершити, назад, скасувати}; готово(geojson) кличеться
// з геометрією в градусах. Карта не прокручується подвійним кліком, доки малюємо.
function малювати_контур(стан, готово, зміна) {
  const карта = стан.карта, точки = [];
  const лінія = L.polyline([], {color: '#ffd166', weight: 3, dashArray: '6 6'}).addTo(карта);
  const вершини = L.layerGroup().addTo(карта);
  карта.doubleClickZoom.disable();
  карта.getContainer().style.cursor = 'crosshair';
  const оновити = () => {
    лінія.setLatLngs(точки.length > 2 ? точки.concat([точки[0]]) : точки);
    вершини.clearLayers();
    точки.forEach(т => L.circleMarker(т, {radius: 4, color: '#fff', weight: 2, fillColor: '#ffd166', fillOpacity: 1}).addTo(вершини));
    if (зміна) зміна(точки.length);
  };
  const клік = е => { точки.push(е.latlng); оновити(); };
  const прибрати = () => {
    карта.off('click', клік); карта.off('dblclick', подвійний);
    карта.removeLayer(лінія); карта.removeLayer(вершини);
    карта.doubleClickZoom.enable(); карта.getContainer().style.cursor = '';
  };
  const завершити = () => {
    if (точки.length < 3) return false;
    const кільце = точки.map(т => [т.lng, т.lat]);
    кільце.push(кільце[0]);
    прибрати();
    готово({type: 'Polygon', coordinates: [кільце]});
    return true;
  };
  const подвійний = е => { L.DomEvent.stop(е); if (точки.length > 3) точки.pop(); завершити(); };
  карта.on('click', клік);
  карта.on('dblclick', подвійний);
  return {завершити, назад: () => { точки.pop(); оновити(); }, скасувати: () => { прибрати(); if (зміна) зміна(-1); }};
}
