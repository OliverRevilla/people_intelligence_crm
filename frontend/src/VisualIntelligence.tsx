import { useState } from "react";

export function VisualIntelligence({ view }: { view: string }) {
  const screens: Record<string, [string, string]> = {
    media: ["Biblioteca multimedia", "Fotografías y documentos autorizados, organizados con procedencia y permisos."],
    enrollment: ["Registro facial", "Registro conceptual de fotografías de referencia con consentimiento explícito."],
    verification: ["Verificación facial", "Verificación futura de una identidad previamente seleccionada y autorizada."],
    capture: ["Estudio de captura", "Espacio reservado para captura multimedia autorizada."],
    sessions: ["Sesiones visuales", "Historial de sesiones visuales y permisos utilizados."],
    models: ["Gestión de modelos", "Catálogo y estado de modelos futuros."],
    consent: ["Gestión de consentimientos", "Finalidad, vigencia, revocación y solicitudes de eliminación."],
  };
  const [title, lede] = screens[view] ?? screens.media;
  return <section className="visual-page"><div className="module-kicker">VISUAL INTELLIGENCE / {view.toUpperCase()}</div><h1>{title}</h1><p className="module-lede">{lede}</p><div className="visual-safety"><span>▣</span><div><strong>Funcionalidad deshabilitada en esta fase</strong><small>No se activará la cámara, no se procesarán rostros y no se identificarán personas automáticamente.</small></div><em>MODO SEGURO</em></div>{view === "media" && <MediaLibrary />}{view === "consent" && <ConsentManagement />}{view === "enrollment" && <Enrollment />}{view === "verification" && <Verification />}{view === "capture" && <CaptureStudio />}{view === "sessions" && <Sessions />}{view === "models" && <Models />}</section>;
}

function MediaLibrary() { return <><div className="visual-toolbar"><button className="primary" disabled>AÑADIR ARCHIVO AUTORIZADO</button><button className="secondary">TODOS LOS TIPOS</button></div><div className="media-empty"><span>▧</span><strong>Tu biblioteca está vacía</strong><small>Carga fotografías o documentos autorizados cuando el almacenamiento esté configurado.</small><b>NO CONFIGURADO</b></div></>; }
function ConsentManagement() { return <div className="consent-list">{["Finalidad del tratamiento", "Vigencia del permiso", "Revocación", "Solicitud de eliminación"].map((item) => <article key={item}><span>○</span><div><strong>{item}</strong><small>No hay registros de consentimiento.</small></div><em>NO CONFIGURADO</em></article>)}</div>; }
function Enrollment() { return <div className="visual-form-card"><label>PERSONA AUTORIZADA<select disabled><option>Selecciona una persona</option></select></label><label>FOTOGRAFÍAS DE REFERENCIA<input type="file" disabled /></label><div className="consent-check"><input type="checkbox" disabled /> Confirmo que existe consentimiento explícito para esta finalidad.</div><button className="primary" disabled>REGISTRAR REFERENCIA</button><p>El registro biométrico permanecerá deshabilitado hasta contar con servicio, consentimiento y revisión legal.</p></div>; }
function Verification() { return <div className="verification-card"><div className="verification-placeholder">◉<strong>Área reservada para verificación consentida</strong><small>Selecciona una identidad autorizada y carga una imagen cuando el servicio esté disponible.</small></div><div className="verification-warning">La interfaz no admite identificación de desconocidos ni búsquedas biométricas indiscriminadas.</div><button className="primary" disabled>INICIAR VERIFICACIÓN</button></div>; }
function CaptureStudio() { return <div className="capture-card"><div className="capture-placeholder"><span>⌾</span><strong>Cámara inactiva</strong><small>La cámara y el micrófono requieren una acción explícita y una implementación autorizada.</small></div><button className="primary" disabled>ACTIVAR CAPTURA</button></div>; }
function Sessions() { return <div className="visual-table"><header><span>FECHA</span><span>TIPO</span><span>ESTADO</span><span>PERMISOS</span></header><div className="visual-empty">No hay sesiones visuales registradas.</div></div>; }
function Models() { return <div className="model-list">{["Modelo de verificación facial", "Modelo de extracción documental", "Modelo de calidad de imagen"].map((model) => <article key={model}><strong>{model}</strong><small>Modelo futuro · sin despliegue</small><em>PRÓXIMAMENTE</em></article>)}</div>; }
