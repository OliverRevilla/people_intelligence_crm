import { useState } from "react";
import { DEFAULT_SOURCE_POLICY, PROVIDER_CATALOG, SOURCE_POLICY_KEY } from "./providerSettingsModel";
import { ResearchInsights, recordSearch } from "./ResearchInsights";

type ExternalResult = { source: string; external_id: string; name: string; description?: unknown; works_count?: number; url?: string; verification_status: string };
type ExternalError = { provider: string; error: string; detail?: string };

export function ExternalSearch({ entityId }: { entityId?: string }) {
  const [query, setQuery] = useState("");
  const [enabled, setEnabled] = useState(false);
  const [sources, setSources] = useState({ wikidata: true, openalex: true, brave: true, x: true, reddit: true });
  const [results, setResults] = useState<ExternalResult[]>([]);
  const [errors, setErrors] = useState<ExternalError[]>([]);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("La búsqueda externa es opcional y no modifica el grafo.");

  async function search() {
    if (!enabled || query.trim().length < 2) return;
    setLoading(true); setMessage("Consultando las fuentes seleccionadas...");
    try {
      const policy = (() => { try { return JSON.parse(localStorage.getItem(SOURCE_POLICY_KEY) ?? "null") ?? DEFAULT_SOURCE_POLICY; } catch { return DEFAULT_SOURCE_POLICY; } })();
      const allowed = PROVIDER_CATALOG.filter((provider) => policy.providers.includes(provider.key) && (provider.data_categories ?? []).some((category) => policy.categories.includes(category))).map((provider) => provider.key);
      const response = await fetch(`/api/v1/search/people?q=${encodeURIComponent(query)}&limit=10&providers=${encodeURIComponent(allowed.join(","))}`);
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail ?? `HTTP ${response.status}`);
      setResults((data.results ?? []).filter((item: ExternalResult) => sources[item.source as keyof typeof sources])); recordSearch({ query, at: new Date().toISOString(), providers: allowed.join(", ") || "ninguna", results: (data.results ?? []).length });
      setErrors(data.errors ?? []);
      setMessage(data.errors?.length ? "Algunas fuentes no respondieron; revisa el detalle." : "Resultados externos listos para revisión.");
    } catch (error) {
      setErrors([{ provider: "backend", error: "request_failed", detail: error instanceof Error ? error.message : "Error desconocido" }]);
      setMessage("No se pudo completar la consulta externa.");
    }
    finally { setLoading(false); }
  }

  return <><ResearchInsights /><article className="external-search panel">
    <h2>04 / BÚSQUEDA EXTERNA <span>OPCIONAL</span></h2>
    <div className="external-controls"><label><input type="checkbox" checked={enabled} onChange={(e) => setEnabled(e.target.checked)} /> ACTIVAR CONSULTA EXTERNA</label><div className="source-options">{Object.keys(sources).map((source) => <label key={source}><input type="checkbox" checked={sources[source as keyof typeof sources]} onChange={(e) => setSources({ ...sources, [source]: e.target.checked })} disabled={!enabled} /> {source.toUpperCase()}</label>)}</div></div>
    <div className="external-query"><input value={query} onChange={(e) => setQuery(e.target.value)} onKeyDown={(e) => e.key === "Enter" && void search()} placeholder="Nombre de persona para consultar externamente" disabled={!enabled} /><button onClick={() => void search()} disabled={!enabled || loading || query.trim().length < 2}>{loading ? "CONSULTANDO..." : "BUSCAR FUERA"}</button></div>
    <p className="external-message">{message}</p>
    {results.length > 0 && <div className="external-results">{results.map((result) => <div className="external-result" key={`${result.source}-${result.external_id}`}><div className="result-source">{result.source.toUpperCase()}</div><div className="result-info"><strong>{result.name}</strong><small>{typeof result.description === "string" ? result.description : result.works_count ? `${result.works_count} trabajos registrados` : "Registro externo"}</small></div>{result.url ? <a className="review-button" href={result.url} target="_blank" rel="noreferrer">ABRIR</a> : null}<button className="review-button" disabled={!entityId} onClick={async () => { if (!entityId) return; const profileResponse = await fetch(`/api/v1/entities/${entityId}/profile`, { credentials: "include" }); const profile = await profileResponse.json(); const current = profile.structured_data?.open_source_mentions?.value ?? []; const value = Array.isArray(current) ? [...current, { ...result, review_status: "candidate" }] : [{ ...result, review_status: "candidate" }]; await fetch(`/api/v1/entities/${entityId}/profile`, { method: "PATCH", credentials: "include", headers: { "Content-Type": "application/json", "X-CSRF-Token": document.cookie.split("; ").find((cookie) => cookie.startsWith("people_crm_csrf="))?.split("=")[1] ?? "" }, body: JSON.stringify({ structured_data: { open_source_mentions: { value, source: `provider://${result.source}`, sensitivity: "restricted" } } }) }); setMessage("Resultado incorporado a la ficha como candidato."); }}>INCORPORAR A FICHA</button></div>)}</div>}
    {errors.length > 0 && <div className="external-errors"><strong>DETALLE DE FUENTES</strong>{errors.map((error, index) => <div key={`${error.provider}-${index}`}><span>{error.provider.toUpperCase()}</span><code>{error.detail ?? error.error}</code></div>)}</div>}
  </article></>;
}
