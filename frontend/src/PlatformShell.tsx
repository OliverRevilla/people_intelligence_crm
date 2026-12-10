import type { ReactNode } from "react";

export type PlatformView = "search" | "explore" | "settings" | string;

type Props = { view: PlatformView; setView: (view: PlatformView) => void; children: ReactNode };

const groups = [
  { label: "INTELIGENCIA SOCIAL", items: [["dashboard", "Panel principal"], ["search", "Descubrimiento"], ["explore", "Personas"], ["organizations", "Organizaciones"], ["graph", "Grafo de conocimiento"], ["geography", "Geografía"], ["projects", "Proyectos"], ["analytics", "Analítica"]] },
  { label: "INTELIGENCIA RELACIONAL", items: [["network", "Mi red"], ["interactions", "Interacciones"], ["timeline", "Línea de tiempo"], ["opportunities", "Oportunidades"], ["events", "Eventos"], ["followups", "Seguimientos"], ["assistant", "Asistente de IA"]] },
  { label: "OPERACIONES DE DATOS", items: [["integrations", "Integraciones"], ["sources", "Fuentes de datos"], ["jobs", "Ingesta"], ["quality", "Calidad de datos"], ["review", "Centro de revisión"], ["audit", "Registros de auditoría"]] },
  { label: "INTELIGENCIA VISUAL", items: [["media", "Biblioteca multimedia"], ["enrollment", "Registro facial"], ["verification", "Verificación facial"], ["capture", "Estudio de captura"], ["sessions", "Sesiones visuales"], ["models", "Gestión de modelos"], ["consent", "Gestión de consentimientos"]] },
  { label: "SISTEMA", items: [["settings", "Configuración"]] },
] as const;

export function PlatformShell({ view, setView, children }: Props) {
  const mobileItems = [["search", "⌕", "Descubrimiento"], ["explore", "♙", "Personas"], ["network", "⌁", "Red"], ["media", "▧", "Visual"], ["settings", "⚙", "Configuración"]] as const;
  return <div className="platform-shell"><aside className="platform-sidebar"><div className="brand-mark">◈ <span>INTELIGENCIA<br />RELACIONAL</span></div><div className="sidebar-status"><i /> NODO LOCAL 01</div><nav>{groups.map((group) => <section key={group.label}><small>{group.label}</small>{group.items.map(([key, label]) => <button key={key} className={view === key ? "active" : ""} onClick={() => setView(key)}>{label}{["organizations", "geography", "projects", "analytics", "network", "interactions", "timeline", "opportunities", "events", "followups", "assistant", "integrations", "sources", "jobs", "quality", "review", "audit"].includes(key) && <em>PRONTO</em>}</button>)}</section>)}</nav><div className="sidebar-footer">● SISTEMA LISTO<br /><span>Ctrl + K · PALETA DE COMANDOS</span></div></aside><main className="platform-main">{children}</main><nav className="mobile-bottom-nav" aria-label="Navegación móvil">{mobileItems.map(([key, icon, label]) => <button key={key} className={view === key ? "active" : ""} onClick={() => setView(key)}><span>{icon}</span><small>{label}</small></button>)}</nav></div>;
}
