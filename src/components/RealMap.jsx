// A real map (round 21): Leaflet with OpenStreetMap data (OpenStreetMap tiles, Esri fallback; round 48), shown in greyscale (CSS) to fit the prototype.
// It keeps the old placeholder map's props, so the landing page, Browse and the
// contest space picker work unchanged. Pins are still our own buttons and links,
// drawn over the map at each space's real coordinates, so they keep their names,
// focus styles and hover links to the list.
import { PinGlyph } from './TypePin.jsx';
import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import L from 'leaflet';

// Round 47 moved to CARTO's light basemap after OpenStreetMap refused the live site. Round 48:
// CARTO now needs an API key and stamps "API key required" on keyless tiles (they still load,
// so the fallback never fired). OpenStreetMap's tiles load for the site again, so they are
// first; if they fail, the map switches to Esri's World Street Map (keyless, credited).
const OSM_CREDIT = '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">OpenStreetMap</a> contributors';
const TILE_SOURCES = [
  { url: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png', subdomains: 'abc', attribution: OSM_CREDIT },
  { url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}', subdomains: 'abc', attribution: 'Tiles &copy; Esri, HERE, Garmin, &copy; OpenStreetMap contributors' },
];
// Adds the first tile source; after a few failed tiles with none loaded, swaps to the next.
function addTiles(m, extra = {}, i = 0) {
  const src = TILE_SOURCES[i];
  const layer = L.tileLayer(src.url, { attribution: src.attribution, subdomains: src.subdomains, maxZoom: 19, ...extra }).addTo(m);
  let ok = 0;
  let bad = 0;
  layer.on('tileload', () => { ok += 1; });
  layer.on('tileerror', () => {
    bad += 1;
    if (!ok && bad >= 3 && i + 1 < TILE_SOURCES.length) { m.removeLayer(layer); addTiles(m, extra, i + 1); }
  });
  return layer;
}
const FOCUS_ZOOM = 17; // a selected space: street level
const NUDGE_PX = 20; // pins closer than this (including their larger tap area) are nudged apart

const boundsOf = (points) => L.latLngBounds(points.map((p) => [p.lat, p.lng]));

export function MapBox({ spaces, area, hiddenIds = [], activeId, selectedId, onHover, onPinClick, focus, me, areaM, onMapClick, meLabel = 'Your location', sticky, className = '', label = 'Dashed pins are pending.', children }) {
  const el = useRef(null);
  const map = useRef(null);
  const circle = useRef(null);
  const clickRef = useRef(onMapClick);
  const [, setTick] = useState(0);
  clickRef.current = onMapClick;
  const extent = area?.length ? area : spaces;
  const extentKey = extent.map((s) => s.id).join(',');

  // Create the map once.
  useLayoutEffect(() => {
    const m = L.map(el.current, { zoomControl: false, scrollWheelZoom: false, attributionControl: true });
    addTiles(m);
    L.control.zoom({ position: 'bottomright' }).addTo(m);
    m.attributionControl.setPrefix(false);
    if (extent.length) m.fitBounds(boundsOf(extent), { padding: [40, 40] });
    else m.setView([26.9196, 75.8167], 14);
    const redraw = () => setTick((t) => t + 1);
    m.on('move zoom resize viewreset', redraw);
    m.on('click', (e) => clickRef.current?.({ lat: e.latlng.lat, lng: e.latlng.lng }));
    map.current = m;
    const ro = new ResizeObserver(() => m.invalidateSize());
    ro.observe(el.current);
    redraw();
    return () => {
      ro.disconnect();
      map.current = null;
      m.off('move zoom resize viewreset click');
      // A zoom animation can still be finishing; removing the map under it throws in
      // Leaflet. The element is already detached, so remove the map once it settles.
      m.stop();
      setTimeout(() => { try { m.remove(); } catch { /* already gone */ } }, 400);
    };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  // Zoom to a selected space, back out to the whole area, or include a searched point.
  useEffect(() => {
    const m = map.current;
    if (!m) return;
    if (focus) m.setView([focus.lat, focus.lng], FOCUS_ZOOM, { animate: true });
    else if (extent.length) m.fitBounds(boundsOf(me ? [...extent, me] : extent), { padding: [40, 40], animate: true });
  }, [focus?.lat, focus?.lng, extentKey, me?.lat, me?.lng]); // eslint-disable-line react-hooks/exhaustive-deps

  // The search area around a point, drawn to scale.
  useEffect(() => {
    const m = map.current;
    if (!m) return undefined;
    if (me && areaM) {
      circle.current = L.circle([me.lat, me.lng], { radius: areaM, color: '#151515', weight: 2, dashArray: '6 6', fillOpacity: 0.08, interactive: false }).addTo(m);
    }
    return () => { circle.current?.remove(); circle.current = null; };
  }, [me?.lat, me?.lng, areaM]); // eslint-disable-line react-hooks/exhaustive-deps

  const m = map.current;
  const px = (p) => (m ? m.latLngToContainerPoint([p.lat, p.lng]) : { x: -100, y: -100 });
  const placed = [];
  const pos = spaces.map((s) => {
    let { x, y } = px(s);
    for (let i = 0; i < 6 && placed.some((p) => Math.abs(p.x - x) < NUDGE_PX && Math.abs(p.y - y) < NUDGE_PX); i += 1) { x += 18; y += 10; }
    placed.push({ x, y });
    return { left: `${x}px`, top: `${y}px` };
  });
  const status = (s) => (s.status === 'approved' ? 'approved' : 'pending');
  const meXY = me && px(me);

  return (
    <div className={`map map-real ${sticky ? 'map-sticky' : ''} ${onMapClick ? 'map-clickable' : ''} ${className}`}>
      <div ref={el} className="map-canvas" aria-label="Map of Jaipur" />
      <div className="map-pins">
        {spaces.map((s, i) => {
          if (hiddenIds.includes(s.id)) return <span key={s.id} className="pin pin-shaped faded" style={pos[i]} aria-hidden="true"><PinGlyph type={s.type} /></span>;
          const cls = `pin pin-shaped pin-${status(s)} ${activeId === s.id ? 'pin-active' : ''} ${selectedId === s.id ? 'pin-selected' : ''}`;
          const name = `${s.name}, ${status(s)}, ${s.votes} votes`;
          const hover = { onMouseEnter: () => onHover?.(s.id), onMouseLeave: () => onHover?.(null), onFocus: () => onHover?.(s.id), onBlur: () => onHover?.(null) };
          return onPinClick ? (
            <button key={s.id} type="button" className={cls} style={pos[i]} title={s.name} aria-label={name} aria-pressed={selectedId === s.id} onClick={() => onPinClick(s)} {...hover}><PinGlyph type={s.type} /></button>
          ) : (
            <Link key={s.id} to={`/space/${s.id}`} className={cls} style={pos[i]} title={s.name} aria-label={name} {...hover}><PinGlyph type={s.type} /></Link>
          );
        })}
        {meXY && <span className="pin-me" style={{ left: `${meXY.x}px`, top: `${meXY.y}px` }} role="img" aria-label={meLabel} />}
      </div>
      {label && <span className="map-label">{label}</span>}
      {children}
    </div>
  );
}

// Round 25: a real map under the area editor on Document a space. It can't be moved:
// the photo point stays at the centre and the scale matches the editor's own metres,
// so the drawn area and the other spaces' areas sit on the real ground.
export function AreaBaseMap({ center, metresAcross }) {
  const el = useRef(null);
  const map = useRef(null);
  const fit = () => {
    const m = map.current;
    if (!m || !el.current) return;
    const w = el.current.clientWidth || 1;
    // Web Mercator: metres per pixel at zoom z = 156543.03 × cos(lat) / 2^z.
    const z = Math.log2((156543.03 * Math.cos((center.lat * Math.PI) / 180) * w) / metresAcross);
    m.setView([center.lat, center.lng], z, { animate: false });
  };
  useLayoutEffect(() => {
    const m = L.map(el.current, {
      zoomControl: false, attributionControl: true, dragging: false, scrollWheelZoom: false, doubleClickZoom: false,
      boxZoom: false, keyboard: false, touchZoom: false, zoomSnap: 0, inertia: false,
    });
    addTiles(m, { maxNativeZoom: 19 });
    m.attributionControl.setPrefix(false);
    map.current = m;
    fit();
    const ro = new ResizeObserver(() => { m.invalidateSize(); fit(); });
    ro.observe(el.current);
    return () => {
      ro.disconnect();
      map.current = null;
      m.stop();
      setTimeout(() => { try { m.remove(); } catch { /* already gone */ } }, 400);
    };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(fit, [center.lat, center.lng, metresAcross]); // eslint-disable-line react-hooks/exhaustive-deps
  return <div ref={el} className="map-canvas area-base" aria-hidden="true" />;
}
