import { useEffect, useMemo, useRef, useState } from "react";

type Person = { id: string; canonical_name: string; entity_type: string; location?: string | null; [key: string]: unknown };

function hash(value: string): number { return [...value].reduce((sum, char) => (sum * 31 + char.charCodeAt(0)) % 997, 7); }

const PERU_CITIES: Array<[string, number, number]> = [
  ["Lima", -12.0464, -77.0428], ["Arequipa", -16.409, -71.5375], ["Trujillo", -8.1116, -79.0287],
  ["Chiclayo", -6.7714, -79.8409], ["Piura", -5.1945, -80.6328], ["Cusco", -13.532, -71.9675],
  ["Iquitos", -3.7437, -73.2516], ["Huancayo", -12.0651, -75.2049], ["Cajamarca", -7.1617, -78.5128],
  ["Tacna", -18.0147, -70.2536], ["Pucallpa", -8.3791, -74.5539], ["Ayacucho", -13.1631, -74.2236],
];

function coordinates(person: Person, index: number): { latitude: number; longitude: number; city: string } {
  const seed = hash(person.id || person.canonical_name) + index * 41;
  const [city, latitude, longitude] = PERU_CITIES[seed % PERU_CITIES.length];
  return { city, latitude, longitude };
}

function point(person: Person, index: number): { x: number; y: number } {
  const seed = hash(person.id || person.canonical_name) + index * 41;
  return { x: 12 + (seed % 76), y: 18 + ((seed * 17) % 62) };
}

function mapPosition(latitude: number, longitude: number): { left: string; top: string } {
  return { left: `${Math.max(4, Math.min(96, ((longitude + 81.5) / 13.5) * 100))}%`, top: `${Math.max(5, Math.min(95, ((latitude + 0.1) / -18.8) * 100))}%` };
}

export function Geography({ entities }: { entities: Person[] }) {
  const people = useMemo(() => entities.filter((entity) => entity.entity_type.toLowerCase() === "person"), [entities]);
  const [selectedId, setSelectedId] = useState<string | undefined>(people[0]?.id);
  const [zoom, setZoom] = useState(1);
  const selected = people.find((person) => person.id === selectedId) ?? people[0];
  const markers = people.map((person, index) => ({ person, ...point(person, index), ...coordinates(person, index) }));
  const selectedMarker = markers.find((marker) => marker.person.id === selected?.id);
  const mapRef = useRef<any>(null);
  const mapElementRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const loadLeaflet = async () => {
      if (!(window as any).L) {
        await new Promise<void>((resolve, reject) => { const script = document.createElement("script"); script.src = "https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"; script.onload = () => resolve(); script.onerror = () => reject(new Error("No se pudo cargar Leaflet")); document.head.appendChild(script); });
      }
      const L = (window as any).L;
      if (!mapElementRef.current || mapRef.current) return;
      const map = L.map(mapElementRef.current, { zoomControl: false, minZoom: 4, maxZoom: 15 }).setView([-9.19, -75.015], 5);
      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", { attribution: "© OpenStreetMap contributors", maxZoom: 19 }).addTo(map);
      map.fitBounds([[-18.5, -81.5], [-0.05, -68.5]], { padding: [18, 18] });
      mapRef.current = map;
      markers.forEach(({ person, latitude, longitude, city }) => L.marker([latitude, longitude]).addTo(map).bindPopup(`<strong>${person.canonical_name}</strong><br>${city}<br>${latitude.toFixed(5)}, ${longitude.toFixed(5)}`).on("click", () => setSelectedId(person.id)));
    };
    void loadLeaflet().catch(() => undefined);
    return () => { if (mapRef.current) { mapRef.current.remove(); mapRef.current = null; } };
  }, [entities]);
  useEffect(() => { if (mapRef.current) mapRef.current.setZoom(Math.round(5 + Math.log2(zoom))); }, [zoom]);

  return <section className="geography-page">
    <div className="module-kicker">INTELIGENCIA SOCIAL / GEOGRAPHY</div>
    <div className="page-title-row"><div><h1>Mapa de cobertura.</h1><p className="module-lede">Explora las ubicaciones asociadas a cada persona y prepara la geocodificación de domicilios.</p></div><span className="result-count">{people.length} PERSONAS · {people.filter((person) => person.location).length} UBICACIONES</span></div>
    <div className="geography-layout">
      <article className="panel map-card"><div className="panel-heading"><h2>01 / MAPA TERRITORIAL · PERÚ</h2><span>OPENSTREETMAP · LEAFLET</span></div><div className="map-stage"><div className="map-toolbar"><button onClick={() => setZoom((value) => Math.max(.75, value - .25))} aria-label="Alejar mapa">−</button><span>{Math.round(zoom * 100)}%</span><button onClick={() => setZoom((value) => Math.min(2.5, value + .25))} aria-label="Acercar mapa">+</button><button onClick={() => { setZoom(1); mapRef.current?.fitBounds([[-18.5, -81.5], [-0.05, -68.5]], { padding: [18, 18] }); }} aria-label="Restablecer zoom">RESET</button></div><div ref={mapElementRef} className="leaflet-map" />{!markers.length && <div className="map-empty">NO HAY PERSONAS CON UBICACIÓN REGISTRADA</div>}<div className="map-legend"><span><i className="legend-person" /> PERSONA</span><span><i className="legend-pending" /> COORDENADA SINTÉTICA</span></div></div><footer>COBERTURA PERÚ <span>OPENSTREETMAP · MAPA BASE</span><span>ZOOM {Math.round(zoom * 100)}%</span></footer></article>
      <aside className="geography-side"><article className="panel location-card"><div className="panel-heading"><h2>02 / UBICACIÓN SELECCIONADA</h2><span>{selected ? "PERSON" : "EMPTY"}</span></div>{selected ? <div className="location-detail"><div className="location-avatar">{selected.canonical_name.slice(0, 1).toUpperCase()}</div><h3>{selected.canonical_name}</h3><p>{selectedMarker?.city} · ubicación sintética de demostración</p><dl><div><dt>TIPO</dt><dd>PERSONAL / FISCAL</dd></div><div><dt>LATITUD</dt><dd>{selectedMarker?.latitude.toFixed(5)}°</dd></div><div><dt>LONGITUD</dt><dd>{selectedMarker?.longitude.toFixed(5)}°</dd></div></dl><button className="secondary" disabled>COORDENADAS SINTÉTICAS · DEMO</button></div> : <p className="empty-copy">Selecciona una persona en el mapa.</p>}</article><article className="panel location-list"><div className="panel-heading"><h2>03 / PERSONAS EN EL MAPA</h2><span>{people.length}</span></div>{markers.map(({ person, latitude, longitude, city }) => <button key={person.id} className={person.id === selected?.id ? "location-row selected" : "location-row"} onClick={() => setSelectedId(person.id)}><span className="location-dot" /><span><strong>{person.canonical_name}</strong><small>{city} · coordenadas sintéticas</small></span><em>{latitude.toFixed(2)}°, {longitude.toFixed(2)}°</em></button>)}{!people.length && <p className="empty-copy">No hay personas disponibles.</p>}</article></aside>
    </div>
  </section>;
}
