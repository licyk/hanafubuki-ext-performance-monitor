import type {
  Sample,
  Reading,
  Metric,
  NumberValue,
  Devices,
  Graphics,
} from "./types";
import type { Translate } from "./strings";

export function bytes(n: NumberValue | undefined) {
  if (n == null) return "—";
  const unit = Math.min(
    4,
    Math.max(0, Math.floor(Math.log2(Math.max(1, n)) / 10)),
  );
  const size = n / 1024 ** unit;
  return (
    Number(size.toFixed(size < 10 ? 2 : 1)) +
    " " +
    ["B", "KiB", "MiB", "GiB", "TiB"][unit]
  );
}
export const percent = (value: NumberValue | undefined, integer = false) =>
  value == null ? "—" : (integer ? Math.round(value) : value) + "%";
export const rate = (value: NumberValue | undefined) =>
  value == null ? "—" : bytes(value) + "/s";
export const degrees = (value: NumberValue | undefined) =>
  value == null ? "—" : Math.round(value) + " °C";
export function capacity(
  used: NumberValue | undefined,
  total: NumberValue | undefined,
) {
  if (total == null) return bytes(used);
  const left = bytes(used),
    right = bytes(total);
  return (
    (left.split(" ")[1] === right.split(" ")[1] ? left.split(" ")[0] : left) +
    " / " +
    right
  );
}
export function selected<T extends { id: string }>(
  group: Devices<T> | undefined,
) {
  return group?.items.find((item) => item.id === group.selected);
}
export function gpuLabel(card: Graphics, index: number) {
  return "GPU " + index + " · " + card.name;
}
export const mainMetrics: Metric[] = ["cpu", "ram", "gpu", "disk"];
export function readings(
  data: Sample | null,
  t: Translate,
): Record<Metric, Reading> {
  const gpu = selected(data?.gpu),
    volume = selected(data?.storage);
  const cpu = data?.cpu,
    ram = data?.ram,
    io = data?.traffic;
  const issue = data?.gpu.issue ?? gpu?.issue ?? null;
  const ioLabel = io?.block ?? t("machine");
  const ioText =
    t("read") +
    " " +
    rate(io?.read) +
    " · " +
    t("write") +
    " " +
    rate(io?.write);
  const vram = gpu?.unified ? t("unified") : capacity(gpu?.used, gpu?.total);
  const desc = gpu?.name ?? t("noMetrics");
  const gi = data?.gpu.items.findIndex((item) => item === gpu) ?? -1;
  const cpuLabel = cpu?.cores.length
    ? cpu.cores.length + " " + t("logical")
    : t(cpu?.issue ?? "waiting");
  return {
    cpu: {
      metric: "cpu",
      icon: "cpu",
      title: t("cpu"),
      value: cpu?.value ?? null,
      detail: cpuLabel,
      more: "",
      issue: cpu?.issue ?? null,
    },
    ram: {
      metric: "ram",
      icon: "memory-stick",
      title: t("ram"),
      value: ram?.value ?? null,
      detail: capacity(ram?.used, ram?.total),
      more: bytes(ram?.available) + " " + t("available"),
      issue: ram?.issue ?? null,
    },
    gpu: {
      metric: "gpu",
      icon: "gpu",
      title: t("gpu") + (gi < 0 ? "" : " " + gi),
      value: gpu?.value ?? null,
      detail: desc,
      more: vram,
      issue,
    },
    vram: {
      metric: "vram",
      icon: "circuit-board",
      title: t("vram"),
      value: gpu?.vram ?? null,
      detail: vram,
      more: desc,
      issue: gpu?.vram == null ? (issue ?? "unsupported") : null,
    },
    disk: {
      metric: "disk",
      icon: "hard-drive",
      title: t("disk"),
      value: volume?.value ?? null,
      detail: (volume?.id ?? "") + "  " + capacity(volume?.used, volume?.total),
      more: ioLabel + " · " + ioText,
      issue: data?.storage.issue ?? volume?.issue ?? null,
    },
  };
}
