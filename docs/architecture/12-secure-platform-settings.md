# Configuración segura de la plataforma

## Perfil del investigador

El perfil contiene nombre de trabajo, email para identificarse ante APIs, sectores de interés, jurisdicción, idioma, zona horaria y preferencias de investigación. No se mezcla con entidades del grafo ni se publica automáticamente.

## Proveedores iniciales

| Proveedor | Acceso inicial | API key |
|---|---|---|
| Wikidata | SPARQL público | No requerida |
| Crossref | REST público con `mailto` | No requerida |
| OpenAlex | Consultas básicas | Opcional/gratuita para mayor cuota |
| OpenCorporates | Búsqueda corporativa | Requerida |

Wikidata expone un endpoint SPARQL público; Crossref recomienda el modo polite con el email del investigador; OpenAlex ofrece uso básico sin clave y una clave gratuita para mayor cuota; OpenCorporates requiere token. Estas políticas deben revisarse antes de producción. [Wikidata](https://www.wikidata.org/wiki/Wikidata%3ASPARQL_query_service/API), [Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/access-and-authentication), [OpenAlex](https://help.openalex.org/api/authentication), [OpenCorporates](https://api.opencorporates.com/documentation/API-Reference)

## Política de secretos

- Nunca guardar claves en Git, frontend, logs, respuestas JSON ni eventos del grafo.
- El endpoint de configuración devuelve solo `configured`, `verified`, fecha de verificación y último error sanitizado.
- En local, las claves se leen desde `.env` ignorado por Git; en cloud, desde Azure Key Vault o secret manager equivalente.
- La interfaz de configuración envía claves únicamente por HTTPS al backend autenticado; el backend las cifra en reposo o las escribe directamente en el secret manager.
- Rotar y revocar claves; una clave nueva invalida la anterior.

## Estado de conexión

Estados: `not_configured`, `configured_unverified`, `verified`, `invalid`, `rate_limited`, `disabled`. Verificar significa que el backend realizó una llamada mínima al proveedor y recibió una respuesta válida; no significa que todos los permisos de uso estén garantizados.

