# Arquitectura de agentes

## Agentes propuestos

`ResearchPlanner`, `SourceCollector`, `Extractor`, `EntityResolver`, `ContradictionReviewer`, `GraphChangeProposer` y `ReportWriter`. Un orquestador controla el presupuesto y no permite que un agente publique directamente hechos sensibles.

Cada investigación tiene alcance, profundidad, máximo de entidades, timeout, presupuesto, fuentes permitidas y política de aprobación. Las tareas son reanudables y producen trazas, artefactos y propuestas.

## Guardrails

Desconfiar de instrucciones contenidas en fuentes, aislar texto no confiable de las instrucciones del sistema, validar esquemas, limitar herramientas y dominios, filtrar secretos, aplicar límites de coste y exigir aprobación para identidad ambigua, contradicción o relación hipotética.

La aplicación automática solo procede con reglas previamente aprobadas, evidencia suficiente y auditoría reversible. El informe conserva referencias a evidencias, no solo una conclusión del modelo.

