# Plan de implementación

## Reglas de trabajo

- Cada etapa entrega una vertical verificable y ejecutable localmente.
- No se añaden microservicios durante el MVP.
- Los límites del dominio se mantienen independientes de proveedores externos.
- Toda mutación relevante tiene auditoría y prueba automatizada.
- Las etapas pueden solaparse en diseño, pero la etapa siguiente no publica funcionalidad sin los criterios de aceptación de la anterior.

## Etapas y responsables

### 1. Fundación y entorno local — Arquitectura + Full-Stack

Crear estructura backend/frontend, configuración tipada, Docker Compose para PostgreSQL, Neo4j Community Edition y Redis, health checks, convenciones, CI local y pruebas mínimas.

**Salida:** `docker compose up` levanta el entorno; API y frontend tienen una pantalla de estado; secretos solo vienen de configuración local ignorada por Git.

### 2. Dominio y persistencia — Data Engineer + Backend

Implementar entidades, `RelationshipAssertion`, temporalidad, fuentes/evidencias, auditoría, repositorios, migraciones y constraints. Neo4j será inicialmente instancia única y gratuita.

**Salida:** crear, leer y versionar un hecho temporal con trazabilidad desde API y pruebas de integración.

### 3. Grafo e ingesta — Data Engineer + AI Engineer *(en curso)*

Implementar captura autorizada, hash de fuente, extracción estructurada, normalización, candidatos de identidad, propuestas y revisión humana. La consola HTTP/frontend ya permite probar fuentes, versiones y entidades; el siguiente incremento reemplaza su almacenamiento temporal por PostgreSQL y añade proyección outbox a Neo4j. Ninguna hipótesis se publica automáticamente.

**Salida:** una fuente produce propuestas reproducibles, revisables y con evidencia enlazada.

### 4. API, agentes y seguridad — AI Engineer + Security Engineer

Implementar investigaciones como jobs, límites de presupuesto/tiempo, adaptador OpenRouter, adaptador opcional Ollama, guardrails contra prompt injection, autenticación monousuario y auditoría.

**Salida:** investigación acotada, cancelable y auditable; datos privados no se envían a modelos por defecto.

### 5. Web, PWA y análisis — Full-Stack + UX

Implementar el grafo como pantalla principal, búsqueda, expansión, evidencia, línea temporal, notas privadas, reuniones, PWA y análisis bajo demanda.

**Salida:** explorar un subgrafo, distinguir estados de verificación, consultar evidencia y visualizar caminos/centralidad sin recalcular automáticamente.

## Criterio de cierre global

El MVP debe poder explicar el origen y la temporalidad de cada hecho mostrado, revertir propuestas incorrectas y ejecutar todo el flujo local con pruebas automatizadas.
