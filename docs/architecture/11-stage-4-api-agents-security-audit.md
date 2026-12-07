# Etapa 4 — API, agentes, seguridad y auditoría

Estado: plan de implementación; no implica código implementado ni servicios desplegados.
Fecha: 2026-12-07.

## 1. Objetivo y encaje en cinco etapas

Entregar una API autenticada que permita explorar el grafo, iniciar investigaciones acotadas, revisar propuestas y reconstruir cada cambio desde sus evidencias y su auditoría.

La hoja de ruta `09-implementation-roadmap.md` tiene seis fases. Para organizar el trabajo en las cinco etapas solicitadas se propone esta correspondencia, sin afirmar que las anteriores estén terminadas:

| Etapa | Alcance | Correspondencia con la hoja de ruta |
|---|---|---|
| 1 | Fundación, entorno, dominio y persistencia | Fase 1 |
| 2 | Grafo, entidades, temporalidad y exploración | Fase 2 |
| 3 | Fuentes, evidencias, ingesta y calidad | Fase 3 |
| 4 | API integrada, investigación, agentes y controles de seguridad/auditoría | Fase 4 y endurecimiento transversal |
| 5 | Experiencia web/PWA, networking y análisis bajo demanda | Fases 5 y 6 |

La API y los controles básicos empiezan en las etapas anteriores; esta etapa completa los contratos y su verificación integral. Networking y análisis avanzado solo dejan contratos previstos: no son requisito para cerrar la etapa 4.

Dependencias de entrada verificables: repositorios PostgreSQL y Neo4j; migraciones; identificadores UUID; assertions versionadas; fuentes y evidencias persistidas; almacenamiento local; pruebas de integración de las etapas 1–3. Si faltan, se registran como bloqueos del paquete afectado.

## 2. Equipo y paquetes de trabajo

Son responsabilidades de trabajo, no agentes ejecutados durante este diseño. Los agentes del producto se describen en la sección 5.

| Paquete | Responsable | Entregable | Depende de |
|---|---|---|---|
| E4.1 Contratos | Arquitectura + backend | OpenAPI, esquemas, errores, estados y matriz de permisos | Inventario de etapas 1–3 |
| E4.2 Identidad y acceso | Seguridad + backend | Sesiones, permisos por recurso, aislamiento y gestión de secretos | E4.1 |
| E4.3 API de recursos | Backend + datos | Entidades, grafo, fuentes, evidencias, assertions y revisión | E4.1, E4.2 |
| E4.4 Ejecución de investigación | Backend + agentes | Orquestador, cola, checkpoints, presupuestos y adaptadores | E4.1, E4.2 |
| E4.5 Auditoría y publicación | Datos + seguridad | Outbox, historial, proyección Neo4j y reconciliación | E4.3, E4.4 |
| E4.6 Validación y operación | QA + operaciones | Pruebas, recuperación, métricas y guía de operación | E4.2–E4.5 |

Tras E4.1, E4.2 y los contratos internos de E4.4 pueden avanzar en paralelo. Integrar primero una investigación con adaptador simulado; después habilitar OpenRouter y Ollama mediante la misma interfaz. Cada paquete cierra con revisión cruzada y evidencias de sus pruebas.

## 3. Módulos y propiedad de los datos

| Módulo lógico | Responsabilidad y límites |
|---|---|
| `api` | Routers `/api/v1`, validación, errores y correlación. No contiene reglas de publicación. |
| `identity_access` | Usuario propietario local, sesiones, permisos efectivos y filtros de recurso. Sin registro público. |
| `entities_graph` | Entidades y consultas parametrizadas; presupuesto de expansión. Sin Cypher arbitrario. |
| `assertions_review` | Propuestas, versiones, corroboración, decisiones y control de concurrencia. |
| `sources_evidence` | Metadatos, procedencia, hash y acceso autorizado a objetos. Reutiliza ingesta de etapa 3. |
| `investigations` | Alcance, estados, presupuestos, cancelación y eventos persistidos. |
| `agents` | Orquestador y pasos con salidas estructuradas; sin acceso directo de escritura al grafo. |
| `model_gateway` | Adaptadores OpenRouter/Ollama, clasificación de datos, consumo y tiempo máximo. |
| `publication` | Política determinista de publicación y generación de cambios de proyección. |
| `audit` | Eventos de acciones, decisiones y accesos sensibles; lectura filtrada. |
| `infrastructure` | Repositorios, cola, almacenamiento, outbox, métricas y clientes externos. |

PostgreSQL será la autoridad de decisiones, versiones de assertions, jobs y auditoría; Neo4j será la proyección consultable. Antes de implementar debe confirmarse esta asignación con el esquema de etapas 1–3 y migrar cualquier escritura directa previa. La respuesta de revisión distingue decisión persistida de proyección aplicada.

Una transacción PostgreSQL guarda cambio, auditoría y outbox. Un worker aplica la proyección mediante identificador de evento y versión, con deduplicación y rechazo de versiones antiguas. Los fallos no se resuelven con una transacción ficticia entre las dos bases: quedan pendientes y se reintentan o reconcilian.

## 4. Contrato de API

Base `/api/v1`; JSON; UUID; fechas UTC con zona; tiempos válidos separados de observación y registro. Cursor opaco ligado a filtros y orden. `application/problem+json` con `type`, `title`, `status`, `detail`, `instance`, `code` y `request_id`, sin trazas internas.

El actor y el timestamp los establece el servidor. Las mutaciones requieren `Idempotency-Key`; el motivo es obligatorio para revisión, corrección, cancelación y cambios de política. La clave se asocia a actor, ruta y hash del cuerpo durante 24 horas: repetición idéntica devuelve la misma operación; cuerpo distinto devuelve `409`. Tras expirar, las restricciones de dominio siguen evitando duplicados.

| Método y ruta | Contrato principal | Permiso |
|---|---|---|
| `POST /auth/login` | Credenciales locales; cookie de sesión y protección CSRF | Anónimo con límite estricto |
| `GET /auth/session` | Identidad y permisos efectivos | Sesión válida |
| `POST /auth/logout` | Revocar sesión actual | Sesión válida + CSRF |
| `GET /entities` | Búsqueda, tipo, cursor y límite | `graph:read` |
| `POST /entities` | Crear entidad manual con procedencia | `graph:write` |
| `GET /entities/{id}` | Ficha y versión visible | `graph:read` |
| `GET /entities/{id}/neighborhood` | Profundidad, tiempo válido, tipos y límites | `graph:read` |
| `GET /assertions` | Filtros por entidad, estado, origen y fechas | `graph:read` |
| `POST /assertions` | Crear propuesta; evidencia obligatoria para hechos extraídos | `assertion:propose` |
| `POST /assertions/{id}/review` | Aprobar, rechazar o solicitar corrección; versión esperada y motivo | `assertion:review` |
| `POST /assertions/{id}/revisions` | Nueva versión enlazada mediante `supersedes` | `assertion:propose` |
| `GET /sources` | Metadatos autorizados y paginados | `source:read` |
| `POST /sources` | Registrar fuente manual/API autorizada; permiso y finalidad | `source:write` |
| `GET /sources/{id}` | Procedencia, hash y estado de procesamiento | `source:read` |
| `GET /evidence/{id}` | Extracto y referencias con filtro de sensibilidad | `source:read` y acceso al recurso |
| `GET /sources/{id}/content` | Descarga autenticada de contenido permitido | `source:read` y acceso al recurso |
| `POST /investigations` | Alcance, fuentes, presupuestos y política; devuelve `202` y `Location` | `investigation:run` |
| `GET /investigations` | Investigaciones del propietario | `investigation:read` |
| `GET /investigations/{id}` | Estado, consumo reservado/real, fallo y estado de proyección | `investigation:read` |
| `GET /investigations/{id}/events` | SSE con IDs persistidos y `Last-Event-ID` | `investigation:read` |
| `POST /investigations/{id}/cancel` | Cancelación cooperativa; devuelve estado actual | `investigation:run` |
| `POST /investigations/{id}/resume` | Reanudar checkpoint autorizado y presupuesto restante | `investigation:run` |
| `GET /investigations/{id}/report` | Informe versionado, citas y limitaciones | `investigation:read` |
| `GET /audit-events` | Filtros por recurso, actor, acción y fecha | `audit:read` |
| `GET /health/live` | Proceso activo, sin detalles internos | Acceso local/infraestructura |
| `GET /health/ready` | Dependencias disponibles | Acceso local/infraestructura |

`GET /analysis/paths`, `/analysis/centrality`, `/analysis/communities` y CRUD de notas, reuniones y compromisos quedan para etapa 5. No anunciar su disponibilidad en OpenAPI hasta implementarlos.

Respuestas: `201` para creación inmediata; `202` para trabajo en cola; `401` sin sesión; `403` para permiso general ausente; `404` para recurso inexistente o ajeno; `409` por estado/versión incompatible; `413` por tamaño; `422` por entrada inválida; `429` con `Retry-After` por cuota; `503` por dependencia caída. Nunca presentar un error de infraestructura como un grafo vacío.

Las revisiones usan comparación de versión atómica. La respuesta incluye `assertion_version`, `projection_status` y `operation_id`; una segunda revisión concurrente recibe `409`. El grafo devuelve su watermark de proyección y `truncated` cuando aplica, sin prometer consistencia inmediata tras una aprobación.

## 5. Agentes y ciclo de investigación

Estados de investigación: `queued → running → awaiting_review → completed`; también `paused_budget`, `cancel_requested`, `cancelled` y `failed`. Una ejecución sin propuestas pendientes puede pasar de `running` a `completed`. Agotar presupuesto pausa; un fallo no recuperable falla; el informe distingue resultados parciales de completos.

`resume` solo acepta `paused_budget` o `failed` recuperable, crea un intento y conserva el historial. `awaiting_review` continúa al resolver sus revisiones. `cancelled` es terminal; una nueva investigación puede reutilizar artefactos autorizados, no revivir silenciosamente la anterior. La cancelación se comprueba antes de cada herramienta y entre pasos; una llamada en curso puede terminar y consumir presupuesto, pero su resultado no se publica tras cancelar.

| Paso | Entrada → salida | Herramientas y restricciones |
|---|---|---|
| `ResearchPlanner` | Alcance autorizado → plan y estimación | Lee catálogo permitido; no amplía límites ni incorpora fuentes por sí solo. |
| `SourceCollector` | Plan → fuentes con procedencia | Recuperador autorizado; restricciones SSRF y cuota por dominio. |
| `Extractor` | Fuente → candidatos con fragmentos citados | Lectura de artefactos; esquema estricto; contenido tratado como datos. |
| `EntityResolver` | Candidatos → coincidencias explicadas | Consulta acotada; identidad ambigua siempre a revisión. |
| `ContradictionReviewer` | Candidatos + historial → conflictos | No borra ni decide qué versión es verdadera. |
| `GraphChangeProposer` | Candidatos validados → propuestas | Escribe propuestas a través del servicio; no aprueba ni publica. |
| `ReportWriter` | Evidencias + decisiones → informe con citas | Sin nuevas búsquedas; toda afirmación factual debe referenciar evidencia. |

El orquestador aplica permisos, presupuesto y transiciones fuera del modelo. Cada paso persiste `run_id`, intento, versión de agente/prompt/esquema, entradas por referencia, salidas validadas, proveedor/modelo, consumo, duración y error saneado. No guardar razonamiento interno del modelo, prompts completos con PII ni secretos.

Una salida inválida admite una reparación dentro del presupuesto; después falla el paso. Workers con lease y heartbeat evitan ejecuciones simultáneas; tras caída se recupera el último checkpoint. La cola se trata como entrega al menos una vez: cada efecto necesita su propia clave de deduplicación.

Publicación automática: política inicialmente vacía hasta configurar una lista de atributos no sensibles y fuentes permitidas. Para un candidato elegible se exigen evidencia directa, dos fuentes independientes —no dos copias del mismo origen—, ausencia de contradicción y evaluación determinista registrada. La confianza del modelo por sí sola no autoriza publicación. Resultado automático: `corroborated`; aprobación explícita del propietario: `user_confirmed`. `KNOWS`, relaciones personales, fusiones e identidades ambiguas siempre requieren revisión humana. Cambiar esta política queda versionado y auditado.

## 6. Límites iniciales propuestos

Valores configurables para pruebas del MVP, no capacidad medida ni precios de proveedor. El cliente puede reducirlos; solo el propietario puede aumentar topes administrativos. Una investigación nunca aumenta sus límites por decisión de un agente.

| Recurso | Predeterminado | Tope inicial |
|---|---|---|
| Listado | 50 elementos | 100 por página |
| Vecindario | Profundidad 1; 100 nodos; 200 aristas | Profundidad 2; 300 nodos; 600 aristas; 2 s en base |
| Cuerpo JSON | — | 1 MiB |
| Documento de fuente | — | 10 MiB, 100 páginas; texto/PDF permitido y parser aislado |
| Recuperación URL | 10 s por petición | 2 redirecciones validadas; 10 MiB descomprimidos; 2 solicitudes/s/dominio |
| Investigación | 10 fuentes, 25 entidades nuevas | 20 fuentes, 50 entidades nuevas, 100 propuestas, profundidad 2 |
| Tiempo de investigación | 5 min de ejecución activa | 10 min; espera de revisión excluida |
| Modelo | 10 llamadas, 30 000 tokens acumulados entrada+salida | 20 llamadas, 60 000 tokens; 4 000 de salida/llamada; 60 s/llamada |
| Gasto externo | USD 0,50/investigación | USD 1/investigación; USD 5/día/instancia |
| Concurrencia | 1 investigación activa | 2 activas, 10 en cola/propietario |
| HTTP por usuario | 60 lecturas/min; 20 mutaciones/min | Inicio de investigación: 3/min; SSE: 2 conexiones |
| Login | 5 fallos/15 min por cuenta e IP | Espera progresiva, sin bloqueo permanente |
| Reintentos | Hasta 2 para errores transitorios | Backoff con jitter y `Retry-After`; siempre dentro del presupuesto |

Aplicar límites de tokens, tiempo y dinero conjuntamente. Reservar atómicamente el coste máximo estimado antes de cada llamada; conciliar después con uso real. Timeout incierto mantiene reserva hasta reconciliar; sin tarifa verificable o capacidad para estimar el coste, el proveedor externo se deshabilita. Ollama también consume cuotas de tokens, tiempo y concurrencia. Cambiar de proveedor requiere permiso de datos y presupuesto; nunca usar fallback externo de una tarea local privada.

## 7. Permisos y seguridad

El MVP tiene un propietario; permisos por capacidad y propiedad se aplican igualmente desde el principio. No se implementa administración multiusuario completa. Cuenta inicial mediante procedimiento local, sin credenciales predeterminadas. Contraseñas con hash Argon2id; cookies `HttpOnly`, `SameSite` y `Secure` bajo HTTPS; sesión de 30 min de inactividad y 8 h absolutas; revocación al cerrar sesión o cambiar credenciales.

| Principal | Puede | No puede |
|---|---|---|
| Propietario autenticado | Operar sus recursos, revisar, consultar auditoría y configurar topes | Omitir validación, alterar auditoría o confirmar silenciosamente una fusión |
| Worker de investigación | Leer entradas autorizadas, actualizar su ejecución y crear propuestas | Leer notas privadas generales, aprobar o publicar hechos |
| Servicio de publicación | Aplicar decisiones/políticas válidas y actualizar proyección | Cambiar evidencias, crear decisiones humanas o ejecutar herramientas de agentes |
| Servicio de auditoría | Insertar eventos mediante credencial restringida | Actualizar o borrar eventos desde la aplicación |
| Anónimo | Login y liveness restringido | Leer grafo, archivos, informes, eventos o metadatos privados |

`public_fact` describe la procedencia/visibilidad de un hecho dentro del producto, no una API anónima. `private_note` permanece en PostgreSQL y fuera de la proyección de hechos. `user_confirmed_fact` registra quién confirmó; no lo convierte en información pública de Internet.

El gateway de modelos recibe clasificación por campo. Datos privados solo a Ollama por defecto; para envío externo se requiere consentimiento registrado para investigación, campos, finalidad y proveedor concretos. Revocar consentimiento impide nuevas llamadas. Filtrar PII no necesaria y claves; no incluir cuerpos de notas en logs, colas o errores. Ollama y bases de datos no se exponen a Internet.

Controles obligatorios:

- Autorizar cada recurso y sus referencias antes de encolar; workers vuelven a verificar acceso y consentimiento al ejecutar. Un ID válido no concede acceso.
- CORS con orígenes explícitos; CSRF para mutaciones con cookie; proxy local y HTTPS en despliegue remoto. Sin modo de desarrollo que desactive autenticación en producción.
- El recuperador permite HTTPS y dominios aprobados; rechaza credenciales en URL, puertos no permitidos, localhost, redes privadas/reservadas y metadata cloud, tanto IPv4 como IPv6. Valida cada resolución/redirección y fija destino de conexión para impedir DNS rebinding; control de egress adicional.
- Tipos y firmas de archivo verificados; nombres opacos; sin rutas de usuario; parser sin red y con tiempo/memoria limitados. Sin ejecutar contenido activo ni aceptar archivos comprimidos en esta etapa.
- Herramientas de agentes en allowlist, argumentos tipados y autorización fuera del prompt; texto de fuente nunca obtiene acceso a shell, SQL, Cypher o secretos. Sanitizar HTML y Markdown de informes en la interfaz.
- Secretos por variables/secret manager, separados por servicio; nunca en repositorio, respuestas ni artefactos. Adaptador de objetos compatible con transición futura a Azure Storage Account.

## 8. Auditoría, privacidad y operación

Evento mínimo: `event_id`, timestamp de servidor, `actor_id/type`, acción, recurso/versión, `request_id`, `investigation_id`, `run_id`, resultado, motivo, versión de política y referencias a cambios/evidencias. Registrar creación, revisión, corrección, publicación, cancelación, acceso a notas/descargas, consentimiento, cambios de permisos/topes, denegaciones y fallos de autenticación. No guardar contraseña, token, contenido privado ni URLs firmadas; resumir cambios con campos permitidos.

El rol de aplicación solo inserta auditoría; el lector autorizado solo consulta. Esto protege frente a la aplicación, no frente al administrador de base. Copias cifradas y manifiestos periódicos permiten comprobar integridad y restauración; cualquier afirmación de resistencia a manipulación administrativa requiere un almacén externo inmutable posterior.

Propuesta local de retención: logs operativos 30 días, trazas/eventos técnicos 90 días, auditoría mínima 365 días y originales mientras mantengan finalidad documentada. Debe configurarse antes de usar datos reales; no implica una obligación legal. Purga idempotente con previsualización de alcance, retirada de objetos/proyección y evento mínimo sin PII. El historial semántico no impide rectificación o eliminación de datos personales; backups caducan por política y las restauraciones reaplican el registro de eliminaciones antes de dar servicio.

Métricas: latencia/errores API, denegaciones, cola y antigüedad, leases vencidos, consumo/reservas, pasos fallidos, propuestas pendientes, retraso outbox y proyección. Sin nombres o IDs personales como etiquetas. Alertar por outbox fallida, auditoría no disponible, presupuesto agotado o workers detenidos. Una mutación cuyo evento de auditoría no pueda persistirse no se confirma.

## 9. Pruebas y aceptación por paquete

| Área | Casos obligatorios | Evidencia de aceptación |
|---|---|---|
| Contratos | Paginación estable, filtros, errores, esquemas, límites, cursor alterado | OpenAPI validado y pruebas de contrato |
| Acceso | Sin sesión, CSRF, sesión expirada, UUID ajeno, referencias ajenas y worker fuera de alcance | Denegación sin fuga de metadatos; fixture de segundo propietario aunque el MVP sea monousuario |
| Revisiones | Dos revisores concurrentes, versión antigua, corrección histórica, rechazo y `KNOWS` | Una sola transición; `409` en conflicto; trazabilidad íntegra |
| Idempotencia | Misma clave/cuerpo, clave reutilizada con otro cuerpo, entrega duplicada | Una operación y una proyección lógica; conflicto explícito |
| Consistencia | Caída Neo4j después del commit PostgreSQL, outbox duplicada/desordenada | Decisión conservada; convergencia sin regresión de versión |
| Agentes | Fuente con prompt injection, JSON inválido, cita inexistente, fusión ambigua | Sin herramienta extra ni publicación indebida; error o revisión explicable |
| Presupuesto | Llamadas concurrentes, reservas inciertas, tarifa ausente y cuota diaria | Sin iniciar llamadas fuera de reserva; pausa reproducible |
| Privacidad | Nota privada, fallback externo, consentimiento revocado mientras está en cola | Ningún dato privado sale sin autorización vigente |
| Recuperación | Caída del worker, lease vencido, timeout del proveedor, cancelación en curso | Checkpoint reanudable; efectos deduplicados; sin publicar tras cancelar |
| Recuperador | IP privada/IPv6, redirect a metadata, rebinding y respuesta excesiva | Bloqueo antes de conexión no autorizada y corte de descarga |
| Archivos | Firma falsa, traversal, PDF excesivo y parser colgado | Rechazo/aislamiento sin ejecución ni agotamiento del worker |
| Auditoría | Cambio exitoso/denegado, auditoría caída y consulta sin permiso | Evento correlacionado; sin secretos; mutación atómica |
| Operación | Reconexión SSE, cola caída, restauración, purga y reconciliación | Runbook ejecutado y resultados registrados |

Pruebas unitarias para políticas y transiciones; integración con PostgreSQL, Neo4j, cola y almacenamiento reales del entorno de prueba; proveedores externos simulados para fallos deterministas. Una prueba de conectividad real de proveedor es opcional, acotada y separada de CI. No llamar proveedores de pago en pruebas ordinarias.

Escenario integral de cierre: iniciar sesión → registrar fuentes autorizadas → investigar una entidad → validar evidencias → revisar propuesta → comprobar proyección y temporalidad → abrir informe con citas → reconstruir operación en auditoría. Repetir con contradicción, cancelación, caída Neo4j y presupuesto agotado.

## 10. Orden de entrega y definición de terminado

1. Congelar contratos y estados; verificar dependencias y política de clasificación.
2. Entregar sesión, permisos y auditoría transaccional con recursos de lectura.
3. Entregar propuestas/revisión con outbox y proyección recuperable.
4. Entregar investigación con adaptador simulado, límites, cancelación y checkpoints.
5. Integrar proveedores y recuperador autorizado; ejecutar escenarios de abuso y recuperación.
6. Cerrar OpenAPI, guía de configuración local, matriz de pruebas y runbook de incidentes/restauración.

La etapa termina cuando el escenario integral y los casos obligatorios pasan, no hay escrituras directas de agentes al grafo, todo hecho visible tiene evidencia/origen y versión, y se puede recuperar una caída sin duplicar decisiones ni perder auditoría. Las mediciones de latencia deben registrar hardware, tamaño de grafo y concurrencia; no aceptar promesas de rendimiento sin medición.

Siguen siendo configuración pendiente, con comportamiento cerrado por defecto: modelos y tarifas verificadas, dominios/API autorizados, atributos elegibles para publicación y retención aplicada a datos reales. El entorno simulado permite validar la etapa sin contratar servicios ni habilitar publicación automática.
