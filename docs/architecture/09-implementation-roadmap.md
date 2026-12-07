# Hoja de ruta

## Plan de ejecución en cinco etapas

La división original de abajo se conserva como referencia de alcance. El [diseño de la etapa 3](11-stage-3-graph-evidence-ingestion.md) propone su correspondencia con cinco etapas y detalla grafo, evidencias e ingesta: dependencias, contratos, revisión, paquetes del equipo y pruebas. Es un plan de implementación; no acredita funcionalidades implementadas.

## Fases

1. **Fundación:** dominio, PostgreSQL, Neo4j, Docker Compose, migraciones, autenticación local y auditoría.
2. **Grafo:** entidades, assertions temporales, fuentes/evidencias, búsqueda y exploración.
3. **Calidad:** ingesta manual, resolución de identidades, revisión y deduplicación.
4. **Investigación:** jobs, límites, extracción, propuestas y reportes trazables.
5. **Frontend, networking y análisis:** React/TypeScript, grafo como pantalla principal, contactos, reuniones, notas, compromisos, PWA, caminos, centralidad y comunidades bajo demanda. Diseño y entregables en [11-stage-5-frontend-pwa-analysis.md](11-stage-5-frontend-pwa-analysis.md).

Cada fase debe tener pruebas de dominio, API, integración de persistencia y casos de seguridad. La etapa 5 consolida las fases originales de networking y análisis e incorpora la entrega del frontend; se divide en cinco hitos internos. Las estimaciones deben revisarse por hito según contratos y capacidad del equipo, sin asumir que esta consolidación reduce el esfuerzo.

## Criterio de aceptación transversal

Todo hecho mostrado debe poder responder quién lo creó, cuándo fue válido, cuándo se observó, qué evidencia lo respalda y qué cambió después.

