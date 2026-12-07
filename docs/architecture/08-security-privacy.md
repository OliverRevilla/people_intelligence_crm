# Seguridad y privacidad

## Controles

Autenticación fuerte, autorización por recurso desde el inicio, secretos en variables/secret manager, cifrado en tránsito y reposo, backups cifrados, auditoría append-only, validación de archivos y límites por investigación.

Separar `public_fact`, `private_note` y `user_confirmed_fact` en esquema y permisos. Las notas privadas no se envían a modelos o proveedores externos sin consentimiento explícito.

## Privacidad

Minimizar PII, registrar finalidad y fuente, retener lo necesario, permitir exportación, rectificación y eliminación con preservación limitada de auditoría. Definir región y proveedor antes de producción.

## Amenazas principales

Prompt injection desde fuentes, filtración de notas, abuso de API keys, SSRF al recuperar URLs, escalada de permisos, contaminación del grafo y costes descontrolados. Mitigar con allowlists, sandbox, validación, separación de secretos y aprobación humana.

