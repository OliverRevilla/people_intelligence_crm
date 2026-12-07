# Esquema del grafo de conocimiento

## Entidades

`Person`, `Organization`, `Institution`, `Project`, `Position`, `Event`, `Source`, `Evidence` y `Topic`. `Institution` puede especializar a `Organization`, pero conviene conservar el tipo explícito cuando tenga significado jurídico o funcional.

Todos los nodos tienen `id`, `type`, `canonical_name`, `aliases`, `created_at`, `updated_at` y `status`. Las notas privadas y datos de contacto no se modelan como hechos públicos.

## Hechos y relaciones

En lugar de guardar toda la semántica en una arista simple, cada hecho relacional se representa como un `RelationshipAssertion` con sujeto, objeto, tipo, intervalos y procedencia. Neo4j puede proyectarlo como relaciones para explorar y conservar el assertion como nodo auditable.

Campos mínimos: `id`, `relation_type`, `valid_from`, `valid_to`, `observed_at`, `recorded_at`, `verification_status`, `confidence`, `assertion_origin`, `source_ids`, `evidence_ids`, `supersedes`, `created_by`.

Tipos iniciales: `WORKS_FOR`, `HELD_POSITION`, `MEMBER_OF`, `PARTICIPATES_IN`, `COLLABORATES_WITH`, `KNOWS`, `AFFILIATED_WITH`, `RELATED_TO`, `ATTENDED_EVENT` y `LOCATED_IN`. `KNOWS` requiere confirmación directa o evidencia fuerte; nunca se infiere solo por afiliación.

## Temporalidad

Separar:

- **Tiempo válido:** cuándo ocurrió el hecho en el mundo (`valid_from/to`).
- **Tiempo observado:** cuándo una fuente lo observó (`observed_at`).
- **Tiempo registrado:** cuándo el sistema lo incorporó (`recorded_at`).

Los hechos terminados permanecen. Correcciones generan una nueva versión y enlazan `supersedes`; no se sobrescribe el historial.

## Verificación

Estados: `unreviewed`, `proposed`, `corroborated`, `user_confirmed`, `rejected`, `superseded`. Una hipótesis de IA siempre es `proposed` hasta revisión o corroboración.

```mermaid
flowchart TD
 A[Fuente] --> B[Evidencia extraída]
 B --> C[Afirmación relacional]
 C --> D{Revisión}
 D -->|aprobar| E[Hecho vigente]
 D -->|rechazar| F[Hipótesis descartada, historial conservado]
```

