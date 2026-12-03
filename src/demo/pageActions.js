// Round 51: demo shortcuts that belong to the page you're on (e.g. "Use the Jawahar Kala Kendra
// photo" on Create a space) live in Demo controls instead of the page itself. A page registers
// them with usePageDemoAction; the drawer lists them under "On this page".
import { useEffect, useRef, useSyncExternalStore } from 'react';

const actions = new Map();
const listeners = new Set();
let snapshot = [];
const emit = () => { snapshot = [...actions.values()]; listeners.forEach((l) => l()); };

export function usePageDemoAction(id, action) {
  const ref = useRef(action);
  ref.current = action;
  const on = !!action;
  const label = action?.label;
  useEffect(() => {
    if (!on) return undefined;
    actions.set(id, { id, label, run: () => ref.current?.run() });
    emit();
    return () => { actions.delete(id); emit(); };
  }, [id, on, label]);
}

export function usePageDemoActions() {
  return useSyncExternalStore((l) => { listeners.add(l); return () => listeners.delete(l); }, () => snapshot);
}
