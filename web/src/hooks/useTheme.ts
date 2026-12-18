import { useCallback, useEffect, useState } from "react";

export type Theme = "dark" | "light" | "auto";

const STORAGE_KEY = "luna.theme";

function resolve(theme: Theme): "dark" | "light" {
  if (theme !== "auto") return theme;
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

export function useTheme() {
  const [theme, setThemeState] = useState<Theme>(() => {
    const stored = localStorage.getItem(STORAGE_KEY) as Theme | null;
    return stored ?? "dark";
  });

  const apply = useCallback((value: Theme) => {
    document.documentElement.dataset.theme = resolve(value);
  }, []);

  useEffect(() => {
    apply(theme);
    localStorage.setItem(STORAGE_KEY, theme);
    if (theme !== "auto") return;
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const listener = () => apply("auto");
    media.addEventListener("change", listener);
    return () => media.removeEventListener("change", listener);
  }, [theme, apply]);

  const setTheme = useCallback((value: Theme) => setThemeState(value), []);
  const cycle = useCallback(
    () => setThemeState((prev) => (prev === "dark" ? "light" : prev === "light" ? "auto" : "dark")),
    [],
  );

  return { theme, setTheme, cycle };
}
