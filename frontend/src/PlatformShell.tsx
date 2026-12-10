import { useState, type ReactNode } from "react";

export type PlatformView = "search" | "explore" | "settings" | string;

type Props = { view: PlatformView; setView: (view: PlatformView) => void; children: ReactNode };

const groups = [
  { label: "SOCIAL INTELLIGENCE", items: [["dashboard", "Dashboard"], ["search", "Discovery"], ["explore", "People"], ["organizations", "Organizations"], ["graph", "Knowledge Graph"], ["geography", "Geography"], ["projects", "Projects"], ["analytics", "Analytics"]] },
  { label: "RELATIONSHIP INTELLIGENCE", items: [["network", "My Network"], ["interactions", "Interactions"], ["timeline", "Timeline"], ["opportunities", "Opportunities"], ["events", "Events"], ["followups", "Follow-ups"], ["assistant", "AI Assistant"]] },
  { label: "DATA OPERATIONS", items: [["integrations", "Integrations"], ["sources", "Data Sources"], ["jobs", "Ingestion"], ["quality", "Data Quality"], ["review", "Review Center"], ["audit", "Audit Logs"]] },
  { label: "VISUAL INTELLIGENCE", items: [["media", "Media Library"], ["enrollment", "Face Enrollment"], ["verification", "Face Verification"], ["capture", "Capture Studio"], ["sessions", "Visual Sessions"], ["models", "Model Management"], ["consent", "Consent Management"]] },
  { label: "SYSTEM", items: [["settings", "Settings"]] },
] as const;

export function PlatformShell({ view, setView, children }: Props) {
  const [menuOpen, setMenuOpen] = useState(false);
  const mobileItems = [["search", "⌕", "Discovery"], ["explore", "♙", "People"], ["network", "⌁", "Network"], ["media", "▧", "Visual"], ["settings", "⚙", "Settings"]] as const;
  const navigate = (nextView: string) => { setView(nextView); setMenuOpen(false); };
  return <div className="platform-shell"><button className="mobile-menu-toggle" type="button" aria-label={menuOpen ? "Cerrar menú" : "Abrir menú"} aria-expanded={menuOpen} onClick={() => setMenuOpen((open) => !open)}>{menuOpen ? "×" : "☰"}</button>{menuOpen && <button className="mobile-menu-scrim" type="button" aria-label="Cerrar menú" onClick={() => setMenuOpen(false)} /> }<aside className={`platform-sidebar ${menuOpen ? "mobile-open" : ""}`}><div className="brand-mark">◈ <span>RELATIONAL<br />INTELLIGENCE</span></div><div className="sidebar-status"><i /> LOCAL NODE 01</div><nav>{groups.map((group) => <section key={group.label}><small>{group.label}</small>{group.items.map(([key, label]) => <button key={key} className={view === key ? "active" : ""} onClick={() => navigate(key)}>{label}{["organizations", "geography", "projects", "analytics", "network", "interactions", "timeline", "opportunities", "events", "followups", "assistant", "integrations", "sources", "jobs", "quality", "review", "audit"].includes(key) && <em>SOON</em>}</button>)}</section>)}</nav><div className="sidebar-footer">● SYSTEM READY<br /><span>Ctrl + K · COMMAND PALETTE</span></div></aside><main className="platform-main">{children}</main><nav className="mobile-bottom-nav" aria-label="Navegación móvil">{mobileItems.map(([key, icon, label]) => <button key={key} className={view === key ? "active" : ""} onClick={() => navigate(key)}><span>{icon}</span><small>{label}</small></button>)}</nav></div>;
}
