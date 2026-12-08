const scales = new WeakMap<SVGSVGElement, number>();
function applyZoom(svg: SVGSVGElement, delta: number) { const current = scales.get(svg) ?? 1; const next = Math.min(2.8, Math.max(0.65, current + delta)); scales.set(svg, next); svg.style.transform = `scale(${next})`; const label = svg.parentElement?.querySelector(".graph-zoom-value"); if (label) label.textContent = `${Math.round(next * 100)}%`; }
function install(area: Element) { if (area.querySelector(".graph-zoom-controls")) return; const controls = document.createElement("div"); controls.className = "graph-zoom-controls"; controls.innerHTML = '<button type="button" aria-label="Alejar">−</button><span class="graph-zoom-value">100%</span><button type="button" aria-label="Acercar">+</button><button type="button" aria-label="Restablecer zoom">↺</button>'; const svg = area.querySelector("svg"); if (!svg) return; controls.children[0].addEventListener("click", () => applyZoom(svg, -0.12)); controls.children[2].addEventListener("click", () => applyZoom(svg, 0.12)); controls.children[3].addEventListener("click", () => { scales.set(svg, 1); svg.style.transform = "scale(1)"; (controls.children[1] as HTMLElement).textContent = "100%"; }); area.appendChild(controls); }
const observer = new MutationObserver(() => document.querySelectorAll(".graph-area").forEach(install)); observer.observe(document.body, { childList: true, subtree: true });
window.setTimeout(() => document.querySelectorAll(".graph-area").forEach(install), 0);
document.addEventListener("wheel", (event) => {
  const area = (event.target as HTMLElement).closest?.(".graph-area");
  if (!area) return;
  const svg = area.querySelector("svg");
  if (!svg) return;
  event.preventDefault();
  const current = scales.get(svg) ?? 1;
  applyZoom(svg, event.deltaY < 0 ? 0.12 : -0.12);
}, { passive: false });

document.addEventListener("keydown", (event) => {
  if (!event.key.match(/^[+-]$/)) return;
  const svg = document.activeElement?.closest?.(".graph-area")?.querySelector("svg") ?? document.querySelector(".graph-area svg");
  if (!svg) return;
  applyZoom(svg, event.key === "+" ? 0.12 : -0.12);
});
