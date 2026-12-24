// Иконка Windows Vista нужного размера (обычная и увеличенная для плотных экранов)
interface Props {
  name: string;
  size?: number;
  className?: string;
}

function pick(size: number): number {
  if (size <= 24) return 24;
  if (size <= 48) return 48;
  return 128;
}

export default function Icon({ name, size = 24, className }: Props) {
  const base = pick(size);
  const retina = base === 24 ? 48 : 128;
  return (
    <img
      className={className ? `icon ${className}` : "icon"}
      src={`/icons/${name}-${base}.png`}
      srcSet={`/icons/${name}-${base}.png 1x, /icons/${name}-${retina}.png 2x`}
      width={size}
      height={size}
      alt=""
      aria-hidden="true"
      draggable={false}
    />
  );
}
