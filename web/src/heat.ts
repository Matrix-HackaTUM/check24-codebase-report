const STOPS: [number, [number, number, number]][] = [
  [0, [220, 227, 224]],
  [0.8, [176, 203, 192]],
  [0.93, [226, 177, 60]],
  [1, [194, 59, 34]],
];

export const COLD = "#E6EAE8";
export const CYCLE = "#5B3FD1";
export const INK = "#1E2B32";

export function heat(value: number): string {
  if (!value) return COLD;
  for (let i = 1; i < STOPS.length; i++) {
    const [x1, c1] = STOPS[i];
    if (value <= x1) {
      const [x0, c0] = STOPS[i - 1];
      const t = (value - x0) / (x1 - x0);
      const mix = c0.map((c, k) => Math.round(c + (c1[k] - c) * t));
      return `rgb(${mix.join(",")})`;
    }
  }
  return `rgb(${STOPS[STOPS.length - 1][1].join(",")})`;
}

export const HEAT_LEGEND = [0, 0.5, 0.8, 0.9, 0.95, 0.99, 1].map((v) => heat(v || 0.0001));
