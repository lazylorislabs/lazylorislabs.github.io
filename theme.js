// Light or dark page: the setting of the system, until the visitor picks the other one.
const root = document.documentElement, system = matchMedia("(prefers-color-scheme: dark)");
const picked = () => { try { return localStorage.getItem("theme"); } catch { return null; } };

// Pictures and the colour of the browser bar are chosen by media queries, which only know the system setting.
function show(theme) {
  theme ? root.dataset.theme = theme : delete root.dataset.theme;
  for (const el of document.querySelectorAll("[data-media], [media*='prefers-color-scheme']")) {
    el.dataset.media ??= el.media;
    el.media = !theme ? el.dataset.media : el.dataset.media.includes(theme) ? "all" : "not all";
  }
}

show(picked());
addEventListener("DOMContentLoaded", () => {
  show(picked());
  // A tool picked in the index: the index closes, so its tool is on the page again when the browser goes to it.
  const index = document.querySelector(".tool-index");
  index?.addEventListener("click", (e) => { if (e.target.closest("a")) index.open = false; });
  document.querySelector(".theme")?.addEventListener("click", () => {
    const now = system.matches ? "dark" : "light", next = (root.dataset.theme ?? now) === "dark" ? "light" : "dark";
    const theme = next === now ? null : next;
    try { theme ? localStorage.setItem("theme", theme) : localStorage.removeItem("theme"); } catch {}
    show(theme);
  });
});
addEventListener("storage", (e) => { if (e.key === "theme" || e.key === null) show(picked()); });
