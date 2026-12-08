import { normalizeGraph, neighbors, personResults } from "./graphModel";

const graph = normalizeGraph({ version: "1", nodes: [{ id: "a", canonical_name: "bot-alma", entity_type: "Person" }, { id: "b", canonical_name: "bot-lumen-labs", entity_type: "Organization" }], edges: [{ id: "e", source: "a", target: "b", relation_type: "fundó", origin: "documentary", status: "user_confirmed", confidence: 0.98 }] });

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

/** Lightweight contract checks; a future Vitest setup can call this function directly. */
export function runGraphModelTests(): void {
  assert(normalizeGraph({ nodes: graph.nodes, edges: [...graph.edges, { ...graph.edges[0], id: "orphan", target: "missing" }] }).edges.length === 1, "orphan edge was not removed");
  assert(neighbors(graph, "a").length === 1, "neighbor lookup is not bidirectional");
  assert(personResults(graph, "a")?.relations[0].related_name === "bot-lumen-labs", "relation label is missing");
}
