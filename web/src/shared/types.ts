export interface Client {
  onLocale(fn: (locale: string) => void): () => void;
  onBackend(fn: (status: { state: string }) => void): () => void;
  state<T>(): Promise<T>;
  onState<T>(fn: (value: T) => void): () => void;
  getSettings(): Promise<{ values: Record<string, unknown> }>;
  onSettings(fn: (values: Record<string, unknown>) => void): () => void;
  patchSettings(patch: Partial<Settings>): Promise<{ values: Record<string, unknown> }>;
  openWindow(id: string): Promise<void>;
  closeWindow(): Promise<void>;
  startWindowDrag(): Promise<void>;
}
export type Metric = "cpu" | "ram" | "gpu" | "vram" | "disk";
export type Style = "trend" | "bars" | "numbers";
export type NumberValue = number | null;
export type Settings = {
  interval: "1" | "2" | "5";
  paused: boolean;
  primary: Metric;
  secondary: Metric;
  toolbarStyle: Style;
  floatingStyle: Style;
  gpu: string;
  volume: string;
};
export type Issue =
  "baseline" | "timeout" | "unavailable" | "missing" | "reset" | "unsupported";
export interface Measurement {
  value: NumberValue;
  issue: Issue | null;
}
export interface Graphics extends Measurement {
  id: string;
  name: string;
  source: string;
  used: NumberValue;
  total: NumberValue;
  shared: NumberValue;
  reserved: NumberValue;
  unified: boolean;
  temperature: NumberValue;
  vram: NumberValue;
}
export interface Volume extends Measurement {
  id: string;
  device: string;
  block: string | null;
  used: NumberValue;
  total: NumberValue;
  free: NumberValue;
}
export interface Devices<T> {
  items: T[];
  selected: string | null;
  issue: Issue | null;
}
export type Point = Record<Metric, NumberValue> & { t: number };
export interface Sample {
  timestamp: number;
  elapsedMs: number;
  cpu: Measurement & { cores: number[] };
  ram: Measurement & {
    total: NumberValue;
    used: NumberValue;
    available: NumberValue;
  };
  gpu: Devices<Graphics>;
  storage: Devices<Volume>;
  traffic: {
    read: NumberValue;
    write: NumberValue;
    block: string | null;
    issue: Issue | null;
  };
  history: Point[];
}
export interface Packet {
  session: string;
  seq: number;
  interval: number;
  paused: boolean;
  sample: Sample | null;
}
export interface Reading {
  metric: Metric;
  title: string;
  icon: string;
  value: NumberValue;
  detail: string;
  more: string;
  issue: Issue | null;
}
