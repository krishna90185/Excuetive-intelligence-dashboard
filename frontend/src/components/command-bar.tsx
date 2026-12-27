"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { screensFor } from "@/lib/nav";

import { Icon } from "./icons";

export function CommandBar({ areas }: { areas: string[] }) {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [text, setText] = useState("");
  const [at, setAt] = useState(0);

  const show = () => {
    setText("");
    setAt(0);
    setOpen(true);
  };

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setText("");
        setAt(0);
        setOpen((value) => !value);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const question = text.trim();
  const options = [
    ...screensFor(areas)
      .filter(([, label]) => label.toLowerCase().includes(question.toLowerCase()))
      .map(([path, label]) => ({ label, icon: label, run: () => router.push(path) })),
    ...(question
      ? [{ label: `Ask: ${question}`, icon: "search", run: () => window.dispatchEvent(new CustomEvent("ask", { detail: question })) }]
      : []),
  ];

  const choose = (index: number) => {
    setOpen(false);
    options[index]?.run();
  };

  return (
    <>
      <button className="btn-light flex items-center gap-2 text-muted" onClick={show}>
        <Icon name="search" /> Search <kbd className="hidden rounded border border-line px-1 text-xs sm:inline">Ctrl K</kbd>
      </button>
      {open && (
        <div className="fixed inset-0 z-40 bg-black/50 p-4 pt-[12vh]" onClick={() => setOpen(false)}>
          <div role="dialog" aria-label="Command bar" className="mx-auto max-w-lg animate-rise overflow-hidden rounded-xl border border-line bg-panel shadow-2xl" onClick={(e) => e.stopPropagation()}>
            <input
              autoFocus
              role="combobox"
              aria-expanded="true"
              aria-controls="commands"
              aria-activedescendant={`command-${at}`}
              aria-label="Search screens or ask a question"
              placeholder="Search screens or ask a question"
              maxLength={500}
              className="w-full border-b border-line bg-transparent px-4 py-3 outline-none"
              value={text}
              onChange={(e) => {
                setText(e.target.value);
                setAt(0);
              }}
              onKeyDown={(e) => {
                if (e.key === "Escape") setOpen(false);
                if (e.key === "Enter") choose(at);
                if (e.key === "ArrowDown") setAt((i) => Math.min(i + 1, options.length - 1));
                if (e.key === "ArrowUp") setAt((i) => Math.max(i - 1, 0));
              }}
            />
            <ul id="commands" role="listbox" aria-label="Results" className="max-h-80 overflow-auto p-2">
              {options.map((option, i) => (
                <li key={option.label} id={`command-${i}`} role="option" aria-selected={i === at}>
                  <button tabIndex={-1} className={`flex w-full items-center gap-3 rounded-lg px-3 py-2 text-left text-sm ${i === at ? "bg-soft" : ""}`} onMouseMove={() => setAt(i)} onClick={() => choose(i)}>
                    <Icon name={option.icon} /> {option.label}
                  </button>
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </>
  );
}
