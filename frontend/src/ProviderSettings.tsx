import { useEffect, useState } from "react";
import { parseProviderResponse, providerState, stateLabel, type Provider } from "./providerSettingsModel";
import "./provider-settings.css";

export function ProviderSettings({ providers }: { providers: Provider[] }) {
  const [items, setItems] = useState(providers);
  const [expanded, setExpanded] = useState<string | null>(null);
  const [secrets, setSecrets] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<Record<string, string>>({});

  useEffect(() => setItems(providers), [providers]);
  const message = (key: string, value: string) => setFeedback((current) => ({ ...current, [key]: value }));

  const credentialFields = (provider: Provider): string[] => provider.key === "reddit"
    ? ["REDDIT_CLIENT_ID", "REDDIT_CLIENT_SECRET", "REDDIT_USER_AGENT"]
    : provider.key === "brave" ? ["BRAVE_SEARCH_API_KEY"]
      : provider.key === "x" ? ["X_API_BEARER_TOKEN"] : [];

  async function saveSecret(provider: Provider) {
    const fields = credentialFields(provider);
    const values = Object.fromEntries(fields.map((field) => [field, secrets[`${provider.key}:${field}`]?.trim() ?? ""]));
    if (Object.values(values).some((value) => !value)) return message(provider.key, "Completa todas las credenciales requeridas.");
    setBusy(provider.key); message(provider.key, "Guardando de forma segura...");
    try {
      await parseProviderResponse(await fetch(`/api/v1/settings/providers/${provider.key}/credentials`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ credentials: values }) }));
      setSecrets((current) => Object.fromEntries(Object.entries(current).filter(([key]) => !key.startsWith(`${provider.key}:`))));
      setItems((current) => current.map((item) => item.key === provider.key ? { ...item, configured: true, verified: false, status: "configured_unverified" } : item));
      message(provider.key, "Credencial guardada. El secreto no se muestra ni se conserva en la interfaz.");
    } catch (error) { message(provider.key, error instanceof Error ? error.message : "No se pudo guardar la credencial."); }
    finally { setBusy(null); }
  }

  async function verifyProvider(provider: Provider) {
    setBusy(provider.key); message(provider.key, "Verificando conexión...");
    try {
      const data = await parseProviderResponse(await fetch(`/api/v1/settings/providers/${provider.key}/verify`, { method: "POST" }));
      const status = data.status === "verified" ? "verified" : data.status === "rate_limited" ? "rate_limited" : "configured_unverified";
      setItems((current) => current.map((item) => item.key === provider.key ? { ...item, verified: status === "verified", status } : item));
      message(provider.key, status === "verified" ? "Conexión verificada sin exponer la credencial." : "La conexión no quedó verificada.");
    } catch (error) { message(provider.key, error instanceof Error ? error.message : "No se pudo verificar el proveedor."); }
    finally { setBusy(null); }
  }

 return <article className="settings-card provider-settings-card"><div className="card-title">02 / FUENTES Y CONEXIONES <span>{items.filter((provider) => provider.configured).length}/{items.length} CONFIGURADAS</span></div>{items.map((provider) => { const state = providerState(provider); const fields = credentialFields(provider); return <div className="provider-wrap" key={provider.key}><div className="provider-card"><div className={`provider-icon ${state === "verified" ? "verified" : state === "configured_unverified" ? "configured" : state === "invalid" ? "invalid" : ""}`}>{state === "verified" ? "✓" : state === "invalid" ? "×" : state === "configured_unverified" ? "!" : "○"}</div><div className="provider-copy"><strong>{provider.name}</strong><small>{provider.note}</small></div><div className="provider-state">{provider.requires_api_key ? stateLabel(state) : "ABIERTA"}</div>{provider.requires_api_key && <button className="ghost" onClick={() => { setExpanded(expanded === provider.key ? null : provider.key); message(provider.key, ""); }}>{expanded === provider.key ? "CERRAR" : provider.configured ? "ROTAR KEY" : "CONFIGURAR"}</button>}</div>{expanded === provider.key && <div className="provider-editor">{fields.map((field) => <label key={field} htmlFor={`${provider.key}-${field}`}>{field}<input id={`${provider.key}-${field}`} type={field.includes("SECRET") || field.includes("KEY") || field.includes("TOKEN") ? "password" : "text"} autoComplete="new-password" value={secrets[`${provider.key}:${field}`] ?? ""} onChange={(event) => setSecrets((current) => ({ ...current, [`${provider.key}:${field}`]: event.target.value }))} placeholder="Se enviará solo al backend" /></label>)}<div className="provider-actions"><button className="primary compact" onClick={() => void saveSecret(provider)} disabled={busy === provider.key}>{busy === provider.key ? "GUARDANDO..." : "GUARDAR SIN MOSTRAR"}</button><button className="ghost" onClick={() => void verifyProvider(provider)} disabled={busy === provider.key || !provider.configured}>VERIFICAR</button></div>{feedback[provider.key] && <p className="provider-feedback" role="status">{feedback[provider.key]}</p>}<small className="secret-hint">Los campos se limpian después de guardar. La UI nunca recibe las credenciales almacenadas.</small></div>}</div>; })}</article>;
}
