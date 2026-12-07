# Diseño inicial de API

Base: `/api/v1`, JSON, UUIDs, paginación por cursor y errores `problem+json`.

## Recursos

- `GET/POST /entities`, `GET /entities/{id}`, `GET /entities/{id}/neighborhood`
- `GET/POST /assertions`, `POST /assertions/{id}/review`
- `GET/POST /sources`, `GET /evidence/{id}`
- `GET/POST /investigations`, `GET /investigations/{id}/events`, `POST /investigations/{id}/cancel`
- `GET /analysis/paths`, `GET /analysis/centrality`, `GET /analysis/communities`
- `GET/POST /meetings`, `GET/POST /notes`, `GET/POST /commitments`

Las mutaciones incluyen `idempotency_key`, actor, timestamp y motivo. Las consultas de grafo aceptan límites de profundidad, nodos y tiempo; nunca exponen consultas Cypher arbitrarias.

