import { GraphContract, personResults } from "./graphModel";

export function PersonResults({ graph, entityId }: { graph: GraphContract; entityId?: string }) {
  const data = entityId ? personResults(graph, entityId) : null;
  if (!data) return <aside aria-label="Resultados de persona"><strong>SELECCIONA UNA PERSONA</strong><p>Elige un nodo para revisar sus relaciones y señales.</p></aside>;
  return <aside aria-label={`Resultados de ${data.entity.canonical_name}`} style={{ border: "1px solid #26383d", padding: 18, background: "#0a1113", color: "#d7e8e6" }}><small style={{ color: "#72e5c1", letterSpacing: ".12em" }}>{data.entity.entity_type.toUpperCase()}</small><h2 style={{ margin: "10px 0" }}>{data.entity.canonical_name}</h2><p>{data.neighbor_count} conexiones · {data.relations.length} assertions</p><div>{data.relations.map((relation) => <div key={relation.id} style={{ borderTop: "1px solid #26383d", padding: "10px 0", display: "flex", justifyContent: "space-between", gap: 10 }}><span>{relation.relation_type}</span><strong>{relation.related_name ?? "Entidad relacionada"}</strong><small>{Math.round((relation.confidence ?? 0) * 100)}%</small></div>)}</div></aside>;
}
