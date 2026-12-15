import fields from "../../../schemas/settings.json";
import type { Settings } from "./types";

const strings = {
  title: ["Performance", "性能监测"],
  open: ["Show floating monitor", "显示悬浮窗"],
  close: ["Close", "关闭"],
  back: ["Back", "返回"],
  settings: ["Display settings", "显示设置"],
  devices: ["Devices", "设备"],
  style: ["Appearance", "样式"],
  toolbar: ["Title bar", "顶部栏"],
  floating: ["Floating monitor", "悬浮窗"],
  preview: ["Live preview", "实时预览"],
  live: ["Live", "实时"],
  none: ["—", "—"],
  pause: ["Pause sampling", "暂停采样"],
  resume: ["Resume sampling", "恢复采样"],
  paused: ["Paused", "已暂停"],
  drag: ["Drag to move", "拖动以移动"],
  details: ["All devices", "所有设备"],
  more: ["Details", "详情"],
  age: ["Last sample", "上次采样"],
  trend: ["Last 60 s", "最近 60 秒"],
  cpu: ["CPU", "CPU"],
  ram: ["Memory", "内存"],
  gpu: ["GPU", "GPU"],
  vram: ["VRAM", "显存"],
  disk: ["Disk", "磁盘"],
  shared: ["Shared", "共享内存"],
  unified: ["Unified memory", "统一内存"],
  reserved: ["Driver reserved", "驱动保留"],
  logical: ["logical processors", "个逻辑处理器"],
  available: ["available", "可用"],
  read: ["Read", "读"],
  write: ["Write", "写"],
  machine: ["Whole system", "整机"],
  auto: ["Automatic", "自动"],
  cores: ["Logical processors", "逻辑处理器"],
  volume: ["Volume", "磁盘卷"],
  metrics: ["Sampling", "采样"],
  intervalHint: [
    "One sampler feeds all views. Only the last minute stays in memory.",
    "所有视图共用一个采样器，仅在内存中保留最近一分钟的趋势。",
  ],
  toolbarHint: [
    "Point to or focus the widget to reveal four readings. Open it from the overflow menu on smaller windows.",
    "悬停或聚焦挂件即可查看四项读数。窗口较窄时从顶部栏的更多菜单进入。",
  ],
  offline: ["Backend offline", "后端离线"],
  stale: ["No recent sample", "数据已过期"],
  baseline: ["Waiting for the next interval", "等待下一次采样"],
  timeout: ["Device took too long to respond", "设备响应超时"],
  missing: [
    "Device disconnected. Select another device.",
    "设备已断开，请重新选择。",
  ],
  reset: [
    "Counter reset. Waiting for the next interval.",
    "计数器已重置，等待下一次采样。",
  ],
  unavailable: ["No reading available", "暂无读数"],
  unsupported: ["Driver does not report this metric", "驱动未提供该指标"],
  error: ["Action failed. Try again.", "操作失败，请重试。"],
  retry: ["Retry", "重试"],
  waiting: ["Waiting for data", "等待采样"],
  noMetrics: ["No supported adapter detected", "未检测到支持的显卡"],
  noVolume: ["No local volume found", "未找到本地卷"],
  sampleCost: ["Sampling time", "采样用时"],
  used: ["Used", "已用"],
  total: ["Total", "总量"],
  temp: ["Temperature", "温度"],
  missingDevice: ["Unavailable", "不可用"],
  selectGPU: ["Select GPU", "选择显卡"],
  selectVolume: ["Select volume", "选择卷"],
} as const;
export type Key = keyof typeof strings;
export type Translate = (key: Key) => string;
export function translate(locale: string, key: Key) {
  return strings[key][locale.toLowerCase().startsWith("zh") ? 1 : 0];
}
export const defaults = Object.fromEntries(
  fields.map((field) => [field.key, field.default]),
) as Settings;
export function choices(name: keyof Settings, locale: string) {
  const field = fields.find((field) => field.key === name)!;
  const lang = locale.toLowerCase().startsWith("zh") ? "zh" : "en";
  return {
    title: field.label.text[lang],
    items: (field.options ?? []).map((option) => ({
      value: option.value,
      label: option.label.text[lang],
    })),
  };
}
