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
      const поля = (д && д.поля) || [];
      if (поля.length) {
        стан.шар = L.geoJSON({type: 'FeatureCollection', features: поля.map(п => ({type: 'Feature',
          properties: {ключ: п.ключ, назва: п.назва, площа_га: п.площа_га}, geometry: п.геометрія}))}, {
          // Поля господарства бувають розкидані на десятки кілометрів: заливка
          // має бути видна й на такому масштабі, а не лише тонка межа.
          style: ф => ({color: ф.properties.ключ === опції.вибране ? '#9ff0dd' : '#ffffff', weight: ф.properties.ключ === опції.вибране ? 3 : 1.5,
            fillColor: ф.properties.ключ === опції.вибране ? '#087f7b' : '#2bc4a8', fillOpacity: ф.properties.ключ === опції.вибране ? .6 : .45}),
          onEachFeature: (ф, шар) => {
            шар.bindTooltip(ф.properties.назва + (ф.properties.площа_га ? ' · ' + ф.properties.площа_га + ' га' : ''), {sticky: true});
            if (опції.на_поле) шар.on('click', () => опції.на_поле(ф.properties.ключ));
          },
        }).addTo(карта);
        if (!опції.не_вписувати) карта.fitBounds(стан.шар.getBounds(), {padding: [24, 24]});
      }
      if (опції.підпис) опції.підпис(д);
    });
  }
  setTimeout(() => карта.invalidateSize(), 60);
  return стан;
}

function поставити_точку(стан, latlng, підпис) {
  if (стан.точка) стан.карта.removeLayer(стан.точка);
  стан.точка = L.circleMarker(latlng, {radius: 9, color: '#ffffff', weight: 3, fillColor: '#087f7b', fillOpacity: 1})
    .addTo(стан.карта);
  if (підпис) стан.точка.bindTooltip(підпис, {permanent: true, direction: 'right', offset: [12, 0], className: 'карта-підпис'});
  return стан.точка;
}
