# People Intelligence CRM

Plataforma local de inteligencia social, profesional y relacional orientada a construir una base de conocimiento incremental sobre personas, organizaciones, proyectos, fuentes y relaciones. El producto combina investigación externa autorizada, perfiles enriquecidos, evidencias, proveniencia y exploración visual mediante grafos.

Actualmente el repositorio contiene un backend FastAPI con PostgreSQL/SQLAlchemy, permisos por fuente, evidencias, afirmaciones, revisión y proyección local del grafo; y un frontend React + TypeScript + Vite con datos sintéticos bot-* para demostración.

## Objetivo actual

- Local first: consultar primero el grafo y perfiles locales.
- External on demand: consultar fuentes externas solo cuando el usuario lo solicite y tenga permisos.
- Review first: no publicar afirmaciones o relaciones sin revisión.
- Provenance: conservar fuente, versión, evidencia y fecha de captura.
- Synthetic demo: los perfiles bot-* son ficticios y no representan personas reales.

## Pestañas del frontend

| Dominio | Pestaña | Propósito | Estado actual |
|---|---|---|---|
| Social Intelligence | Panel | KPIs de personas, organizaciones, relaciones, cobertura y actividad local. | Implementado con datos locales |
| Social Intelligence | Busqueda | Buscar personas, filtrar y explorar resultados de la base local; conserva el buscador existente. | Implementado |
| Social Intelligence | People | Directorio de personas con búsqueda y vistas de tarjetas/tabla. | Implementado |
| Social Intelligence | Organizaciones | Directorio visual de empresas e instituciones indexadas. | Implementado |
| Social Intelligence | Knowledge Graph | Explorar nodos, relaciones, zoom, selección y ficha relacionada. | Implementado en la consola principal |
| Social Intelligence | Geography | Preparado para cobertura geográfica agregada y filtros territoriales. | Coming soon |
| Social Intelligence | Projects | Preparado para proyectos, participantes, timeline y evidencias. | Coming soon |
| Social Intelligence | Analytics | Preparado para crecimiento, cobertura y calidad del grafo. | Coming soon |
| Relationship Intelligence | My Network | Separar contactos personales de personas investigadas y clasificarlos. | Interfaz implementada |
| Relationship Intelligence | Interactions | Registrar reuniones, llamadas, notas y compromisos. | Estado vacío; backend pendiente |
| Relationship Intelligence | Timeline | Mostrar relaciones e investigaciones en orden cronológico. | Interfaz implementada |
| Relationship Intelligence | Opportunities | Mostrar recomendaciones explicables de networking y colaboración. | Estado vacío |
| Relationship Intelligence | Events | Preparar eventos profesionales y objetivos de networking. | Estado vacío |
| Relationship Intelligence | Follow-ups | Organizar compromisos pendientes y completados. | Estado vacío |
| Relationship Intelligence | AI Assistant | Reservar una interfaz para consultas explicables sobre el grafo. | Interfaz conceptual |
| Data Operations | Integrations | Mostrar conectores, credenciales y estado de conexión. | Catálogo visual; integración progresiva |
| Data Operations | Data Sources | Catálogo de fuentes, acceso, cobertura y restricciones. | Implementado como catálogo |
| Data Operations | Ingestion | Consultar ejecuciones, jobs, registros procesados y fallos. | Estado vacío; contratos pendientes |
| Data Operations | Data Quality | Revisar duplicados, contradicciones y datos incompletos. | Estado vacío |
| Data Operations | Review Center | Revisar coincidencias ambiguas y propuestas de conocimiento. | Estado vacío; revisión base disponible en backend |
| Data Operations | Audit Logs | Consultar cambios, importaciones, investigaciones y eliminaciones. | Estado vacío |
| Visual Intelligence | Media Library | Biblioteca de imágenes y documentos autorizados. | SAFE MODE / no configurado |
| Visual Intelligence | Face Enrollment | Registrar referencias fotográficas con consentimiento explícito. | Deshabilitado |
| Visual Intelligence | Face Verification | Verificación futura de una identidad previamente autorizada. | Deshabilitado |
| Visual Intelligence | Capture Studio | Preparar captura multimedia autorizada. | Cámara inactiva |
| Visual Intelligence | Visual Sessions | Historial de sesiones visuales y permisos. | Estado vacío |
| Visual Intelligence | Model Management | Catálogo y versiones de modelos futuros. | Coming soon |
| Visual Intelligence | Consent Management | Finalidad, vigencia, revocación y eliminación. | Interfaz conceptual |
| System | Settings | Perfil del investigador, fuentes, credenciales, perímetro y seguridad. | Implementado |

## Arquitectura frontend

~~~text
frontend/src/
├── PlatformShell.tsx
├── SocialIntelligence.tsx
├── RelationshipIntelligence.tsx
├── DataOperations.tsx
├── VisualIntelligence.tsx
├── PeopleExplorer.tsx
├── PersonProfilePanel.tsx
├── ProviderSettings.tsx
├── SourcePolicySettings.tsx
└── estilos responsive y de dominio
~~~

El PlatformShell contiene el sidebar de escritorio y la navegación inferior móvil. Los módulos conceptuales no ejecutan operaciones que todavía no tengan contrato de backend.

## Flujo de ingesta

~~~text
Conector → captura cruda → validación → normalización
→ resolución de identidad → revisión humana
→ afirmación y proveniencia → perfil → grafo local
~~~

Las fuentes se configuran en Settings → Fuentes y perímetro. Las credenciales permanecen en el backend y los permisos deben validarse también en servidor.

## Backend

El backend incluye:

- FastAPI.
- PostgreSQL mediante SQLAlchemy.
- Fuentes y versiones de fuentes.
- Evidencias y afirmaciones.
- Proveniencia.
- Decisiones de revisión.
- Permisos por fuente.
- Ingestas idempotentes.
- Proyección del grafo.
- Autenticación local y protección CSRF.

## Datos de demostración

Los perfiles sintéticos utilizan nombres con prefijo bot-. No deben mezclarse con información real. Sirven para probar fichas, relaciones, organizaciones, proyectos, timeline, grafo, zoom, estados vacíos y filtros.

## Ejecución local

Backend:

~~~powershell
cd "C:\Users\oliverrevilla\Desktop\Oliver\AIEngineering\people_intelligence_crm\backend"
$env:PYTHONPATH = "src"
uv run uvicorn people_crm.main:app --reload --host 0.0.0.0 --port 8002
~~~

Frontend:

~~~powershell
cd "C:\Users\oliverrevilla\Desktop\Oliver\AIEngineering\people_intelligence_crm\frontend"
npm run dev -- --host 0.0.0.0
~~~

Desde Android conectado a la misma Wi-Fi:

~~~text
http://IP-DE-LA-LAPTOP:5173/
~~~

## Verificaciones

Frontend:

~~~powershell
cd "C:\Users\oliverrevilla\Desktop\Oliver\AIEngineering\people_intelligence_crm\frontend"
.\node_modules\.bin\tsc.cmd --noEmit
.\node_modules\.bin\vite.cmd build
~~~

Backend:

~~~powershell
cd "C:\Users\oliverrevilla\Desktop\Oliver\AIEngineering\people_intelligence_crm\backend"
uv run pytest -q
uv run ruff check src tests
~~~

## Privacidad y seguridad

La funcionalidad visual se mantiene en modo seguro. No se implementan identificación facial de desconocidos, búsquedas biométricas indiscriminadas, procesamiento automático de cámaras ni scraping de rostros. Las futuras funciones biométricas requerirán consentimiento, finalidad, control de acceso, retención, revocación y auditoría.

## Próximos pasos

1. Completar responsive, accesibilidad y pruebas visuales.
2. Conectar People y la ficha con actualización explícita desde fuentes autorizadas.
3. Conectar Panel y Data Operations a contratos reales.
4. Añadir importación CSV/XLSX/JSON con vista previa y deduplicación.
5. Empaquetar el frontend con Capacitor para Android Studio.

## Fuentes de relaciones e implementación

Las relaciones del grafo deben construirse a partir de fuentes con evidencia y no solo por coincidencias de nombres. Cada conector debe producir registros crudos, normalizarlos, resolver identidad y generar afirmaciones revisables.

| Fuente | Relaciones posibles | Implementación técnica | Pendiente del desarrollador | Configuración desde el frontend |
|---|---|---|---|---|
| Registros civiles autorizados | Padres, hijos, cónyuge | REST/SOAP, OAuth2 o mTLS, consulta bajo demanda | Validar convenio, contrato y campos permitidos | Activar fuente y categoría `relaciones familiares`; guardar credenciales en Fuentes y conexiones |
| RENIEC | Identidad y vínculos civiles | Cliente API/SOAP autorizado; sin scraping | Integrar cliente institucional y auditoría reforzada | Habilitar fuente solo para investigadores autorizados |
| SUNAT | Representantes, empresas y socios | API o datasets oficiales, HTTPX, Polars y jobs programados | Crear conector, versionado de datasets y deduplicación RUC | Activar fuente y categoría `vínculos empresariales` |
| SUNARP | Titulares, copropietarios y representantes | API/servicio autorizado y almacenamiento de documentos | Definir adaptador, límites y evidencia documental | Permitir o bloquear la fuente antes de investigar |
| Registros societarios | Accionistas, directores y apoderados | API, CSV o PDF; Pydantic y extracción documental | Normalizar cargos, empresas y fechas | Activar categoría empresarial |
| LinkedIn | Colegas, empleadores y proyectos | API oficial OAuth2 o importación autorizada | Solicitar aplicación, scopes y política de sincronización | Conectar cuenta y activar fuente profesional |
| Directorios corporativos | Equipos, cargos y responsables | API o crawler autorizado | Construir adaptadores por proveedor y respetar robots/TOS | Seleccionar proveedor y categoría laboral |
| OpenAlex / ORCID | Coautores e instituciones | REST API, OAuth2 cuando aplique y caché | Implementar paginación, rate limits y resolución de autores | Activar categoría académica |
| Repositorios académicos | Coautores y afiliaciones | OAI-PMH, REST, XML/JSON | Crear conectores y parser de afiliaciones | Habilitar fuente académica |
| Noticias y medios | Personas mencionadas juntas, socios o voceros | RSS/API, HTML autorizado y extracción NLP estructurada | Crear pipeline de menciones, citas y evidencia | Activar `medios y OSINT`; seleccionar fuentes permitidas |
| El Peruano y boletines oficiales | Nombramientos, representantes y procesos | RSS, PDF, PyMuPDF/Docling y OCR si procede | Indexar documentos, páginas y fechas | Permitir fuente oficial y revisión obligatoria |
| SEACE/OECE | Consorcios, proveedores y participantes | API/datasets, Polars y PyArrow | Implementar ingesta batch y normalización de empresas | Activar categoría contrataciones públicas |
| Redes sociales públicas | Menciones, etiquetas y colaboraciones | API oficial OAuth2; webhooks si el proveedor los ofrece | Gestionar scopes, límites, términos y revisión de falsos positivos | Activar por red individual, nunca todas por defecto |
| YouTube y podcasts | Invitados, participantes y colaboradores | YouTube Data API, RSS y transcripción autorizada | Implementar extracción de participantes y timestamps | Activar fuente multimedia pública |
| Fotografías públicas | Participación en eventos o grupos | API de la fuente, metadatos EXIF y revisión humana | No activar reconocimiento facial automático | Solo permitir metadatos/contexto público |
| Eventos públicos | Panelistas, organizadores y asistentes | API, RSS, ICS/CSV o scraping autorizado | Normalizar eventos, roles y fechas | Activar categoría eventos |
| Universidades y colegios profesionales | Docentes, alumnos, colegas y afiliaciones | APIs, OAI-PMH y directorios autorizados | Crear adaptadores institucionales | Activar fuentes académicas/profesionales |
| Google Contacts | Contactos personales y laborales | Google People API y OAuth2 | Implementar scopes, sincronización incremental y revocación | Conectar cuenta y activar sincronización |
| Contactos Android | Relaciones declaradas en agenda | Aplicación Android, Contacts Provider y permisos del sistema | Crear módulo Android, consentimiento y sincronización segura | Activar desde perfil del investigador |
| Correo y calendario corporativo | Reuniones, equipos y frecuencia de contacto | Microsoft Graph o Google Workspace API, OAuth2 y webhooks | Definir retención, minimización y reglas de privacidad | Activar con permisos específicos y categorías limitadas |

### Configuración de fuentes en el frontend

El flujo esperado para el investigador es:

1. Abrir **Configuración → Fuentes y conexiones**.
2. Configurar las credenciales de la fuente, si son necesarias.
3. Ejecutar **Verificar conexión**.
4. Abrir **Perímetro de investigación**.
5. Activar o bloquear cada fuente mediante los botones de permiso.
6. Activar las categorías de datos permitidas: familiares, laborales, académicas, empresariales, geográficas, medios u OSINT.
7. Iniciar una búsqueda desde **Descubrimiento**.
8. Seleccionar únicamente las fuentes habilitadas para esa investigación.
9. Revisar resultados, errores y evidencia antes de incorporarlos a la ficha o al grafo.

La interfaz no debe mostrar fuentes no configuradas ni permitir consultar una fuente bloqueada. El backend debe repetir siempre esta validación, porque la configuración del navegador no constituye un control de seguridad suficiente.

### Pendientes transversales del desarrollador

- Definir la interfaz común `SourceConnector` para todos los proveedores.
- Implementar captura cruda inmutable y almacenamiento de evidencia.
- Añadir validación Pydantic y normalización por fuente.
- Implementar resolución de identidad con reglas, RapidFuzz y revisión humana.
- Registrar procedencia, fecha, URL, identificador externo y versión de fuente.
- Crear jobs batch, reintentos, rate limits e idempotencia.
- Implementar webhooks únicamente para proveedores que soporten eventos de cambio.
- Exponer estado de conectores, errores y progreso en el frontend.
- Añadir pruebas unitarias por conector y pruebas de contrato de API.
- Mantener relaciones familiares y sociales protegidas, con evidencia más estricta que las relaciones profesionales.
