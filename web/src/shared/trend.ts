import type { Point, Metric } from "./types";
export function plot(points: Point[], key: Metric, interval: number) {
  const end = points.at(-1)?.t ?? 0;
  let path = "",
    line = "",
    area = "",
    start = 0,
    last = 0,
    previous: number | undefined;
  function complete() {
    if (line) {
      path += line;
      area += line + "L" + last + " 104L" + start + " 104Z";
      line = "";
    }
  }
  for (const item of points) {
    const value = item[key];
    if (
      value === null ||
      (previous !== undefined && item.t - previous > interval * 1600)
    )
      complete();
    previous = item.t;
    if (value === null) continue;
    const x = Math.round((item.t - end + 60000) / 6) / 100;
    if (!line) start = x;
    const y = 100 - value;
    line += (line ? "L" : "M") + x + " " + y + "l0 0";
    last = x;
  }
  complete();
  return { path, area };
}
