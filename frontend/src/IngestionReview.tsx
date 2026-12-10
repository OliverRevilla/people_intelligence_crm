import { useEffect, useMemo, useState, type FormEvent } from "react";
import { DEFAULT_SOURCE_POLICY, SOURCE_POLICY_KEY } from "./providerSettingsModel";
import "./ingestion-review.css";

type Source = { id: string; kind: string; title: string; original_url?: string | null; permission_basis: string; created_at?: string };
type Entity = { id: string; canonical_name: string; entity_type: string };
type Assertion = { id: string; subject_id: string; object_id: string; relation_type: string; status: string; origin?: string; confidence?: number | null; valid_from?: string | null; valid_to?: string | null; recorded_at?: string };
type Policy = { providers: string[]; categories: string[] };

const csrf = () => document.cookie.split("; ").find((item) => item.trim().startsWith("people_crm_csrf="))?.split("=")[1] ?? "";
const policy = (): Policy => { try { return JSON.parse(localStorage.getItem(SOURCE_POLICY_KEY) ?? "null") ?? DEFAULT_SOURCE_POLICY; } catch { return DEFAULT_SOURCE_POLICY; } };
const safeError = (status: number, detail?: unknown) => {
  const backendDetail = typeof detail === "string" ? detail : (detail && typeof detail === "object" && "detail" in detail ? String((detail as { detail?: unknown }).detail ?? "") : "");
  if (backendDetail) return `Backend: ${backendDetail}`;
  return status === 401 ? "La sesión expiró. Inicia sesión nuevamente." : status === 403 ? "La operación fue bloqueada por permisos o CSRF." : status === 409 ? "El registro cambió mientras lo revisabas. Actualiza la cola." : status >= 500 ? "El backend no pudo completar la operación. Revisa que la migración 005 esté aplicada." : "No se pudo completar la operación.";
};

export function IngestionReview() {
  const [sources, setSources] = useState<Source[]>([]);
  const [assertions, setAssertions] = useState<Assertion[]>([]);
  const [entities, setEntities] = useState<Entity[]>([]);
  const [title, setTitle] = useState("");
  const [kind, setKind] = useState("manual_text");
  const [url, setUrl] = useState("");
  const [category, setCategory] = useState("public");
  const [basis, setBasis] = useState("Uso autorizado para investigación personal");
  const [mediaType, setMediaType] = useState("text/plain");
  const [content, setContent] = useState("");
  const [reasons, setReasons] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const entityNames = useMemo(() => new Map(entities.map((entity) => [entity.id, entity.canonical_name])), [entities]);
  const pending = assertions.filter((assertion) => assertion.status === "proposed");

  async function getJson<T>(path: string): Promise<T> {
    const response = await fetch(path, { credentials: "include" });
    if (!response.ok) throw new Error(safeError(response.status, await response.clone().json().catch(() => undefined)));
    return response.json() as Promise<T>;
  }

  async function refresh() {
    setError("");
    try {
      const [sourceList, assertionList, entityList] = await Promise.all([
        getJson<Source[]>("/api/v1/sources"),
        getJson<Assertion[]>("/api/v1/assertions"),
        getJson<Entity[]>("/api/v1/entities"),
      ]);
      setSources(sourceList); setAssertions(assertionList); setEntities(entityList);
    } catch (reason) { setError(reason instanceof Error ? reason.message : "No se pudo cargar la consola."); }
  }

  useEffect(() => { void refresh(); }, []);

  async function ingest(event: FormEvent) {
    event.preventDefault(); setError(""); setMessage("");
    const activePolicy = policy();
    if (!activePolicy.categories.includes(category)) return setError("La categoría está bloqueada por el perímetro de investigación.");
    if (!title.trim() || !content.trim()) return setError("Título y contenido son obligatorios para registrar una versión.");
    setBusy(true);
    try {
      const sourceResponse = await fetch("/api/v1/sources", { method: "POST", credentials: "include", headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf() }, body: JSON.stringify({ kind, title: title.trim(), original_url: url.trim() || null, permission_basis: `${category}: ${basis.trim()}` }) });
      if (!sourceResponse.ok) throw new Error(safeError(sourceResponse.status, await sourceResponse.clone().json().catch(() => undefined)));
      const source = await sourceResponse.json() as Source;
      const versionResponse = await fetch(`/api/v1/sources/${source.id}/versions`, { method: "POST", credentials: "include", headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf() }, body: JSON.stringify({ media_type: mediaType, content: content.trim() }) });
      if (!versionResponse.ok) throw new Error(safeError(versionResponse.status, await versionResponse.clone().json().catch(() => undefined)));
      setMessage("Fuente y versión registradas. Ya puedes usar la evidencia para proponer relaciones.");
      setTitle(""); setUrl(""); setContent(""); await refresh();
    } catch (reason) { setError(reason instanceof Error ? reason.message : "No se pudo registrar la fuente."); }
    finally { setBusy(false); }
  }

  async function review(assertion: Assertion, action: "approve" | "reject") {
    const reason = reasons[assertion.id]?.trim();
    if (!reason) return setError("Escribe un motivo antes de revisar una propuesta.");
    setBusy(true); setError("");
    try {
      const response = await fetch(`/api/v1/assertions/${assertion.id}/review`, { method: "POST", credentials: "include", headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf() }, body: JSON.stringify({ action, reason, expected_status: assertion.status }) });
      if (!response.ok) throw new Error(safeError(response.status, await response.clone().json().catch(() => undefined)));
      setMessage(action === "approve" ? "Propuesta aprobada y publicada según la política del backend." : "Propuesta rechazada y retirada de la publicación.");
      await refresh();
    } catch (reasonValue) { setError(reasonValue instanceof Error ? reasonValue.message : "No se pudo revisar la propuesta."); }
    finally { setBusy(false); }
  }

  return <section className="ingestion-page"><div className="eyebrow">INGESTA / HUMAN REVIEW</div><h1>Alimenta y revisa el grafo.</h1><p className="lede">Registra fuentes autorizadas, conserva sus versiones y decide qué propuestas pueden publicarse.</p>{error && <p className="ingestion-alert error" role="alert">{error}</p>}{message && <p className="ingestion-alert success" role="status">{message}</p>}<div className="ingestion-grid"><article className="settings-card"><div className="card-title">01 / REGISTRAR FUENTE <span>CONTROLADO</span></div><form className="ingestion-form" onSubmit={(event) => void ingest(event)}><label>Tipo de fuente<select value={kind} onChange={(event) => setKind(event.target.value)}><option value="manual_text">Texto manual autorizado</option><option value="url_reference">Referencia URL</option><option value="file">Archivo</option></select></label><label>Título<input value={title} onChange={(event) => setTitle(event.target.value)} placeholder="Ej. Entrevista o artículo" required /></label><label>URL original <small>opcional</small><input type="url" value={url} onChange={(event) => setUrl(event.target.value)} placeholder="https://..." /></label><div className="two-fields"><label>Categoría<select value={category} onChange={(event) => setCategory(event.target.value)}>{[["public", "Público"], ["identity", "Identidad"], ["social", "Redes sociales"], ["education", "Educación"], ["osint", "OSINT"]].map(([value, label]) => <option key={value} value={value}>{label}{policy().categories.includes(value) ? " · permitido" : " · bloqueado"}</option>)}</select></label><label>Formato<select value={mediaType} onChange={(event) => setMediaType(event.target.value)}><option value="text/plain">Texto plano</option><option value="application/pdf">PDF (contenido extraído)</option></select></label></div><label>Base de permiso<input value={basis} onChange={(event) => setBasis(event.target.value)} maxLength={200} required /></label><label>Contenido capturado<textarea value={content} onChange={(event) => setContent(event.target.value)} placeholder="Pega aquí el contenido autorizado para conservarlo como versión..." rows={8} required /></label><button className="primary" disabled={busy}>{busy ? "REGISTRANDO..." : "REGISTRAR FUENTE Y VERSIÓN"}</button></form></article><article className="settings-card source-list"><div className="card-title">02 / FUENTES REGISTRADAS <span>{sources.length} FUENTES</span></div><button className="ghost refresh-button" onClick={() => void refresh()} disabled={busy}>ACTUALIZAR</button>{sources.map((source) => <div className="source-row" key={source.id}><div><strong>{source.title}</strong><small>{source.kind} · {source.permission_basis}</small></div><code>{source.id.slice(0, 8)}</code></div>)}{!sources.length && <p className="empty-ingestion">Aún no hay fuentes registradas.</p>}</article></div><article className="settings-card review-card"><div className="card-title">03 / COLA DE REVISIÓN <span>{pending.length} PROPUESTAS</span></div><div className="review-toolbar"><p>Las propuestas se publican solo después de una decisión humana.</p><button className="ghost" onClick={() => void refresh()} disabled={busy}>RECARGAR COLA</button></div>{pending.map((assertion) => <div className="review-row" key={assertion.id}><div className="review-claim"><strong>{entityNames.get(assertion.subject_id) ?? assertion.subject_id.slice(0, 8)} <span>→</span> {entityNames.get(assertion.object_id) ?? assertion.object_id.slice(0, 8)}</strong><small>{assertion.relation_type} · {assertion.origin ?? "sin origen"}{assertion.confidence == null ? "" : ` · confianza ${Math.round(assertion.confidence * 100)}%`}</small></div><input aria-label={`Motivo para ${assertion.id}`} value={reasons[assertion.id] ?? ""} onChange={(event) => setReasons((current) => ({ ...current, [assertion.id]: event.target.value }))} placeholder="Motivo de la decisión" /><div className="review-actions"><button className="approve" onClick={() => void review(assertion, "approve")} disabled={busy}>APROBAR</button><button className="reject" onClick={() => void review(assertion, "reject")} disabled={busy}>RECHAZAR</button></div></div>)}{!pending.length && <p className="empty-ingestion">No hay propuestas pendientes de revisión.</p>}</article><p className="ingestion-note">La configuración de permisos se conserva localmente en este navegador. El backend sigue siendo responsable de autenticación, CSRF, auditoría y publicación.</p></section>;
}
