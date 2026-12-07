# Etapa 5 — Frontend React/TypeScript, PWA y análisis estructural

Estado: diseño accionable; sin implementación. Fecha: 2026-12-07.

## Objetivo y alcance

Entregar una aplicación web centrada en el grafo, con evidencia y temporalidad consultables, análisis estructural bajo demanda y una PWA móvil para consulta y seguimiento de contactos. Esta etapa reúne la experiencia visual de exploración, networking y análisis de las fases originales 5 y 6. No presupone que las etapas anteriores estén implementadas: al revisar el repositorio solo se encontró documentación de arquitectura.

Base: documentos 01–10, especialmente esquema de grafo (03), API (06), UX (07), seguridad (08) y decisiones aprobadas (10). Se mantienen React/TypeScript, Cytoscape.js detrás de un adaptador, Neo4j Community y el grafo como inicio. Azure Storage Account futuro no introduce dependencias directas en el navegador.

Incluye búsqueda, vecindarios, perfiles, evidencias, filtros temporales, vistas guardadas, revisión de propuestas, seguimiento de investigaciones, contactos, notas, reuniones, compromisos, caminos, centralidad y comunidades. No incluye rastreo continuo, mensajería automática, aplicaciones de tiendas ni recomendaciones autónomas. Captura de voz y alertas push quedan para una ampliación: el MVP móvil permite notas de texto y consulta de estados de investigaciones.

## Dependencias y puerta de entrada

Antes de integrar datos reales, las etapas 1–4 deben ofrecer autenticación y autorización por recurso, entidades y assertions versionadas, evidencia, revisión auditada, investigaciones con límites y endpoints de networking. OpenAPI debe describir errores, paginación, fechas, enumeraciones y estados. Los contratos que faltan se definen abajo y se acuerdan con backend antes de conectar cada pantalla.

El equipo puede desarrollar componentes con fixtures sintéticos mientras se cierran contratos. Una pantalla conectada a fixtures debe indicarlo en desarrollo; la entrega no mezcla resultados simulados con datos reales.

## Distribución del equipo

| Responsable | Entregables | Dependencia / coordinación |
|---|---|---|
| Coordinación técnica | Contratos, backlog, integración y aceptación | Resuelve discrepancias entre API, UX y pruebas |
| Frontend plataforma/PWA | Shell, sesión, cliente API, rutas, borradores y sincronización | Seguridad y backend de networking |
| Frontend grafo/UX | Lienzo, tabla accesible, filtros, selección, inspector y vistas | Contrato de vecindario y fixtures compartidos |
| Backend de análisis | Proyección, límites, caminos, métricas, comunidades y metadatos | Neo4j Community; no asumir disponibilidad de plugins analíticos |
| QA y accesibilidad | Matriz de pruebas, recorridos E2E, mediciones y validación móvil | Participa desde contratos y criterios de aceptación |

Son responsabilidades asignables, no una afirmación de que existan cinco personas disponibles. Con dos desarrolladores, plataforma y grafo pueden trabajar en paralelo; análisis y QA se coordinan por entregable.

## Componentes y estado del frontend

Propuesta de herramientas: React/TypeScript con Vite, React Router, TanStack Query para estado remoto, validación de respuestas en el límite del cliente y Vitest, Testing Library y Playwright para pruebas. Las versiones y compatibilidad se verifican al implementar; no se fijan versiones ni se instalan dependencias en este diseño.

| Área | Componentes principales | Responsabilidad |
|---|---|---|
| Plataforma | `AppShell`, `SessionBoundary`, `ApiClient`, `ProblemNotice`, `ConnectivityBanner` | Navegación, sesión, errores y estado de conexión |
| Exploración | `GraphWorkspace`, `EntitySearch`, `GraphToolbar`, `FilterPanel`, `TemporalFilter` | Buscar y definir el subconjunto visible |
| Representación | `GraphCanvas`, `GraphRendererAdapter`, `GraphTable`, `GraphLegend` | Render, disposición, navegación y alternativa accesible |
| Contexto | `EntityInspector`, `AssertionDetails`, `EvidenceViewer`, `EntityTimeline` | Perfil, procedencia, fechas y versiones |
| Investigación/revisión | `InvestigationProgress`, `ProposalQueue`, `ReviewDialog` | Estado de jobs y revisión con motivo |
| Análisis | `AnalysisPanel`, `PathResults`, `MetricRanking`, `CommunityLegend`, `AnalysisScopeSummary` | Parámetros, resultados y explicaciones |
| Networking | `ContactDetails`, `NoteEditor`, `MeetingForm`, `CommitmentList` | Seguimiento personal sin convertir notas en hechos públicos |
| Persistencia de UX | `SavedViews`, `DraftVault`, `SyncQueue` | Vistas sin datos privados incrustados; borradores y reintentos |

La API es la fuente de verdad. Query administra caché remota; selección, zoom, posiciones fijadas y paneles son estado de presentación. Cytoscape no almacena el estado de negocio. El adaptador expone carga incremental, selección, resaltado, fijación, disposición y liberación de recursos; ningún componente exterior depende de objetos internos de Cytoscape.

La URL contiene entidad inicial y filtros compartibles, sin notas, contactos privados ni tokens. Las vistas guardan IDs, filtros, fecha, posiciones y versión de formato, no copias de evidencias ni resultados de autorización. Al restaurar una vista se revalidan permisos y entidades existentes; los IDs inaccesibles se omiten con aviso.

## UX de escritorio

1. Inicio: lienzo vacío útil con búsqueda y acceso a vistas guardadas. No se descarga todo el grafo. Al elegir una entidad se carga un vecindario de profundidad 1.
2. Exploración: clic selecciona y abre inspector; una acción explícita expande vecinos. El nodo seleccionado permanece fijo durante ampliaciones. Cancelar una búsqueda evita que respuestas tardías sustituyan la selección actual.
3. Filtros: tipo de entidad/relación, estado de verificación, origen y fecha de validez. Un control independiente permite ver el historial registrado; no se confunden `valid_from/to`, `observed_at` y `recorded_at`.
4. Evidencia: seleccionar una arista abre su assertion y fuentes. Si varias assertions conectan los mismos extremos, la arista agregada indica cantidad y permite inspeccionar cada versión. Se ven evidencia ausente, contradicciones y hechos sustituidos.
5. Revisión: propuestas aparecen en una capa activada explícitamente y con estilo propio; aprobar/rechazar requiere acción y motivo. Un conflicto de versión recarga el estado y conserva el texto del motivo.
6. Análisis: el usuario elige alcance y parámetros, ejecuta y recibe resultados sobre una instantánea identificable. Cambiar filtros marca el resultado como desactualizado; no aplica métricas previas al nuevo grafo.
7. Networking: perfil permite registrar nota, reunión o compromiso. Los datos privados se presentan en un bloque identificado y separado de las fuentes públicas.

El inspector lateral se convierte en panel inferior en pantallas estrechas. La tabla mantiene selección sincronizada con el lienzo y permite abrir evidencia y expandir vecinos mediante teclado. Se restaura el foco al cerrar paneles; los cambios importantes se anuncian sin leer cada movimiento del grafo.

Tipo de entidad: forma más etiqueta. Verificación: patrón de borde/línea más texto. Origen y privacidad: etiquetas explícitas. El color complementa estas señales. `proposed`, `unreviewed`, `corroborated`, `user_confirmed`, `rejected` y `superseded` conservan significado separado; los dos últimos se ocultan por defecto y pueden consultarse en historial. La ausencia de arista no demuestra ausencia de relación.

Estados obligatorios por pantalla: carga, vacío, error recuperable, acceso denegado, desconexión, datos parciales y límite alcanzado. Un vecindario truncado muestra límites y permite refinar; no aparenta completitud. No se conservan resultados privados visibles tras cerrar sesión.

## Contratos de API por cerrar

Son extensiones propuestas de 06-api-design.md, no endpoints ya disponibles. Backend y frontend acuerdan ejemplos y pruebas de contrato antes de la integración.

| Contrato | Datos/comportamiento necesarios |
|---|---|
| Entidades y vecindario existentes | IDs estables, nodos, aristas con `assertion_ids`, dirección, estados, fechas, cursor, límites aplicados, `truncated`, timestamp y revisión de datos |
| Evidencia y revisión existentes | Procedencia, fragmento, tipo de contenido, acceso autorizado; revisión con versión esperada, motivo e idempotencia; conflicto explícito |
| Consultas de análisis existentes | IDs origen/destino, alcance, dirección, tipos, estados, fecha, algoritmo/parámetros y límites; respuesta con revisión de datos, alcance exacto, completitud y advertencias |
| Jobs analíticos propuestos | `POST /analysis/jobs`, `GET /analysis/jobs/{id}`, `POST /analysis/jobs/{id}/cancel`; estados queued/running/succeeded/failed/cancelled/expired y caducidad de resultados |
| Vistas propuestas | `GET/POST /views`, `GET/PATCH/DELETE /views/{id}`; propietario, configuración versionada y control de concurrencia |
| Networking existente, a completar | IDs, paginación, validación y control de versiones; actualización y cierre de compromisos; respuesta canónica de cada mutación |
| Investigaciones existentes | Secuencia de eventos y cursor de reanudación; usar polling acotado inicialmente, sin asumir SSE disponible |

Paginación de vecindarios debe conservar el mismo alcance/revisión o invalidar el cursor explícitamente. `problem+json` distingue sesión vencida, prohibición, validación, conflicto, límite y fallo temporal. Los enlaces a documentos usan acceso autorizado y URLs temporales; los secretos de modelos y almacenamiento permanecen en backend.

## Análisis estructural: semántica y límites

Los cálculos se ejecutan en backend sobre entidades y relaciones de dominio, excluyendo nodos técnicos Source/Evidence y evitando contar varias evidencias como varias conexiones. La proyección aplica permisos, fecha y estados antes de calcular. Por defecto incluye `corroborated` y `user_confirmed`; las propuestas requieren activación explícita. Cada resultado identifica algoritmo, versión, proyección, tamaño, filtros, fecha, revisión y duración.

| Función | Primera entrega | Presentación y criterio de validez |
|---|---|---|
| Caminos | Caminos más cortos por saltos, máximo 4 saltos y 5 resultados; dirección configurable | Lista ordenada de pasos y resaltado; cada paso abre sus assertions. Sin resultado distingue desconexión del alcance de límite/timeout |
| Centralidad | Grado y grado normalizado; entrada/salida para proyección dirigida | Ranking y tamaño opcional del nodo; explica denominador y alcance. Grafo vacío o de un nodo no produce división por cero |
| Comunidades | Louvain sobre proyección no dirigida y sin pesos en el MVP, con semilla y resolución registradas | Colores y etiquetas de agrupación estructural; no se etiquetan como grupos sociales reales. Si faltan dependencias analíticas se declara función no disponible |

No se usa confianza como peso de distancia ni como probabilidad de conocer a alguien. No se genera `KNOWS`, ni se modifica una assertion, por encontrar un camino, un nodo central o una comunidad. Grado cuenta vecinos distintos; dirección y tipos permitidos se explican en el panel. Las comunidades usan aristas paralelas colapsadas y excluyen autorrelaciones; se informa la pérdida de dirección. Para grado se excluyen autorrelaciones y se normaliza por `n - 1` sobre el alcance autorizado.

El usuario elige entre analizar el subconjunto visible o un vecindario acotado consultado por backend. El panel siempre muestra cuál se usó. Propuesta inicial configurable: máximo 2.000 nodos/10.000 aristas por job y 30 segundos de ejecución. Alcances mayores se rechazan con opción de reducir; no se recortan silenciosamente. Una ejecución cancelada no aplica resultados tardíos. No se requiere Neo4j Graph Data Science: la implementación puede proyectar datos autorizados hacia una librería del worker.

## PWA y uso móvil

Inicio móvil: búsqueda y contacto; accesos a notas, reuniones, compromisos y estado de investigaciones. El grafo permanece disponible con un límite inicial menor y botón para abrir tabla. La instalación es opcional y depende de las capacidades del navegador; debe funcionar como sitio web en todos los navegadores soportados.

Primera entrega offline: shell estático y borradores locales de notas de texto. Evidencias, grafo, respuestas autenticadas, contactos y documentos no se incluyen en el caché del service worker. Las consultas requieren conexión y lo indican. No se permiten revisiones ni publicación de assertions offline.

Los borradores se cifran con Web Crypto y clave derivada de una contraseña local con sal y parámetros versionados; no se guarda la contraseña ni la clave sin cifrar. El desbloqueo se hace por sesión y el usuario puede optar por no guardar localmente. Esta protección limita exposición de almacenamiento en reposo; no protege frente a scripts ejecutados en una sesión desbloqueada. No se reutiliza el token de sesión como clave.

La cola guarda ID local, propietario, payload cifrado, idempotency key y estado: borrador, pendiente, sincronizando, enviado o error. La sincronización ocurre con la app abierta, sesión válida y bóveda desbloqueada; no depende de Background Sync. Un timeout se reintenta con la misma clave; un rechazo de validación se muestra; un conflicto exige revisión del usuario. Cerrar sesión bloquea la bóveda y ofrece conservar cifrados o eliminar borradores; otra cuenta nunca los sincroniza. No se purgan borradores pendientes por actualizar la PWA. Si se pierde la contraseña local no hay recuperación de esos borradores.

El service worker usa cachés versionados para assets; una actualización se ofrece cuando puede preservar formularios y borradores. No recarga automáticamente una edición. Al desconectarse durante un envío, el estado permanece pendiente hasta confirmación del servidor, sin presentar éxito anticipado.

## Backlog y orden de entrega

| Hito | Trabajo verificable | Dependencias | Condición de cierre |
|---|---|---|---|
| 5.1 Contratos y base | Ejemplos OpenAPI, fixtures sintéticos, shell, sesión, rutas, errores, cliente y tabla inicial | Etapas 1–2 | Contratos validados; sesión vencida y acceso denegado manejados |
| 5.2 Grafo y confianza | Adaptador Cytoscape, búsqueda, expansión, filtros, inspector, evidencia y temporalidad | 5.1 + assertions/evidencias | Recorrido entidad → relación → evidencia trazable por mouse y teclado |
| 5.3 Revisión y seguimiento | Propuestas, motivos, conflictos, investigaciones y vistas guardadas | 5.2 + etapas 3–4 | Revisión auditable y restauración de vista con permisos revalidados |
| 5.4 Networking y PWA | Formularios, compromisos, instalación, bóveda y sincronización | 5.1 + API networking | Crear nota offline, reconectar y guardar exactamente una vez |
| 5.5 Análisis y aceptación | Caminos, grado, comunidades, límites, resaltado y pruebas de integración | 5.2 + contratos/jobs analíticos | Resultados reproducibles y contextualizados; aceptación completa |

5.3 y 5.4 pueden avanzar en paralelo. Backend de 5.5 puede comenzar tras 5.1; su integración visual necesita 5.2. Cada hito entrega una demostración con fixtures sintéticos y luego con servicios reales. Prioridad: trazabilidad y consulta antes de refinamientos de animación o disposiciones gráficas.

## Plan de pruebas

| Nivel | Casos relevantes | Resultado esperado |
|---|---|---|
| Componentes | Estado/origen/privacidad, múltiples assertions, fechas abiertas, evidencia ausente, filtros y formularios | Etiquetas inequívocas, fechas sin desplazamiento accidental de día y mensajes accionables |
| Contrato | Respuestas inválidas, enumeraciones, cursores, truncamiento, conflictos, revisión y jobs | Error controlado; no se dibujan hechos incompletos como confirmados |
| Integración de grafo | Expandir dos veces, respuestas fuera de orden, ciclos, aristas paralelas, IDs eliminados y cambio de filtros | Sin duplicados ni selección perdida; se descartan respuestas obsoletas |
| Algoritmos backend | Cadena dirigida, estrella, dos componentes, triángulo, nodo aislado, autorrelaciones y assertions duplicadas | Caminos y grado con valores conocidos; comunidades estables con semilla y tolerancias documentadas |
| Temporalidad/permisos | Assertion histórica, intervalos abiertos, nodo inaccesible que conecta dos entidades, cambio de revisión | El análisis excluye datos fuera de alcance; no revela caminos ni conteos derivados de entidades prohibidas |
| PWA | Offline, cierre/reapertura, clave incorrecta, cambio de cuenta, sesión vencida, timeout tras escritura y actualización | Borrador cifrado recuperable con clave; sin duplicados, fuga entre cuentas ni pérdida por actualización |
| Accesibilidad | Teclado completo, lector de pantalla, foco, tabla, zoom 200 %, contraste y movimiento reducido | Objetivo WCAG 2.2 AA; acciones centrales accesibles sin depender del lienzo |
| E2E | Buscar → expandir → evidencia; revisar propuesta; guardar/restaurar vista; crear reunión y cerrar compromiso; ejecutar/cancelar análisis | Persistencia real y estado coherente tras recargar |
| Seguridad frontend | HTML hostil en evidencia, URLs maliciosas, documento sin permisos, cierre de sesión y caché | Texto escapado o sanitizado, enlaces validados, acceso denegado y ausencia de contenido privado cacheado |
| Rendimiento | 100/500/1.000 nodos; grafo denso; panel móvil; cambio repetido de ruta | Mediciones repetibles, interfaz interactiva y recursos del renderer liberados |

Los tests de comunidades no fijan colores ni IDs de grupo: comparan partición/propiedades de fixtures conocidas, tolerando permutaciones de etiquetas. Las pruebas de autorización y algoritmos se ejecutan en backend además de la UI. Los tests de navegador no sustituyen las pruebas de persistencia de las etapas anteriores.

Objetivos iniciales a validar en un equipo de referencia documentado: primer vecindario de 100 nodos visible en ≤2 s, selección local con inspector ya cargado en ≤100 ms y disposición de 500 nodos en ≤3 s. Medir al menos 20 ejecuciones y reportar p95, red y hardware. Límite visual inicial: 500 nodos/2.000 aristas en escritorio y 150/500 en móvil, independiente del límite analítico. Si se supera, pedir filtros o cargar por partes. Probar Chromium, Firefox y WebKit; validar instalación y offline en Android Chrome y Safari iOS reales cuando haya dispositivos disponibles, registrando lo no verificado.

## Criterio final de aceptación

- La ruta principal abre el grafo y ofrece tabla equivalente accesible.
- Todo hecho consultable muestra estado, origen, tiempo válido, observación, registro y evidencia o su ausencia explícita.
- Propuestas y notas privadas se distinguen de hechos publicados; las acciones de revisión respetan autorización y concurrencia.
- Los análisis muestran alcance y revisión de datos, respetan límites y no crean relaciones ni interpretaciones sociales automáticas.
- La PWA conserva un borrador cifrado y sincroniza una única nota tras reconectar; las respuestas privadas no quedan en caché offline.
- Los recorridos E2E y pruebas críticas de permisos, temporalidad, análisis y sincronización pasan contra backend real.
- La entrega adjunta instrucciones de ejecución, resultados de rendimiento, navegadores probados y limitaciones observadas. No se declara terminada con contratos pendientes o fixtures en flujos de producción.
