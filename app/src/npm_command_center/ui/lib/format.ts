export const money = (v: number | null | undefined, digits = 1) => {
  if (v == null || Number.isNaN(v)) return "–";
  const a = Math.abs(v);
  if (a >= 1e9) return `$${(v / 1e9).toFixed(digits + 1)}B`;
  if (a >= 1e6) return `$${(v / 1e6).toFixed(digits)}M`;
  if (a >= 1e3) return `$${(v / 1e3).toFixed(0)}k`;
  return `$${v.toFixed(0)}`;
};
export const pct = (v: number | null | undefined, digits = 1) =>
  v == null || Number.isNaN(v) ? "–" : `${(v * 100).toFixed(digits)}%`;
export const num = (v: number | null | undefined) => (v == null ? "–" : v.toLocaleString("en-US"));
export const days = (v: number | null | undefined) => (v == null ? "–" : `${Math.round(v)}d`);
export const COLORS = {
  navy: "#1B3139",
  lava: "#FF3621",
  green: "#00A972",
  blue: "#2272B4",
  yellow: "#FFAB00",
  maroon: "#98102A",
  gray: "#8A9BA2",
};
