# People Intelligence CRM

Plataforma personal de inteligencia relacional basada en un grafo histórico de conocimiento.

## Implementación por etapas

1. **Fundación y entorno local** — estructura del monorepo, configuración, Docker Compose, variables de entorno, calidad y pruebas base.
2. **Dominio y persistencia** — entidades, afirmaciones temporales, PostgreSQL, Neo4j Community Edition y auditoría.
3. **Grafo e ingesta** — fuentes, evidencias, normalización, resolución de identidades y flujo de revisión.
4. **API, agentes y seguridad** — FastAPI, trabajos asíncronos, OpenRouter/Ollama, permisos y guardrails.
5. **Web, PWA y análisis** — grafo como pantalla principal, experiencia móvil y análisis estructural bajo demanda.

La especificación arquitectónica está en [`docs/architecture/`](docs/architecture/).
