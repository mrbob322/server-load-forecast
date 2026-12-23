// Лёгкий снег на фоне; выключается кнопкой в меню и при настройке «уменьшить анимацию»
import { ReactNode, createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";

const KEY = "slf_snow";

interface SnowState {
  enabled: boolean;
  toggle: () => void;
}

const SnowContext = createContext<SnowState>({ enabled: false, toggle: () => undefined });

function readSetting(): boolean {
  try {
    return localStorage.getItem(KEY) !== "off";
  } catch {
    return true;
  }
}

interface Flake {
  x: number;
  y: number;
  r: number;
  speed: number;
  drift: number;
  phase: number;
  alpha: number;
}

function SnowCanvas({ enabled }: { enabled: boolean }) {
  const ref = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = ref.current;
    if (!canvas || !enabled) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    let width = 0;
    let height = 0;
    let frameId = 0;
    let flakes: Flake[] = [];

    const make = (randomY: boolean): Flake => ({
      x: Math.random() * width,
      y: randomY ? Math.random() * height : -10,
      r: 0.8 + Math.random() * 1.9,
      speed: 18 + Math.random() * 34,
      drift: 8 + Math.random() * 14,
      phase: Math.random() * Math.PI * 2,
      alpha: 0.35 + Math.random() * 0.5,
    });

    const resize = () => {
      width = canvas.width = window.innerWidth;
      height = canvas.height = window.innerHeight;
      const count = Math.min(70, Math.floor(width / 22));
      flakes = Array.from({ length: count }, () => make(true));
    };

    let last = performance.now();
    const frame = (now: number) => {
      const dt = Math.min(0.05, (now - last) / 1000);
      last = now;
      ctx.clearRect(0, 0, width, height);
      for (let i = 0; i < flakes.length; i++) {
        const f = flakes[i];
        f.y += f.speed * dt;
        f.phase += dt;
        f.x += Math.sin(f.phase) * f.drift * dt;
        if (f.y > height + 10) flakes[i] = make(false);
        ctx.beginPath();
        ctx.fillStyle = `rgba(255,255,255,${f.alpha})`;
        ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2);
        ctx.fill();
      }
      frameId = requestAnimationFrame(frame);
    };

    resize();
    window.addEventListener("resize", resize);
    frameId = requestAnimationFrame(frame);
    return () => {
      cancelAnimationFrame(frameId);
      window.removeEventListener("resize", resize);
      ctx.clearRect(0, 0, width, height);
    };
  }, [enabled]);

  return <canvas ref={ref} className="snow" aria-hidden="true" />;
}

export function SnowProvider({ children }: { children: ReactNode }) {
  const [enabled, setEnabled] = useState(readSetting);

  const toggle = useCallback(() => {
    setEnabled((value) => {
      const next = !value;
      try {
        localStorage.setItem(KEY, next ? "on" : "off");
      } catch {
        return next;
      }
      return next;
    });
  }, []);

  const value = useMemo(() => ({ enabled, toggle }), [enabled, toggle]);
  return (
    <SnowContext.Provider value={value}>
      <SnowCanvas enabled={enabled} />
      {children}
    </SnowContext.Provider>
  );
}

export function useSnow(): SnowState {
  return useContext(SnowContext);
}
