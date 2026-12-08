const scales = new WeakMap<SVGSVGElement, number>();
document.addEventListener("wheel", (event) => {
  const area = (event.target as HTMLElement).closest?.(".graph-area");
  if (!area) return;
  const svg = area.querySelector("svg");
  if (!svg) return;
  event.preventDefault();
  const current = scales.get(svg) ?? 1;
  const next = Math.min(2.8, Math.max(0.65, current + (event.deltaY < 0 ? 0.12 : -0.12)));
  scales.set(svg, next);
  svg.style.transform = `scale(${next})`;
}, { passive: false });

document.addEventListener("keydown", (event) => {
  if (!event.key.match(/^[+-]$/)) return;
  const svg = document.activeElement?.closest?.(".graph-area")?.querySelector("svg") ?? document.querySelector(".graph-area svg");
  if (!svg) return;
  const current = scales.get(svg) ?? 1;
  const next = Math.min(2.8, Math.max(0.65, current + (event.key === "+" ? 0.12 : -0.12)));
  scales.set(svg, next);
  svg.style.transform = `scale(${next})`;
});
