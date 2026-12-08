import { GraphContract, personResults } from "./graphModel";

const colors: Record<string, string> = { Person: "#36d9c0", Organization: "#f5b85c", Project: "#b184ff" };

export function GraphVisualization({ graph, selectedId, onSelect }: { graph: GraphContract; selectedId?: string; onSelect?: (id: string) => void }) {
  const selected = selectedId ?? graph.nodes.find((node) => node.entity_type === "Person")?.id;
  const result = selected ? personResults(graph, selected) : null;
  const related = result?.relations ?? [];
  return <section aria-label="Grafo de relaciones" style={{ background: "#081416", border: "1px solid #26383d", color: "#d7e8e6", minHeight: 360, padding: 20 }}>
    <div style={{ display: "flex", justifyContent: "space-between", letterSpacing: ".12em", fontSize: 11 }}><span>GRAFO DE RELACIONES / PERSONA</span><span style={{ color: "#72e5c1" }}>{graph.nodes.length} NODOS · {graph.edges.length} RELACIONES</span></div>
    <div style={{ position: "relative", height: 260, maxWidth: 720, margin: "20px auto" }}>
      <div style={{ position: "absolute", inset: "15% 25%", border: "1px solid #24534f", borderRadius: "50%" }} />
      {related.slice(0, 8).map((relation, index) => { const angle = (index / Math.max(related.length, 1)) * Math.PI * 2; const x = 50 + Math.cos(angle) * 38; const y = 50 + Math.sin(angle) * 36; const node = graph.nodes.find((item) => item.id === (relation.source === selected ? relation.target : relation.source)); if (!node) return null; return <button key={relation.id} onClick={() => onSelect?.(node.id)} title={`${relation.relation_type} · ${node.canonical_name}`} style={{ position: "absolute", left: `${x}%`, top: `${y}%`, transform: "translate(-50%, -50%)", border: `1px solid ${colors[node.entity_type] ?? "#7d9295"}`, background: "#0c2022", color: colors[node.entity_type] ?? "#d7e8e6", borderRadius: 999, padding: "11px 14px", cursor: "pointer", fontSize: 10 }}>{node.canonical_name}</button>; })}
      <div style={{ position: "absolute", left: "50%", top: "50%", transform: "translate(-50%, -50%)", border: "2px solid #72e5c1", boxShadow: "0 0 25px #1d9f8d66", background: "#123a39", borderRadius: 999, padding: "22px 18px", textAlign: "center", minWidth: 110 }}>{result?.entity.canonical_name ?? "SIN SELECCIÓN"}</div>
    </div>
    <div style={{ display: "flex", gap: 16, flexWrap: "wrap", borderTop: "1px solid #26383d", paddingTop: 12, fontSize: 10 }}>{Object.entries(colors).map(([type, color]) => <span key={type} style={{ color }}>● {type.toUpperCase()}</span>)}</div>
  </section>;
}
