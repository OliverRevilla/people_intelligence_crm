import { StrictMode, useEffect, useMemo, useState, type FormEvent } from "react";
import { createRoot } from "react-dom/client";
import { Capacitor, registerPlugin } from "@capacitor/core";
import "./styles.css";
import "./workspace-overrides.css";
import "./layout-fix.css";
import "./layout-final.css";
import "./permission-settings.css";
import "./graphZoom";
import "./settings.css";
import "./external-search.css";
import "./research-insights.css";
import "./login.css";
import "./biometric-login.css";
import "./compact-ui.css";
import { ExternalSearch } from "./ExternalSearch";
import { ProviderSettings } from "./ProviderSettings";
import { mergeProviderStatuses, PROVIDER_CATALOG } from "./providerSettingsModel";
import { PersonProfilePanel, type PersonProfile } from "./PersonProfilePanel";
import { PeopleExplorer } from "./PeopleExplorer";
import { SourcePolicySettings } from "./SourcePolicySettings";
import { PlatformShell } from "./PlatformShell";
import "./platform-shell.css";
import "./layout-overflow-fix.css";
import { OrganizationsDirectory, PeopleDirectory, SocialDashboard } from "./SocialIntelligence";
import "./social-intelligence.css";
import { Assistant, Events, FollowUps, Interactions, MyNetwork, Opportunities, RelationshipTimeline } from "./RelationshipIntelligence";
import "./relationship-intelligence.css";
import { AuditLogs, DataQuality, DataSources, IngestionJobs, Integrations, ReviewCenter } from "./DataOperations";
import "./data-operations.css";
import { VisualIntelligence } from "./VisualIntelligence";
import "./visual-intelligence.css";
import "./mobile-quality.css";
import "./ingestion-review.css";

const apiBaseUrl = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/$/, "");
type DeviceContact = { name: string; phones: string[]; emails: string[] };
type ContactsPlugin = { requestPermission(): Promise<{ granted: boolean }>; importContacts(): Promise<{ contacts: DeviceContact[] }>; pickContact(): Promise<{ contact: DeviceContact | null }> };
const Contacts = registerPlugin<ContactsPlugin>("Contacts");
const browserFetch = window.fetch.bind(window);
localStorage.removeItem("people_crm_session_token");
let sessionToken = "";
let csrfToken = "";
window.fetch = (input, init) => {
  const requestUrl = typeof input === "string" ? input : input instanceof Request ? input.url : String(input);
  const isApiRequest = requestUrl.startsWith("/api");
  const resolvedUrl = apiBaseUrl && isApiRequest ? `${apiBaseUrl}${requestUrl}` : requestUrl;
  const startedAt = performance.now();
  const method = init?.method ?? "GET";
  if (Capacitor.isNativePlatform() && isApiRequest && !apiBaseUrl) {
    return Promise.reject(new Error("Falta VITE_API_BASE_URL en la compilación Android."));
  }
  console.info(`[api] ${method} ${requestUrl} → ${resolvedUrl}`);
  const headers = new Headers(init?.headers);
  if (isApiRequest && sessionToken && !requestUrl.endsWith("/auth/login")) headers.set("Authorization", `Bearer ${sessionToken}`);
  if (isApiRequest && csrfToken && !["GET", "HEAD", "OPTIONS"].includes(method.toUpperCase()) && !requestUrl.endsWith("/auth/login")) {
    headers.set("X-CSRF-Token", csrfToken);
  }
  const requestInit = { ...init, headers };
  const request = apiBaseUrl && typeof input === "string" && isApiRequest
    ? browserFetch(resolvedUrl, requestInit)
    : browserFetch(input, requestInit);
  return request.then((response) => {
    console.info(`[api] ${method} ${requestUrl} HTTP ${response.status} ${Math.round(performance.now() - startedAt)}ms`);
    return response;
  }).catch((error) => {
    console.error(`[api] ${method} ${requestUrl} network-error ${error instanceof Error ? error.message : String(error)}`);
    throw error;
  });
};

type Entity = PersonProfile;
type Assertion = { id: string; subject_id: string; object_id: string; relation_type: string; status?: string; origin?: string; confidence?: number | null; created_at?: string };
type Provider = { key: string; name: string; requires_api_key: boolean; configured: boolean; verified: boolean; note: string };
function ModulePlaceholder({ view }: { view: string }) { if (["media", "enrollment", "verification", "capture", "sessions", "models", "consent"].includes(view)) return <VisualIntelligence view={view} />; if (view === "integrations") return <Integrations providers={[]} />; if (view === "sources") return <DataSources />; if (view === "jobs") return <IngestionJobs />; if (view === "quality") return <DataQuality />; if (view === "review") return <ReviewCenter />; if (view === "audit") return <AuditLogs />; const labels: Record<string, [string,string]> = { dashboard:["Dashboard","Vista general de tu conocimiento y actividad"], organizations:["Organizations","Empresas, instituciones y organizaciones relacionadas"], graph:["Knowledge Graph","Explora entidades y relaciones verificadas"], geography:["Geography","Cobertura territorial agregada del conocimiento"], projects:["Projects","Proyectos, participantes y evidencias"], analytics:["Analytics","Métricas de crecimiento y calidad"], network:["My Network","Contactos personales y relaciones conocidas"], interactions:["Interactions","Reuniones, llamadas, notas y compromisos"], timeline:["Timeline","Cambios e interacciones en orden cronológico"], opportunities:["Opportunities","Recomendaciones explicables de colaboración"], events:["Events","Eventos profesionales y objetivos de networking"], followups:["Follow-ups","Compromisos y próximos pasos"], assistant:["AI Assistant","Consultas explicables sobre el grafo"], integrations:["Integrations","Conectores y servicios autorizados"], sources:["Data Sources","Catálogo, cobertura y restricciones de fuentes"], jobs:["Ingestion","Ejecuciones, jobs y registros procesados"], quality:["Data Quality","Duplicados, contradicciones y datos incompletos"], review:["Review Center","Coincidencias ambiguas y decisiones pendientes"], audit:["Audit Logs","Historial de operaciones y cambios"] }; const [title, lede] = labels[view] ?? ["Módulo","Área de trabajo"]; return <section className="module-placeholder"><div className="module-kicker">PLATFORM MODULE / {view.toUpperCase()}</div><h1>{title}</h1><p className="module-lede">{lede}</p><div className="module-grid"><article className="module-card"><strong>Estado del módulo</strong><span>La interfaz está preparada para conectarse a los contratos del backend sin reemplazar datos existentes.</span><b className="coming">COMING SOON · UI FOUNDATION</b></article><article className="module-card"><strong>Estado vacío</strong><span>Aquí aparecerán datos reales cuando exista una fuente o integración habilitada.</span><b className="coming">NOT CONFIGURED</b></article><article className="module-card"><strong>Próximo paso</strong><span>Configura fuentes y permisos desde Settings antes de iniciar una investigación.</span><b className="coming">READY FOR INTEGRATION</b></article></div></section>; }
const palette = ["#63e6c6", "#7cc8ff", "#d99cff", "#ffbd70", "#ff7899", "#9be56f"];
const cleanName = (name: string) => name.replace(/^bot-/i, "");
const initials = (name: string) => cleanName(name).split(/\s+/).map((part) => part[0]).join("").slice(0, 2).toUpperCase();
const labelType = (type: string) => type.split("_").join(" ").toUpperCase();

function Header({ view, setView }: { view: string; setView: (value: string) => void }) { return <header><div><b>◈ RELATIONAL INTELLIGENCE</b><small>/ LOCAL NODE 01</small></div><nav><button className={view === "search" ? "active" : ""} onClick={() => setView("search")}>INVESTIGAR</button><button className={view === "explore" ? "active" : ""} onClick={() => setView("explore")}>EXPLORAR PERSONAS</button><button className={view === "settings" ? "active" : ""} onClick={() => setView("settings")}>CONFIGURACIÓN</button></nav><div><i className="online" /> SYSTEM READY</div></header>; }

function ContactImport({ entities }: { entities: Entity[] }) {
  const [state, setState] = useState("");
  const [busy, setBusy] = useState(false);
  const [progress, setProgress] = useState(0);
  const [mode, setMode] = useState<"total" | "individual" | null>(null);
  const [pendingContact, setPendingContact] = useState<DeviceContact | null>(null);
  async function importContacts(selectedMode: "total" | "individual", contactsOverride?: DeviceContact[]) {
    if (!Capacitor.isNativePlatform()) { setState("La importación de agenda está disponible en Android; en web añadiremos vCard/CSV."); return; }
    setBusy(true); setProgress(0); setState("");
    try {
      const permission = await Contacts.requestPermission();
      if (!permission.granted) throw new Error("Permiso de contactos no concedido.");
      const contacts = contactsOverride ?? (selectedMode === "individual" ? [(await Contacts.pickContact()).contact].filter(Boolean) as DeviceContact[] : (await Contacts.importContacts()).contacts);
      if (!contacts.length) { setState(selectedMode === "individual" ? "No se seleccionó ningún contacto." : "La agenda no contiene contactos disponibles."); return; }
      if (selectedMode === "individual" && !contactsOverride) { setPendingContact(contacts[0]); setMode(null); return; }
      let imported = 0;
      let duplicates = 0;
      for (let index = 0; index < contacts.length; index += 1) {
        const contact = contacts[index];
        const normalized = contact.name.trim().toLocaleLowerCase();
        const existing = entities.find((item) => item.canonical_name.trim().toLocaleLowerCase() === normalized);
        if (existing) duplicates += 1;
        let entityId = existing?.id;
        if (!entityId) {
          const created = await fetch("/api/v1/entities", { method: "POST", credentials: "include", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ entity_type: "Person", canonical_name: contact.name }) });
          if (!created.ok) continue;
          entityId = (await created.json()).id;
        }
        const profile = await fetch(`/api/v1/entities/${entityId}/profile`, { credentials: "include" }).then((response) => response.json());
        const current = profile.structured_data ?? {};
        const structured_data = {
          ...current,
          phones: { value: contact.phones, source: "device://contacts", sensitivity: "restricted" },
          emails: { value: contact.emails, source: "device://contacts", sensitivity: "restricted" },
        };
        const saved = await fetch(`/api/v1/entities/${entityId}/profile`, { method: "PATCH", credentials: "include", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ structured_data, status: "proposed" }) });
        if (saved.ok) imported += 1;
        setProgress(Math.round(((index + 1) / contacts.length) * 100));
      }
      setState(`${imported} procesado(s), ${duplicates} duplicado(s) actualizado(s), de ${contacts.length}. Revisa los datos antes de confirmar.`);
    } catch (error) { setState(error instanceof Error ? error.message : "No se pudo importar la agenda."); }
    finally { setBusy(false); setMode(null); }
  }
  return <article className="settings-card"><div className="card-title">02 / AGENDA DEL DISPOSITIVO <span>REVISIÓN REQUERIDA</span></div><p>Importa nombres, teléfonos y correos como datos restringidos. Los duplicados se actualizan, no se vuelven a crear.</p><button className="primary" disabled={busy || Boolean(pendingContact)} onClick={() => setMode("total")}>{busy ? `IMPORTANDO ${progress}%` : "IMPORTAR CONTACTOS"}</button>{mode && !busy && <div className="contact-import-options" role="dialog" aria-label="Modo de importación"><strong>¿Cómo quieres importar?</strong><button onClick={() => void importContacts("individual")}>INDIVIDUAL <small>Abrir agenda y revisar uno</small></button><button onClick={() => void importContacts("total")}>TOTAL <small>Procesar toda la agenda automáticamente</small></button></div>}{pendingContact && <div className="contact-review" role="dialog" aria-label="Revisión del contacto"><strong>REVISIÓN DE FICHA</strong><h3>{pendingContact.name}</h3><p>Se llenará una ficha de persona con estos datos restringidos:</p><div className="contact-review-fields"><span>Teléfonos <b>{pendingContact.phones.length ? pendingContact.phones.join(", ") : "Sin teléfono"}</b></span><span>Correos <b>{pendingContact.emails.length ? pendingContact.emails.join(", ") : "Sin correo"}</b></span></div><div className="contact-review-actions"><button className="primary" disabled={busy} onClick={() => { setPendingContact(null); void importContacts("individual", [pendingContact]); }}>ACEPTAR IMPORTACIÓN</button><button disabled={busy} onClick={() => { setPendingContact(null); setState("Importación rechazada. El contacto no fue enviado al grafo."); }}>RECHAZAR</button></div></div>}{busy && <div className="import-progress" role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={progress}><div style={{ width: `${progress}%` }} /><span>{progress}% · contacto {progress === 100 ? "completado" : "en proceso"}</span></div>}{state && <p role="status" className="provider-feedback">{state}</p>}</article>;
}

function Settings({ providers, entities }: { providers: Provider[]; entities: Entity[] }) {
  const [tab, setTab] = useState<"profile" | "sources" | "security">("profile");
  const tabs = [["profile", "Perfil del investigador"], ["sources", "Fuentes y perímetro"], ["security", "Seguridad"]] as const;
  return <section className="settings-page"><div className="eyebrow">PLATFORM CONTROL / SETTINGS</div><h1>Centro de configuración.</h1><p className="lede">Administra tu perfil, las fuentes disponibles y sus permisos antes de investigar.</p><nav className="settings-tabs" aria-label="Secciones de configuración">{tabs.map(([key, label]) => <button key={key} className={tab === key ? "active" : ""} onClick={() => setTab(key)}>{label}</button>)}</nav>{tab === "profile" && <div className="settings-grid settings-tab-panel"><article className="settings-card"><div className="card-title">01 / PERFIL DEL INVESTIGADOR <span>LOCAL</span></div><label>Nombre de trabajo<input placeholder="Tu nombre o alias profesional" /></label><label>Email de identificación API<input type="email" placeholder="investigador@dominio.com" /></label><div className="two-fields"><label>Zona horaria<select defaultValue="America/Lima"><option>America/Lima</option><option>America/Bogota</option><option>UTC</option></select></label><label>Idioma<select defaultValue="es"><option value="es">Español</option><option value="en">English</option></select></label></div><label>Ámbitos de investigación<input placeholder="Tecnología, sector público, energía..." /></label><button className="primary">GUARDAR PERFIL</button></article></div>}{tab === "sources" && <div className="settings-tab-panel"><ProviderSettings providers={providers} /><SourcePolicySettings /></div>}{tab === "security" && <article className="security-card settings-tab-panel"><div><span className="lock">▣</span><div><strong>Política de secretos activa</strong><p>Las API keys se envían únicamente al backend por HTTPS. La interfaz las limpia tras guardar y solo muestra estados o errores sanitizados.</p></div></div><span className="policy-tag">SERVER-SIDE ONLY</span></article>}</section>;
}

function Graph({ entities, assertions, selected, setSelected }: { entities: Entity[]; assertions: Assertion[]; selected: Entity | null; setSelected: (entity: Entity) => void }) {
  const width = 760; const height = 430; const center = selected ?? entities[0]; const visible = entities.slice(0, 18);
  const positions = useMemo(() => { const map = new Map<string, { x: number; y: number }>(); visible.forEach((entity, index) => { if (entity.id === center?.id) map.set(entity.id, { x: width / 2, y: height / 2 }); else { const angle = (index / Math.max(1, visible.length - 1)) * Math.PI * 2 - Math.PI / 2; const radius = 142 + (index % 3) * 26; map.set(entity.id, { x: width / 2 + Math.cos(angle) * radius, y: height / 2 + Math.sin(angle) * radius }); } }); return map; }, [visible, center?.id]);
  const links = assertions.filter((assertion) => positions.has(assertion.subject_id) && positions.has(assertion.object_id));
  return <div className="graph-area"><div className="graph-grid" /><svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label="Grafo de relaciones entre personas"><defs><filter id="glow"><feGaussianBlur stdDeviation="3" result="blur" /><feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge></filter></defs>{links.map((link) => { const start = positions.get(link.subject_id)!; const end = positions.get(link.object_id)!; return <g key={link.id}><line className="graph-link" x1={start.x} y1={start.y} x2={end.x} y2={end.y} /><text className="link-label" x={(start.x + end.x) / 2} y={(start.y + end.y) / 2}>{link.relation_type.split("_").join(" ")}</text></g>; })}{visible.map((entity, index) => { const point = positions.get(entity.id)!; const isSelected = entity.id === center?.id; return <g key={entity.id} className={`graph-node ${isSelected ? "is-selected" : ""}`} transform={`translate(${point.x} ${point.y})`} onClick={() => setSelected(entity)} role="button" tabIndex={0} onKeyDown={(event) => event.key === "Enter" && setSelected(entity)}><circle r={isSelected ? 31 : 22} fill="#0a171a" stroke={palette[index % palette.length]} /><circle className="node-pulse" r={isSelected ? 38 : 27} /><text className="node-initials" textAnchor="middle" dy="4">{initials(entity.canonical_name)}</text><text className="node-name" textAnchor="middle" y={isSelected ? 51 : 40}>{cleanName(entity.canonical_name)}</text></g>; })}</svg>{!entities.length && <div className="graph-empty">SIN NODOS INDEXADOS<br /><small>Alimenta el grafo local para comenzar</small></div>}</div>;
}

function Search({ entities, assertions, onEntitySaved, focusId }: { entities: Entity[]; assertions: Assertion[]; onEntitySaved: (entity: Entity) => void; focusId?: string }) {
  const [query, setQuery] = useState(""); const [selected, setSelected] = useState<Entity | null>(entities[0] ?? null); useEffect(() => { if (focusId) setSelected(entities.find(entity => entity.id === focusId) ?? null); else if (entities[0]) setSelected(current => current ?? entities[0]); }, [entities, focusId]);
  const results = entities.filter((entity) => entity.canonical_name.toLowerCase().includes(query.toLowerCase())); const selectedRelations = assertions.filter((assertion) => assertion.subject_id === selected?.id || assertion.object_id === selected?.id); const entityById = new Map(entities.map((entity) => [entity.id, entity])); const related = selectedRelations.map((assertion) => entityById.get(assertion.subject_id === selected?.id ? assertion.object_id : assertion.subject_id)).filter(Boolean) as Entity[]; const typeCounts = entities.reduce<Record<string, number>>((counts, entity) => { counts[entity.entity_type] = (counts[entity.entity_type] ?? 0) + 1; return counts; }, {}); const typeEntries = Object.entries(typeCounts); const total = entities.length || 1;
  const gradient = typeEntries.length ? `conic-gradient(${typeEntries.map(([, count], index) => `${palette[index % palette.length]} ${typeEntries.slice(0, index).reduce((sum, [, value]) => sum + value, 0) / total * 100}% ${typeEntries.slice(0, index + 1).reduce((sum, [, value]) => sum + value, 0) / total * 100}%`).join(", ")})` : "#1c3437";
  const profileRelations = selectedRelations.map((relation) => ({ id: relation.id, relation_type: relation.relation_type, status: relation.status, origin: relation.origin, confidence: relation.confidence, created_at: relation.created_at, related: entityById.get(relation.subject_id === selected?.id ? relation.object_id : relation.subject_id) })).filter((relation) => relation.related) as Array<{ id: string; relation_type: string; status?: string; origin?: string; confidence?: number | null; created_at?: string; related: Entity }>;
  const handleProfileSaved = (updated: PersonProfile) => { setSelected(updated); onEntitySaved(updated as Entity); };
  return <><section className="search-hero"><div className="eyebrow">INVESTIGATION CONSOLE / KNOWLEDGE GRAPH</div><h1>Visualiza quién está conectado.</h1><p>Explora personas ficticias, relaciones y señales del grafo local.</p><div className="search"><span>⌕</span><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Buscar persona, organización, proyecto o relación..." /><kbd>{entities.length} NODOS</kbd></div>{query && <div className="results">{results.length ? results.map((entity) => <button key={entity.id} onClick={() => { setSelected(entity); setQuery(""); }}><em>{entity.entity_type.slice(0, 3).toUpperCase()}</em>{entity.canonical_name}<strong>↗</strong></button>) : <p>SIN COINCIDENCIAS EN EL GRAFO LOCAL</p>}</div>}</section><section className="dashboard-grid"><article className="panel graph-panel"><div className="panel-heading"><h2>01 / GRAFO DE RELACIONES</h2><span className="live-pill"><i /> LIVE LOCAL</span></div><Graph entities={entities} assertions={assertions} selected={selected} setSelected={setSelected} /><footer>NODOS {String(entities.length).padStart(3, "0")} <span>CONEXIONES {String(assertions.length).padStart(3, "0")}</span><span>PROFUNDIDAD 01</span></footer></article><article className="panel analytics-panel"><div className="panel-heading"><h2>02 / COMPOSICIÓN</h2><span>INDEX</span></div><div className="donut-wrap"><div className="donut" style={{ background: gradient }}><b>{entities.length}</b><small>ENTIDADES</small></div><div className="legend">{typeEntries.map(([type, count], index) => <div key={type}><i style={{ background: palette[index % palette.length] }} />{labelType(type)} <b>{count}</b></div>)}</div></div><div className="metric-row"><span>ASSERTIONS</span><b>{assertions.length}</b></div><div className="metric-row"><span>PERSONAS RELACIONADAS</span><b>{entities.filter((entity) => entity.entity_type.toLowerCase() === "person").length}</b></div></article><article className="panel people-panel"><div className="panel-heading"><h2>03 / PERSONAS RELACIONADAS</h2><span>{related.length} LINKS</span></div><div className="people-list">{(related.length ? related : entities.slice(0, 5)).map((entity, index) => <button className={entity.id === selected?.id ? "person-row selected" : "person-row"} key={entity.id} onClick={() => setSelected(entity)}><span className="avatar" style={{ borderColor: palette[index % palette.length] }}>{initials(entity.canonical_name)}</span><span><strong>{entity.canonical_name}</strong><small>{labelType(entity.entity_type)}</small></span><em>{related.length ? selectedRelations[index]?.relation_type?.split("_").join(" ") : "NODO"}</em></button>)}{!entities.length && <p className="empty-copy">No hay personas en el grafo local.</p>}</div></article><article className="panel detail-panel"><div className="panel-heading"><h2>04 / FICHA DE PERSONA</h2><span className="accent">SELECTED</span></div>{selected ? <PersonProfilePanel person={selected} relations={profileRelations} onSaved={handleProfileSaved} /> : <div className="detail-empty">Selecciona un nodo para ver su ficha.</div>}</article></section><ExternalSearch /></>;
}

function Login({ onLogin }: { onLogin: () => void }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [biometricNote, setBiometricNote] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError("");
    try {
      const response = await fetch("/api/v1/auth/login", {
        method: "POST", credentials: "include", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password }),
      });
      console.info(`[auth] login HTTP ${response.status}`);
      if (!response.ok) {
        throw new Error(response.status === 503 ? "La autenticación no está configurada en el backend."
          : response.status === 401 ? "Usuario o contraseña rechazados por el backend."
          : `El backend respondió HTTP ${response.status}.`);
      }
      const data: { session_token?: string; csrf_token?: string } = await response.json();
      if (Capacitor.isNativePlatform() && !data.session_token) throw new Error("La API no devolvió una sesión para Android. Reinicia el backend actualizado.");
      sessionToken = data.session_token ?? "";
      csrfToken = data.csrf_token ?? "";
      const check = await fetch("/api/v1/auth/session", { credentials: "include" });
      if (!check.ok) throw new Error(`La sesión no pudo verificarse (HTTP ${check.status}).`);
      onLogin();
    } catch (reason) {
      sessionToken = "";
      csrfToken = "";
      const message = reason instanceof TypeError ? "No se pudo conectar con la API. Revisa la red y la dirección del backend."
        : reason instanceof Error ? reason.message : "No se pudo iniciar sesión.";
      console.error(`[auth] login-error ${message}`);
      setError(message);
    } finally {
      setLoading(false);
    }
  }

  return <main className="login-shell"><form className="login-card" onSubmit={(event) => void submit(event)}><span className="eyebrow">RELATIONAL INTELLIGENCE / PRIVATE NODE</span><h1>Inicia sesión.</h1><p>Acceso local para revisar el grafo sintético y sus relaciones.</p><label>USUARIO<input value={username} onChange={(event) => setUsername(event.target.value)} autoComplete="username" required /></label><label>CONTRASEÑA<input type="password" value={password} onChange={(event) => setPassword(event.target.value)} autoComplete="current-password" required /></label><button className="primary" disabled={loading}>{loading ? "VALIDANDO..." : "ENTRAR"}</button><button type="button" className="biometric-button" onClick={() => setBiometricNote("La autenticación con huella estará disponible en una próxima integración nativa.")}>◉ ENTRAR CON HUELLA</button>{biometricNote && <small className="biometric-note" role="status">{biometricNote}</small>}{error && <small className="login-error" role="alert">{error}</small>}</form></main>;
}

function App() {
  const [authenticated, setAuthenticated] = useState(false);
  const [view, setView] = useState("search");
  const [focusId, setFocusId] = useState<string>();
  const [entities, setEntities] = useState<Entity[]>([]);
  const [assertions, setAssertions] = useState<Assertion[]>([]);
  const [providers, setProviders] = useState<Provider[]>(PROVIDER_CATALOG);
  const [loadError, setLoadError] = useState("");
  const [loadingGraph, setLoadingGraph] = useState(false);
  const [loadAttempt, setLoadAttempt] = useState(0);

  useEffect(() => {
    if (!authenticated) return;
    let cancelled = false;
    setLoadingGraph(true);
    setLoadError("");
    async function loadGraph() {
      try {
        const [entityResponse, assertionResponse] = await Promise.all([
          fetch("/api/v1/entities", { credentials: "include" }),
          fetch("/api/v1/assertions", { credentials: "include" }),
        ]);
        if (!entityResponse.ok || !assertionResponse.ok) {
          throw new Error(`Entidades HTTP ${entityResponse.status}; relaciones HTTP ${assertionResponse.status}.`);
        }
        const [nextEntities, nextAssertions] = await Promise.all([entityResponse.json(), assertionResponse.json()]);
        if (!Array.isArray(nextEntities) || !Array.isArray(nextAssertions)) throw new Error("La API devolvió un formato de grafo inesperado.");
        if (!cancelled) {
          setEntities(nextEntities);
          setAssertions(nextAssertions);
          console.info(`[graph] loaded entities=${nextEntities.length} assertions=${nextAssertions.length}`);
        }
      } catch (reason) {
        if (!cancelled) {
          const message = reason instanceof Error ? reason.message : "Error desconocido";
          setLoadError(message);
          console.error(`[graph] load-error ${message}`);
        }
      } finally {
        if (!cancelled) setLoadingGraph(false);
      }
    }
    void loadGraph();
    fetch("/api/v1/settings/providers", { credentials: "include" })
      .then((response) => response.ok ? response.json() : Promise.reject(new Error(`HTTP ${response.status}`)))
      .then((data) => { if (!cancelled) setProviders(mergeProviderStatuses(data.providers ?? [])); })
      .catch(() => { if (!cancelled) setProviders(PROVIDER_CATALOG); });
    return () => { cancelled = true; };
  }, [authenticated, loadAttempt]);

  if (!authenticated) return <Login onLogin={() => setAuthenticated(true)} />;
  const open = (id: string) => { setFocusId(id); setView("search"); };
  const content = view === "search" ? <Search entities={entities} assertions={assertions} focusId={focusId} onEntitySaved={(updated) => setEntities((current) => current.map((entity) => entity.id === updated.id ? { ...entity, ...updated } : entity))} />
    : view === "dashboard" ? <SocialDashboard entities={entities} assertions={assertions} onOpen={open} />
    : view === "explore" ? <><div className="people-import-strip"><ContactImport entities={entities} /></div><PeopleDirectory entities={entities} onOpen={open} /></>
    : view === "organizations" ? <OrganizationsDirectory entities={entities} />
    : view === "network" ? <MyNetwork entities={entities} onOpen={open} />
    : view === "interactions" ? <Interactions />
    : view === "timeline" ? <RelationshipTimeline entities={entities} relations={assertions} onOpen={open} />
    : view === "opportunities" ? <Opportunities />
    : view === "events" ? <Events />
    : view === "followups" ? <FollowUps />
    : view === "assistant" ? <Assistant />
    : view === "settings" ? <Settings providers={providers} entities={entities} />
    : <ModulePlaceholder view={view} />;
  return <PlatformShell view={view} setView={setView}>
    {loadingGraph && <p className="graph-load-status" role="status">Cargando grafo local…</p>}
    {loadError && <div className="graph-load-error" role="alert">No se pudo cargar el grafo: {loadError} <button onClick={() => setLoadAttempt((value) => value + 1)}>REINTENTAR</button></div>}
    {content}
  </PlatformShell>;
}
createRoot(document.getElementById("root")!).render(<StrictMode><App /></StrictMode>);

