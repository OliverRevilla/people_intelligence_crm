# Etapa 3: grafo, evidencias e ingesta

Estado: diseño de implementación, 2026-12-07. No implica código implementado.

## 1. Encaje en cinco etapas

La hoja de ruta original contiene seis fases. Para ejecutar la división en cinco etapas solicitada, se propone esta correspondencia, conservando su alcance:

| Etapa | Resultado | Correspondencia con la hoja original |
| --- | --- | --- |
| 1. Fundación | Entorno local, persistencia, migraciones y configuración | Fundación técnica |
| 2. Acceso y contratos base | Autenticación, autorización por recurso, auditoría, API y jobs | Resto de Fundación y preparación de Investigación |
| 3. Grafo, evidencias e ingesta | Captura manual → revisión → grafo trazable | Grafo + Calidad |
| 4. Investigación y análisis | Agentes con presupuesto, reportes, caminos y métricas | Investigación + Análisis |
| 5. Networking y PWA | Contactos, reuniones, notas, compromisos y móvil | Networking |

Este documento detalla únicamente la etapa 3. En el repositorio revisado existen documentos de arquitectura y README; las etapas previas no se consideran implementadas por estar descritas.

Referencias: [esquema](03-knowledge-graph-schema.md), [ingesta](04-data-ingestion.md), [API](06-api-design.md), [UX](07-web-mobile-ux.md), [seguridad](08-security-privacy.md), [hoja original](09-implementation-roadmap.md) y [aprobaciones](10-open-decisions.md).

## 2. Alcance y dependencias de entrada

Entregar un recorrido completo: registrar una fuente autorizada, conservar su versión, extraer evidencia, proponer entidades y relaciones, revisar y explorar hechos publicados con fechas e historial.

Entradas necesarias de las etapas 1–2: PostgreSQL y Neo4j Community disponibles; almacenamiento local compatible con S3; migraciones ejecutables; actor autenticado; autorización por propietario; auditoría; workers y manejo de configuración. Si falta alguna, crear una tarea bloqueante con responsable antes de comenzar las tareas que dependan de ella.

Incluye texto manual, archivos TXT/PDF con texto y referencias URL introducidas por el usuario. Para esta etapa las URL son referencias: no se descargan automáticamente. Un PDF sin texto produce `needs_manual_input`; OCR y conectores API específicos pasan a la etapa 4. Se conservan puertos para parsers y recolectores futuros. No se necesita un modelo externo para aprobar esta etapa.

No incluye investigación autónoma, extracción con LLM, scraping, métricas globales, notas privadas ni sincronización móvil. La interfaz de grafo sí incluye búsqueda, expansión y revisión.

## 3. Decisiones de consistencia y dominio

### Registro y proyección

PostgreSQL será el registro canónico de entidades, fuentes, evidencias, afirmaciones, decisiones y versiones. Neo4j contendrá la proyección de lectura para explorar el grafo. Esto concreta la separación del documento 02 y evita escrituras dobles sin recuperación.

Una transacción PostgreSQL guarda el cambio, la auditoría y un evento outbox. Un worker aplica el evento idempotentemente en Neo4j y registra su entrega. Nunca se mantiene una transacción distribuida. La API diferencia aprobación de disponibilidad en el grafo mediante `projection_status` y `projection_version`.

Neo4j conserva nodos `RelationshipAssertion` auditables y aristas de exploración con `assertion_id`. Solo las afirmaciones publicadas y vigentes en el tiempo de consulta entran en el vecindario predeterminado. Propuestas e historial se consultan con filtros explícitos. Las aristas paralelas conservan su assertion: no se colapsan afirmaciones distintas como si fueran una sola prueba.

### Contratos de datos

UUID para identidad; fechas de sistema en UTC/RFC 3339; fechas del mundo ISO 8601 con precisión explícita (`day`, `month`, `year`, `unknown`). No convertir fechas parciales en días ciertos. Los rangos se interpretan como `[valid_from, valid_to)`; extremos nulos significan desconocidos o abiertos, no prueba de vigencia. La consulta temporal indica si incluye hechos de fecha desconocida.

Todos los recursos tienen `id`, `owner_id`, `created_at`, `updated_at` y `version`. Los campos de autoría y propietario se derivan del contexto autenticado, nunca del cuerpo del cliente.

| Recurso | Campos específicos y restricciones |
| --- | --- |
| Entity | `type`, `canonical_name`, `aliases`, `status=proposed/active/merged/archived`, `merged_into_id?`. Tipos iniciales: Person, Organization, Institution, Project, Position, Event, Topic y Location. Location completa el extremo de LOCATED_IN ausente en el esquema inicial. |
| Source | `kind=manual_text/file/url_reference`, `title`, `original_url?`, `permission_basis`, `license?`, `retention_policy_id`. Identifica la fuente lógica. |
| SourceVersion | `source_id`, `content_sha256?`, `object_key?`, `media_type`, `byte_size`, `accessed_at`, `captured_at`, `extractor_version?`, `availability`, `independence_group_id`. Inmutable; una URL sola no tiene contenido verificado. |
| Evidence | `source_version_id`, `quote`, `locator`, `quote_sha256`, `extraction_run_id`, `verification_status=unverified/verified/invalid`, `verified_by?`, `verified_at?`. Sin contenido original o localizador verificable no puede respaldar publicación automática. |
| Assertion | `subject_id`, `predicate`, `object_id?`, `attribute_key?`, `value?`, `valid_from/to`, `date_precision`, `observed_at?`, `recorded_at`, `origin=user/extractor`, `visibility=public_fact/user_confirmed_fact`, `verification_status`, `publication_status`, `confidence?`, `confidence_method?`, `supersedes?`, `revision`. Exactamente un objeto relacional o un atributo tipado. |
| AssertionEvidence | `assertion_id`, `evidence_id`, `stance=supports/refutes/context`. Solo `supports` respalda publicación. |
| ReviewDecision | `target_id`, `target_type`, `action`, `reason`, `actor_id`, `expected_version`, `policy_version?`, `created_at`. Append-only. |
| IngestionRun | `source_version_id`, `pipeline_version`, `status`, `stage`, `attempt`, `error_code?`, `counts`, `started_at?`, `finished_at?`. |
| OutboxEvent | `event_id`, `aggregate_id`, `aggregate_version`, `event_type`, `schema_version`, `payload`, `delivery_status`, `attempts`. |

El localizador de evidencia usa `page` (base 1) y offsets del texto extraído para PDF; para texto, offsets `[start,end)` en puntos de código Unicode. Se conserva el texto normalizado y la versión del extractor a la que pertenecen los offsets. Un fragmento pegado de una URL se registra como captura manual, sin atribuirle una descarga verificada.

`confidence` no equivale a verdad ni autoriza publicación por sí sola. Los atributos visibles como hechos también requieren assertions; `canonical_name` es una etiqueta operativa y su evidencia se consulta mediante una assertion de atributo cuando se presenta como hecho verificado.

### Relaciones y temporalidad

El catálogo de predicados es cerrado y versionado. WORKS_FOR y MEMBER_OF conectan Person con Organization/Institution; HELD_POSITION conecta Person con Position; PARTICIPATES_IN conecta Person/Organization/Institution con Project/Event; ATTENDED_EVENT termina en Event; LOCATED_IN termina en Location. KNOWS conecta personas y es simétrica; COLLABORATES_WITH, AFFILIATED_WITH y RELATED_TO requieren pares permitidos explícitos en el catálogo. Un predicado sin regla válida se rechaza, no se convierte en Cypher dinámico.

Los predicados simétricos normalizan el orden de extremos para deduplicación. Dos afiliaciones coincidentes no generan KNOWS. Una fecha final nueva crea una revisión que reemplaza la anterior. Un intervalo inválido se rechaza; un intervalo desconocido se conserva como tal.

La duplicación exacta se detecta por extremos canónicos, predicado/atributo, valor normalizado e intervalo con precisión. Las evidencias adicionales se vinculan con auditoría y nueva versión del agregado; no generan automáticamente otro hecho. Afirmaciones con fechas distintas se mantienen hasta revisión. La exclusividad temporal depende del predicado: dos empleadores simultáneos no constituyen por sí solos una contradicción.

## 4. Flujo de ingesta y recuperación

1. Autorizar al actor y validar tamaño, tipo real y permiso de la fuente. Límites iniciales configurables: 20 MiB por archivo y 200 páginas por PDF; rechazar archivos cifrados o incompatibles con error claro.
2. Subir a una clave temporal y calcular SHA-256 en el servidor. Tras confirmar integridad, registrar SourceVersion y evento de ingesta en una transacción PostgreSQL. Una carga fallida nunca queda como versión lista; reconciliar objetos huérfanos después de un período de gracia de 24 horas.
3. El worker reclama la ejecución mediante lease; extrae texto sin ejecutar contenido activo, con timeout y límites de memoria. Registra versión del parser, hash y artefactos. Los binarios no confiables se procesan en un proceso/contenedor aislado, sin red ni secretos del backend.
4. Crear evidencias candidatas mediante selección manual de fragmentos y validar sus localizadores contra el texto guardado. El parser entrega texto, no hechos aceptados. La API permite proponer entidades y assertions desde esas evidencias.
5. Normalizar nombres y buscar candidatos de identidad con señales explicables. Nombre idéntico produce como máximo `possible_match`. Solo un identificador estable y verificado puede proponer `match`; toda fusión requiere revisión humana en esta etapa.
6. Detectar duplicados y conflictos; construir una propuesta de cambio versionada. Identidad sin resolver bloquea publicación y mantiene la propuesta visible en la bandeja.
7. Revisar o evaluar la política automática; guardar decisión, cambios y outbox atómicamente. El worker proyecta; la interfaz muestra estado pendiente hasta confirmar entrega.

Estados de ejecución: `queued → running → awaiting_review/completed`; `running → needs_manual_input/failed/cancelled`. `awaiting_review → completed` cuando todas las propuestas están resueltas. `completed` significa que terminó el procesamiento, no que todo fue aprobado ni proyectado. `retry` crea un intento vinculado y conserva el anterior. Un lease vencido permite retomar con checkpoints. Cancelar impide nuevos resultados; no revierte hechos ya aprobados.

Clave lógica de procesamiento: `(owner_id, source_version_id, pipeline_version)`. Eventos y entregas admiten repetición. Hasta cinco reintentos de errores transitorios con backoff y jitter; errores de formato van a intervención manual; agotamiento va a cola de fallos visible. El reintento manual conserva el mismo evento lógico.

La proyección usa `event_id` y versión de agregado: ignora repeticiones, difiere eventos fuera de orden y recupera huecos desde PostgreSQL. Correcciones y fusiones actualizan el agregado completo, no parches que dependan de un orden implícito. Una reconstrucción en proyección separada compara conteos, versiones y referencias antes de cambiar la lectura. Neo4j caído no pierde aprobaciones; se informa la demora y se permite leer decisiones desde PostgreSQL.

## 5. Revisión, publicación y correcciones

Separar `verification_status` del documento 03 (`unreviewed`, `proposed`, `corroborated`, `user_confirmed`, `rejected`, `superseded`) de `publication_status` (`draft`, `pending_review`, `published`, `withdrawn`).

| Acción | Condiciones | Resultado |
| --- | --- | --- |
| Enviar a revisión | Extremos válidos, evidencia vinculada y esquema válido | `proposed/pending_review`; conflictos visibles |
| Aprobar | Versión esperada vigente, identidades resueltas, evidencia válida, sin conflicto pendiente | `user_confirmed/published`, actor y motivo auditados |
| Corroborar automáticamente | Regla permitida, dos fuentes independientes verificadas y sin bloqueos | `corroborated/published`, identidad del evaluador y versión de política |
| Rechazar | Motivo obligatorio | `rejected/withdrawn`; nunca se destruye la evidencia |
| Solicitar corrección | Motivo y campos afectados | Sigue pendiente con tarea de corrección; no se publica |
| Reemplazar | Nueva assertion y decisión explícita sobre la anterior | Nueva versión publicada; anterior `superseded/withdrawn` en la misma transacción |
| Retirar | Motivo obligatorio | Publicación retirada, historial y decisión conservados |

La pantalla de revisión presenta sujeto/objeto y candidatos de identidad; fechas; afirmación propuesta; fragmentos y acceso al original autorizado; fuentes y su independencia; conflictos; y diferencia con la versión anterior. Aprobar, rechazar, corregir y fusionar son acciones separadas. No se permite aprobar en lote casos bloqueados.

La confirmación directa del usuario puede respaldar una relación personal: debe registrarse como fuente manual y evidencia, con `user_confirmed_fact`; no se convierte en hecho público corroborado. Una simple coincidencia de nombres nunca sirve de evidencia relacional.

La política automática inicial se limita a atributos `official_website` de Organization/Institution, con dos fuentes independientes, evidencia verificada, identidad resuelta y ausencia de conflictos. Dos páginas del mismo editor o que reproducen la misma fuente cuentan como una sola; independencia desconocida bloquea automatización. Otros atributos, relaciones, KNOWS, fusiones e identidades ambiguas requieren revisión humana. Así se concreta la aprobación de automatización de bajo riesgo sin inventar umbrales de confianza.

Las fusiones muestran el conjunto afectado y referencias, usan bloqueo optimista y exigen motivo. Conservan los UUID originales como alias de identidad, reasignan la resolución canónica y mantienen procedencia original. Una fusión que cree autoaristas o incompatibilidades queda bloqueada hasta resolverlas. Deshacer una fusión es una nueva operación revisada; no borra decisiones anteriores.

## 6. Contratos de API y eventos

Base `/api/v1`. Contratos a formalizar en OpenAPI antes de implementar. Todas las lecturas y mutaciones se autorizan por propietario; un UUID ajeno devuelve 404. Nunca se aceptan Cypher, nombres de etiquetas ni predicados arbitrarios del cliente.

En mutaciones usar cabecera `Idempotency-Key`, actor del servidor y `reason` cuando exista decisión. Esta cabecera concreta el campo lógico `idempotency_key` del documento 06. Guardar clave, hash del cuerpo y resultado durante al menos 24 horas por actor+ruta; repetición idéntica devuelve el resultado original, cuerpo distinto devuelve 409. Las claves lógicas de ingesta y los IDs de evento siguen evitando duplicados tras ese plazo.

Ediciones y revisiones requieren `expected_version`; una carrera produce 409 con la versión actual. Errores `application/problem+json`: `type`, `title`, `status`, `detail`, `instance`, `code`, `request_id`, `field_errors?`. No exponer rutas de objetos ni secretos.

| Operación | Entrada principal | Salida y comportamiento |
| --- | --- | --- |
| POST /sources | Metadatos, permiso y tipo | 201 con Source; URL de referencia sin descarga |
| POST /sources/{id}/versions | Multipart con archivo o texto y metadatos | 201 con versión y hash comprobados; 413 tamaño, 415 tipo no soportado |
| POST /ingestions | `source_version_id`, `pipeline_version` | 202 con `run_id`, `status_url`; referencia sin contenido devuelve 422 |
| GET /ingestions/{id} | — | Estado, etapa, contadores, fallos y propuestas; sin trazas sensibles |
| POST /ingestions/{id}/retry o /cancel | `expected_version`, motivo | 202 con nuevo intento o cancelación solicitada |
| POST /evidence | Versión, cita, localizador | 201; valida coincidencia del fragmento; 422 si no coincide |
| GET /evidence/{id} | — | Cita, localizador, procedencia, disponibilidad y referencias a assertions |
| GET /sources/{id}/versions/{version_id}/content | — | Acceso autorizado al original; URL firmada de cinco minutos o streaming |
| POST /entities | Tipo, nombre y alias | 201 como propuesta; coincidencias candidatas visibles |
| GET /entities | `q`, `type`, `cursor`, `limit` | Búsqueda paginada, máximo 100 resultados por página |
| POST /assertions | Extremos o atributo, fechas y evidencias | 201 como propuesta; 422 para esquema inválido |
| GET /assertions/{id} y GET /assertions | ID o filtros por entidad/estado | Revisión, evidencias, conflictos, historial y estado de proyección |
| GET /reviews | Estado, tipo, cursor, límite | Bandeja de propuestas, contradicciones y fusiones |
| POST /assertions/{id}/review | `action`, `reason`, `expected_version`, corrección/reemplazo si aplica | 200 con decisión y `projection_status=pending`; 409 carrera, 422 bloqueo de dominio |
| POST /entities/merge-proposals | IDs, canónico, motivo y versiones | 201 propuesta con impacto; no fusiona por crearla |
| POST /merge-proposals/{id}/review | Aprobar/rechazar, motivo, versión | 200 con decisión y proyección pendiente si aplica |
| GET /entities/{id}/neighborhood | `depth`, `max_nodes`, `max_edges`, `valid_at?`, `include_unknown_dates`, `include_history` | Nodos, aristas, estados, versión y truncamiento explícito |

Vecindario predeterminado: profundidad 1, máximo 100 nodos y 200 aristas. Límites duros: profundidad 2, 300 nodos, 600 aristas y timeout de consulta de 2 segundos. Salida: `nodes`, `edges` con `assertion_id`, `truncated`, `truncation_reason?`, `projection_version`, `projection_lag_ms`, `next_cursor?`. Un cursor fija filtros y versión; si caduca o cambia la proyección se solicita reiniciar la exploración. No prometer exhaustividad si se alcanzó un límite.

Los nodos de hechos del grafo tienen acceso al detalle de evidencia y al historial; la vista distingue propuesta, hecho público y confirmación personal con texto/forma además de color. Incluir tabla accesible equivalente y estado vacío, cargando, fallo y proyección pendiente. No mostrar evidencia o relaciones de otro propietario al expandir.

Eventos mínimos: `source.version_registered.v1`, `ingestion.finished.v1`, `assertion.published.v1`, `assertion.withdrawn.v1`, `entity.merged.v1`. Sobre común: `event_id`, `owner_id`, `aggregate_id`, `aggregate_version`, `occurred_at`, `schema_version`, `correlation_id`, `causation_id`, `payload`. El payload contiene IDs y datos necesarios para la proyección; documentos y notas privadas no viajan en eventos. El tipo de evento de publicación solo puede emitirse después de la decisión persistida.

## 7. Trabajo del equipo y orden de ejecución

Son responsabilidades propuestas, no asignaciones a personas ni trabajo ya ejecutado. Cada paquete se entrega con contrato y verificación antes del siguiente dependiente.

| Paquete | Responsable | Dependencias | Entregable verificable |
| --- | --- | --- | --- |
| E3-01 | Arquitectura + backend | Etapas 1–2 | OpenAPI, catálogo de predicados, estados, decisiones de registro/proyección y fixtures consensuados |
| E3-02 | Datos | E3-01 | Migraciones PostgreSQL, constraints Neo4j, índices por propietario/ID, unicidad y versiones; ensayo de migración/reconstrucción |
| E3-03 | Backend de ingesta | E3-02 | Adaptador de objetos, versiones inmutables, texto/PDF, validación de evidencia, jobs idempotentes y recuperación de cargas |
| E3-04 | Backend de dominio | E3-02; integrar E3-03 | Propuestas, candidatos de identidad, deduplicación, conflictos, revisión, política automática y fusiones |
| E3-05 | Datos + backend | E3-04 | Outbox, proyección, reintentos, retirada y reconstrucción validada |
| E3-06 | Frontend | E3-01 para mocks; E3-03–05 para integración | Grafo principal, tabla, fuentes/evidencias, bandeja y comparación de cambios con control de versión |
| E3-07 | QA + revisión de seguridad | Desde E3-01; cierre tras E3-06 | Suite de aceptación, fallos inducidos, informe de límites y recorrido integrado reproducible |

Secuencia crítica: E3-01 → E3-02 → E3-03/04 → E3-05 → integración E3-06 → cierre E3-07. Frontend y QA pueden trabajar con fixtures aprobados desde E3-01. No se estima duración hasta comprobar las dependencias de entrada.

## 8. Pruebas y criterios de aceptación

Fixtures sintéticos: dos personas homónimas, dos organizaciones, una posición, un evento, una ubicación, dos fuentes independientes, una copia sindicada, texto, PDF con texto, PDF escaneado, fuente contradictoria y un segundo propietario. No usar datos personales reales para pruebas.

| Nivel | Casos y resultado esperado |
| --- | --- |
| Dominio | Intervalos abiertos/parciales e inválidos; extremos compatibles; KNOWS sin inferencia por afiliación; confianza alta sin permiso de publicar; atributos y relaciones siguen las mismas reglas de evidencia. |
| Evidencia | Hash estable, fragmento/localizador coincidentes, páginas base 1, Unicode, evidencia refutadora que no cuenta como soporte y URL sola que no corrobora. |
| Identidad y calidad | Homónimos separados; solo nombre no fusiona; simetría y duplicados normalizados; duplicado suma soporte; fechas distintas se conservan; puestos simultáneos no crean falso conflicto. |
| Revisión | Rechazo preserva historial; aprobación bloqueada por conflicto; corrección crea revisión; dos revisores concurrentes producen un éxito y un 409; sustitución retira la anterior atómicamente. |
| Automatización | Solo atributo permitido y dos fuentes independientes publican; copia sindicada cuenta una vez; independencia desconocida, evidencia inválida, relación personal o identidad ambigua bloquean. |
| API | OpenAPI y ejemplos; idempotencia idéntica/distinta; paginación sin fugas; archivos incompatibles; errores sin secretos; actor falsificado ignorado/rechazado. |
| Persistencia real | PostgreSQL, Neo4j Community y almacenamiento local en entorno de pruebas: caída tras commit y antes de proyección, entrega repetida, eventos fuera de orden, lease vencido y reintentos agotados. Sin perder decisiones ni duplicar aristas. |
| Objetos y retención | Fallo antes/después de subir, reconciliación de huérfanos, contenido alterado detectado; expiración y borrado autorizado retiran el objeto y marcan evidencia no disponible sin citas huérfanas silenciosas. |
| Seguridad | Propietario B no lee IDs, evidencia, contenido ni expansiones de A; PDF activo no ejecuta; archivo enorme se rechaza; URL introducida no genera solicitudes de red; nombres maliciosos no alteran Cypher; permisos del contenido firmado caducan. |
| UI/E2E | Texto/PDF → fragmento → propuesta → revisión → grafo → evidencia original; hipótesis fuera del grafo predeterminado; corrección e historial; navegación por teclado y tabla equivalente. |
| Recuperación y rendimiento | Reconstruir la proyección y comparar IDs/versiones/publicados; límites devuelven truncamiento. Con 10.000 entidades y 50.000 assertions sintéticas, objetivo p95 ≤2 s para vecindario de un salto; documentar hardware, concurrencia y mediciones. |

Retención se configura por fuente antes de capturar. Hasta definir plazos específicos, no ejecutar borrados automáticos de fuentes publicadas. La inmutabilidad impide editar originales, pero no impide su eliminación autorizada. Tras retirar una fuente, invalidar evidencias afectadas, reevaluar soportes y retirar de publicación los hechos que queden sin respaldo; conservar solo auditoría mínima permitida, sin texto eliminado. Esta operación debe ser reanudable y emitir eventos de retirada.

Cierre de etapa: recorrido integrado aprobado; cada hecho publicado tiene actor, fecha válida o desconocida explícita, observación, evidencia y decisión; ningún caso bloqueado se publica; caída de Neo4j se recupera sin pérdida; pruebas de aislamiento y concurrencia pasan; documentación de operación incluye reintentos, cola de fallos y reconstrucción. Objetivo local: proyección visible en menos de cinco segundos en el 95% de cambios sin fallos, medido bajo la misma carga declarada; si no se cumple, registrar el resultado y corregir antes del cierre.

## 9. Decisiones propuestas para implementar

Este diseño concreta decisiones que los documentos previos no fijaban: PostgreSQL canónico con outbox; Location como entidad; assertions para atributos; política automática inicial restringida a URL oficial; URL sin descarga automática en etapa 3; catálogo temporal y separación de verificación/publicación. Deben registrarse como decisiones técnicas al iniciar E3-01 y reflejarse en los documentos 02, 03, 04 y 06 cuando sus contratos se estabilicen. No cambian los proveedores aprobados ni requieren servicios de pago para validar la etapa.
