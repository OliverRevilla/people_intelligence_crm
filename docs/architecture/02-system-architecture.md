# Arquitectura del sistema

## Propuesta inicial

Un monolito modular con FastAPI, workers asíncronos y dos almacenes especializados: PostgreSQL para identidad operativa, usuarios, investigaciones, auditoría y notas; Neo4j para el grafo consultable; almacenamiento de objetos para documentos y capturas. React/TypeScript consume una API versionada. Docker Compose permite reproducir el entorno local.

```mermaid
flowchart LR
 UI[React web + PWA] --> API[FastAPI modular]
 API --> PG[(PostgreSQL)]
 API --> G[(Neo4j)]
 API --> OBJ[(Object storage)]
 API --> Q[Cola + workers]
 Q --> ING[Ingesta / extracción]
 Q --> AG[Investigación y análisis]
 ING --> G
 AG --> G
 AG --> PG
```

## Evaluación tecnológica

- **Neo4j:** buen modelo de caminos, ecosistema maduro y Cypher legible; añade operación, memoria y posible coste de licencia. Es el candidato principal para el MVP.
- **PostgreSQL + tablas de aristas:** menor operación y coste, pero más complejidad para exploración profunda y consultas de caminos; opción prudente si el grafo inicial es pequeño.
- **Memgraph/ArangoDB:** alternativas válidas, pero menor alineación con el ecosistema elegido y más decisiones operativas.
- **Cytoscape.js:** adecuado para exploración rica y control visual; Sigma.js escala mejor en ciertos grafos grandes. Empezar con Cytoscape.js y abstraer el adaptador.
- **Cola:** Redis + RQ/Celery en local es suficiente; evitar Kafka y microservicios en MVP.

## Decisión recomendada

Neo4j + PostgreSQL + almacenamiento S3-compatible, desplegados localmente. Mantener repositorios y contratos desacoplados para poder migrar el grafo o el almacenamiento sin cambiar el dominio.

## Decisiones aprobadas

- Desarrollo inicial local mediante Docker Compose.
- Almacenamiento local compatible con S3 durante el desarrollo.
- Migración futura a Azure Storage Account.
- Grafo como pantalla principal de la aplicación.

La migración a Azure debe encapsularse detrás de un adaptador de almacenamiento de objetos para evitar acoplar el dominio al SDK de Azure.

