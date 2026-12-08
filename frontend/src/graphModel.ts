export type GraphEntity = {
  id: string;
  canonical_name: string;
  entity_type: string;
  created_at?: string;
};

export type GraphEdge = {
  id: string;
  source: string;
  target: string;
  relation_type: string;
  origin: string;
  status: string;
  confidence?: number | null;
  source_name?: string;
  target_name?: string;
};

export type GraphContract = { version: "1"; nodes: GraphEntity[]; edges: GraphEdge[] };

export function normalizeGraph(input: Partial<GraphContract>): GraphContract {
  const nodes = input.nodes ?? [];
  const ids = new Set(nodes.map((node) => node.id));
  return {
    version: "1",
    nodes,
    edges: (input.edges ?? []).filter((edge) => ids.has(edge.source) && ids.has(edge.target)),
  };
}

export function neighbors(graph: GraphContract, entityId: string): GraphEntity[] {
  const ids = new Set(
    graph.edges.flatMap((edge) =>
      edge.source === entityId ? [edge.target] : edge.target === entityId ? [edge.source] : [],
    ),
  );
  return graph.nodes.filter((node) => ids.has(node.id));
}

export function personResults(graph: GraphContract, entityId: string) {
  const entity = graph.nodes.find((node) => node.id === entityId);
  if (!entity) return null;
  const relations = graph.edges
    .filter((edge) => edge.source === entityId || edge.target === entityId)
    .map((edge) => ({
      ...edge,
      direction: edge.source === entityId ? "outgoing" : "incoming",
      related_name: edge.source === entityId ? edge.target_name : edge.source_name,
    }));
  return { entity, relations, neighbor_count: new Set(relations.map((edge) => edge.related_name)).size };
}
