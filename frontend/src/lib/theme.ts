/** Tema claro/oscuro. Sin elección guardada se sigue al sistema (vía CSS prefers-color-scheme). */

export type Theme = "light" | "dark";
const KEY = "theme";

export function storedTheme(): Theme | null {
  try {
    const v = localStorage.getItem(KEY);
    return v === "light" || v === "dark" ? v : null;
  } catch {
    return null;
  }
}

export function effectiveTheme(): Theme {
  return storedTheme() ?? (window.matchMedia?.("(prefers-color-scheme: dark)").matches ? "dark" : "light");
}

export function applyTheme(theme: Theme | null): void {
  const root = document.documentElement;
  if (theme) root.dataset.theme = theme;
  else delete root.dataset.theme;
  const meta = document.querySelector('meta[name="theme-color"]');
  meta?.setAttribute("content", (theme ?? effectiveTheme()) === "dark" ? "#0b0908" : "#231c18");
}

export function saveTheme(theme: Theme): void {
  try {
    localStorage.setItem(KEY, theme);
  } catch {
    /* almacenamiento bloqueado: el cambio dura solo esta sesión */
  }
  applyTheme(theme);
}
