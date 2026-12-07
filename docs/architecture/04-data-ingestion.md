# Ingesta y calidad de datos

## Flujo

Captura autorizada → almacenamiento inmutable de fuente → extracción estructurada → normalización → resolución de identidades → deduplicación → propuesta de afirmaciones → revisión → publicación en el grafo.

Cada etapa debe ser idempotente y emitir un identificador de ejecución. El contenido original no se modifica; se guardan hash, URL, fecha de acceso, extractor y licencia/permiso.

## Resolución de identidades

Crear candidatos usando nombre, alias, dominio, ubicación, organización, cargo y fechas. Puntuar señales, explicar la puntuación y mantener `match`, `possible_match` y `no_match`. Umbrales altos pueden sugerir fusión; los casos ambiguos requieren revisión humana. Nunca fusionar solo por nombre.

## Contradicciones

No eliminar automáticamente una afirmación conflictiva. Registrar ambas, comparar autoridad, actualidad, independencia y evidencia, y presentar una tarea de revisión.

