// Всплывающие уведомления в правом нижнем углу
import { ReactNode, createContext, useCallback, useContext, useMemo, useRef, useState } from "react";
import Icon from "./Icon";

type Kind = "success" | "error" | "info";

interface Item {
  id: number;
  kind: Kind;
  text: string;
}

interface ToastApi {
  success: (text: string) => void;
  error: (text: string) => void;
  info: (text: string) => void;
}

const ICONS: Record<Kind, string> = {
  success: "firewall_status_1",
  error: "firewall_status_2",
  info: "info",
};

const ToastContext = createContext<ToastApi | null>(null);

export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<Item[]>([]);
  const nextId = useRef(1);

  const dismiss = useCallback((id: number) => {
    setItems((list) => list.filter((item) => item.id !== id));
  }, []);

  const push = useCallback(
    (kind: Kind, text: string) => {
      const id = nextId.current++;
      setItems((list) => [...list.slice(-3), { id, kind, text }]);
      window.setTimeout(() => dismiss(id), 4500);
    },
    [dismiss]
  );

  const api = useMemo<ToastApi>(
    () => ({
      success: (text) => push("success", text),
      error: (text) => push("error", text),
      info: (text) => push("info", text),
    }),
    [push]
  );

  return (
    <ToastContext.Provider value={api}>
      {children}
      <div className="toasts" role="status" aria-live="polite">
        {items.map((item) => (
          <button key={item.id} className={`toast ${item.kind}`} onClick={() => dismiss(item.id)} title="Закрыть">
            <Icon name={ICONS[item.kind]} size={24} />
            <span>{item.text}</span>
          </button>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast(): ToastApi {
  const api = useContext(ToastContext);
  if (!api) throw new Error("useToast нужно вызывать внутри ToastProvider");
  return api;
}
