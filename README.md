# People Intelligence CRM

Plataforma personal de inteligencia relacional basada en un grafo histórico de conocimiento.

## Implementación por etapas

1. **Fundación y entorno local** — estructura del monorepo, configuración, Docker Compose, variables de entorno, calidad y pruebas base.
2. **Dominio y persistencia** — entidades, afirmaciones temporales, PostgreSQL, Neo4j Community Edition y auditoría.
3. **Grafo e ingesta** — fuentes, evidencias, normalización, resolución de identidades y flujo de revisión.
4. **API, agentes y seguridad** — FastAPI, trabajos asíncronos, OpenRouter/Ollama, permisos y guardrails.
5. **Web, PWA y análisis** — grafo como pantalla principal, experiencia móvil y análisis estructural bajo demanda.

La especificación arquitectónica está en [`docs/architecture/`](docs/architecture/).

## Fuentes externas

La búsqueda externa combina fuentes abiertas (Wikidata y OpenAlex) con adaptadores opcionales para búsqueda web y menciones públicas:

- Brave Search: resultados web generales.
- X API: publicaciones recientes disponibles para la cuenta.
- Reddit API: búsqueda autenticada mediante OAuth de aplicación.

Las credenciales se configuran desde `Configuración` en la UI. En desarrollo se guardan en `backend/.env.local`, que está excluido de Git; la API nunca devuelve los valores. También se pueden declarar manualmente en el archivo a partir de `.env.example`.

Los resultados externos son candidatos de revisión y no se incorporan automáticamente al grafo. Las APIs de LinkedIn y Meta no se activan como buscadores genéricos porque sus condiciones de uso limitan el enriquecimiento de personas y la combinación de datos.

## Grafo sintético para revisar la UI

El seed local crea 12 personas, organizaciones, proyectos y temas ficticios con nombres `bot-*`, además de 30 relaciones idempotentes:

```powershell
cd C:\Users\oliverrevilla\Desktop\Oliver\AIEngineering\people_intelligence_crm\backend
$env:PYTHONPATH="src"
uv run python -m people_crm.seed_demo
```

Después de iniciar sesión en la UI, la pantalla `INVESTIGAR` mostrará el grafo, la composición por tipo, las personas relacionadas y la ficha del nodo seleccionado.
