"use client";

import { useSyncExternalStore } from "react";

import { Icon } from "./icons";

function watch(changed: () => void) {
  const observer = new MutationObserver(changed);
  observer.observe(document.documentElement, { attributeFilter: ["class"] });
  return () => observer.disconnect();
}

export function ThemeToggle() {
  const dark = useSyncExternalStore(watch, () => document.documentElement.classList.contains("dark"), () => false);
  const toggle = () => {
    document.documentElement.classList.toggle("dark", !dark);
    localStorage.setItem("theme", dark ? "light" : "dark");
  };
  return (
    <button className="btn-light !px-2" onClick={toggle} aria-label={`Switch to ${dark ? "light" : "dark"} theme`}>
      <Icon name={dark ? "sun" : "moon"} />
    </button>
  );
}
