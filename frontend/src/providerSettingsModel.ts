export type ProviderConnectionState = "not_configured" | "configured_unverified" | "verified" | "invalid" | "rate_limited" | "disabled";

export type Provider = { key: string; name: string; requires_api_key: boolean; configured: boolean; verified: boolean; note: string; status?: ProviderConnectionState; data_categories?: string[] };

export const PROVIDER_CATALOG: Provider[] = [
  { key: "brave", name: "Brave Search", requires_api_key: true, configured: false, verified: false, note: "Búsqueda web general y menciones públicas", data_categories: ["public", "osint"] },
  { key: "x", name: "X", requires_api_key: true, configured: false, verified: false, note: "Búsqueda de posts y menciones recientes", data_categories: ["public", "social"] },
  { key: "reddit", name: "Reddit", requires_api_key: true, configured: false, verified: false, note: "Búsqueda de publicaciones y comunidades públicas", data_categories: ["public", "social"] },
  { key: "wikidata", name: "Wikidata", requires_api_key: false, configured: false, verified: false, note: "SPARQL público; sin API key", data_categories: ["public", "identity"] },
  { key: "openalex", name: "OpenAlex", requires_api_key: true, configured: false, verified: false, note: "Catálogo académico; key opcional para mayor cuota", data_categories: ["education"] },
];

export const SOURCE_POLICY_KEY = "people-crm-source-policy";
export const DEFAULT_SOURCE_POLICY = { providers: PROVIDER_CATALOG.map((provider) => provider.key), categories: ["public", "osint", "social", "identity"] };

export function mergeProviderStatuses(statuses: Provider[]): Provider[] {
  const received = new Map(statuses.map((provider) => [provider.key, provider]));
  return PROVIDER_CATALOG.map((provider) => ({ ...provider, ...received.get(provider.key) }));
}

export function providerState(provider: Provider): ProviderConnectionState {
  if (provider.status) return provider.status;
  if (provider.verified) return "verified";
  if (provider.configured) return "configured_unverified";
  return "not_configured";
}

export function stateLabel(state: ProviderConnectionState): string {
  return { not_configured: "REQUIERE KEY", configured_unverified: "SIN VERIFICAR", verified: "VERIFICADA", invalid: "CREDENCIAL INVÁLIDA", rate_limited: "LÍMITE ALCANZADO", disabled: "DESACTIVADA" }[state];
}

export function sanitizeProviderError(status: number, code?: string): string {
  if (status === 401 || status === 403 || code === "invalid_credentials") return "La credencial fue rechazada por el proveedor.";
  if (status === 429 || code === "rate_limited") return "El proveedor indicó que se alcanzó el límite de consultas.";
  if (status === 404) return "La operación de credenciales aún no está habilitada en el backend.";
  if (status >= 500) return "El servicio no pudo completar la operación. Revisa los logs del backend.";
  return "No se pudo completar la operación de forma segura.";
}

export async function parseProviderResponse(response: Response): Promise<Record<string, unknown>> {
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const code = typeof data.code === "string" ? data.code : undefined;
    throw new Error(sanitizeProviderError(response.status, code));
  }
  return data as Record<string, unknown>;
}
