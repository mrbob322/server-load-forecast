// График истории и прогноза с доверительной полосой и порогами (SVG)
import { MouseEvent, useMemo, useState } from "react";
import { formatAxis, parseTs } from "../format";
import { ForecastPoint, SeriesPoint } from "../types";

interface Props {
  history: SeriesPoint[];
  forecast: ForecastPoint[];
  thresholds: number[];
  unit: string;
  percent: boolean;
}

interface Dot {
  t: number;
  v: number;
  lo: number | null;
  hi: number | null;
  future: boolean;
}

const W = 760;
const H = 340;
const M = { top: 18, right: 20, bottom: 38, left: 54 };

export default function LineChart({ history, forecast, thresholds, unit, percent }: Props) {
  const [hover, setHover] = useState<Dot | null>(null);

  const chart = useMemo(() => {
    const past: Dot[] = history.map((p) => ({ t: parseTs(p.ts), v: p.value, lo: null, hi: null, future: false }));
    const future: Dot[] = forecast.map((p) => ({
      t: parseTs(p.ts),
      v: p.value,
      lo: p.lower,
      hi: p.upper,
      future: true,
    }));
    const all = [...past, ...future];
    if (all.length === 0) return null;

    const tMin = all[0].t;
    let tMax = all[all.length - 1].t;
    if (tMax === tMin) tMax = tMin + 1;

    let yMax = 100;
    if (!percent) {
      const peaks = [...all.map((d) => d.hi ?? d.v), ...thresholds];
      yMax = Math.max(1, Math.max(...peaks) * 1.1);
    }

    const plotW = W - M.left - M.right;
    const plotH = H - M.top - M.bottom;
    const x = (t: number) => M.left + ((t - tMin) / (tMax - tMin)) * plotW;
    const y = (v: number) => M.top + (1 - Math.min(Math.max(v, 0), yMax) / yMax) * plotH;

    const line = (dots: Dot[]) => dots.map((d, i) => `${i === 0 ? "M" : "L"}${x(d.t).toFixed(1)},${y(d.v).toFixed(1)}`).join(" ");

    const joined: Dot[] = past.length > 0 ? [past[past.length - 1], ...future] : future;
    const upper = joined.map((d) => `${x(d.t).toFixed(1)},${y(d.hi ?? d.v).toFixed(1)}`);
    const lower = [...joined].reverse().map((d) => `${x(d.t).toFixed(1)},${y(d.lo ?? d.v).toFixed(1)}`);

    const yTicks = [0, 1, 2, 3, 4].map((i) => (yMax / 4) * i);
    const xTicks = [0, 1, 2, 3, 4, 5].map((i) => tMin + ((tMax - tMin) / 5) * i);

    return {
      all,
      tMin,
      tMax,
      plotW,
      x,
      y,
      yTicks,
      xTicks,
      historyPath: past.length > 1 ? line(past) : "",
      forecastPath: joined.length > 1 && future.length > 0 ? line(joined) : "",
      band: future.length > 0 && forecast.some((p) => p.lower !== null) ? `M${[...upper, ...lower].join(" L")} Z` : "",
      splitX: past.length > 0 && future.length > 0 ? x(future[0].t) : null,
    };
  }, [history, forecast, thresholds, percent]);

  if (!chart) return <p className="state">Для выбранной метрики нет данных.</p>;

  function onMove(event: MouseEvent<SVGSVGElement>) {
    if (!chart) return;
    const rect = event.currentTarget.getBoundingClientRect();
    const sx = ((event.clientX - rect.left) / rect.width) * W;
    const t = chart.tMin + ((sx - M.left) / chart.plotW) * (chart.tMax - chart.tMin);
    let best = chart.all[0];
    for (const d of chart.all) if (Math.abs(d.t - t) < Math.abs(best.t - t)) best = d;
    setHover(best);
  }

  const labelRight = hover !== null && chart.x(hover.t) > W - 230;

  return (
    <div className="chart">
      <div className="legend">
        <span><i className="sw history" /> история</span>
        <span><i className="sw forecast" /> прогноз</span>
        <span><i className="sw band" /> доверительная полоса</span>
        {thresholds.length > 0 && <span><i className="sw threshold" /> порог</span>}
      </div>
      <svg
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label="График истории и прогноза"
        onMouseMove={onMove}
        onMouseLeave={() => setHover(null)}
      >
        {chart.yTicks.map((v) => (
          <g key={v}>
            <line x1={M.left} x2={W - M.right} y1={chart.y(v)} y2={chart.y(v)} className="grid" />
            <text x={M.left - 8} y={chart.y(v) + 4} textAnchor="end" className="tick">
              {v % 1 === 0 ? v : v.toFixed(1)}
            </text>
          </g>
        ))}
        {chart.xTicks.map((t, i) => (
          <text
            key={t}
            x={chart.x(t)}
            y={H - 14}
            textAnchor={i === chart.xTicks.length - 1 ? "end" : "middle"}
            className="tick"
          >
            {formatAxis(t)}
          </text>
        ))}
        <text x={M.left} y={11} className="tick">{unit.trim()}</text>

        {chart.splitX !== null && <line x1={chart.splitX} x2={chart.splitX} y1={M.top} y2={H - M.bottom} className="split" />}
        {thresholds.map((v) => (
          <g key={v}>
            <line x1={M.left} x2={W - M.right} y1={chart.y(v)} y2={chart.y(v)} className="threshold-line" />
            <text x={W - M.right - 4} y={chart.y(v) - 5} textAnchor="end" className="threshold-text">
              порог {v}
            </text>
          </g>
        ))}
        {chart.band && <path d={chart.band} className="band-area" />}
        {chart.historyPath && <path d={chart.historyPath} className="history-line" />}
        {chart.forecastPath && <path d={chart.forecastPath} className="forecast-line" />}

        {hover && (
          <g>
            <line x1={chart.x(hover.t)} x2={chart.x(hover.t)} y1={M.top} y2={H - M.bottom} className="cross" />
            <circle cx={chart.x(hover.t)} cy={chart.y(hover.v)} r={4} className={hover.future ? "dot-forecast" : "dot-history"} />
            <g transform={`translate(${labelRight ? chart.x(hover.t) - 214 : chart.x(hover.t) + 10},${M.top + 4})`}>
              <rect width={204} height={hover.lo !== null ? 52 : 38} rx={6} className="tip" />
              <text x={8} y={16} className="tip-text">{formatAxis(hover.t)} UTC</text>
              <text x={8} y={32} className="tip-text strong">
                {hover.v.toFixed(1)}{unit}
              </text>
              {hover.lo !== null && hover.hi !== null && (
                <text x={8} y={46} className="tip-text">
                  полоса {hover.lo.toFixed(1)} – {hover.hi.toFixed(1)}
                </text>
              )}
            </g>
          </g>
        )}
      </svg>
    </div>
  );
}
