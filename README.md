# Performance monitor for Hanafubuki

[中文](#中文) · [Download the extension ZIP](https://github.com/licyk/hanafubuki-ext-performance-monitor/releases/latest)

Use the title bar to check CPU, memory, GPU and storage while working. Click the widget or press Enter to open the always-on-top monitor. Install the release ZIP in Hanafubuki 0.4.76 or a newer 0.4 release and enable it. On first use, the host installs the Python dependencies. No instance setup is needed.

- Choose compact numbers, utilization bars or a one-minute trend independently for each view in **Settings → Extensions → Performance monitor**. The preview is live. Pick one trend metric or two numeric metrics, an adapter and a volume. Hover or focus the widget for four readings. In a narrow window use the title bar's overflow menu or **Show floating monitor** in settings.
- Drag the monitor by its header. Pause and resume with the toolbar button. The gear changes preferences, **Details** shows logical processors and all adapters and volumes, and the back arrow returns to the dashboard. Close with **×** or Escape to leave title bar sampling running.
- Both views share one backend cadence of 1, 2 or 5 seconds. The device list refreshes periodically, volume capacities about every ten seconds. Recent samples are held in memory for up to one minute. Pausing stops new sampling in all views. Dashboard preferences persist. Disable the extension to release the sampler and driver sessions.
- **—** means a baseline is pending or a metric is unavailable. A real zero stays zero. Missing devices, stale data and interrupted counters are identified separately. Select **Automatic** or reconnect the device to restore a missing selection. Some drivers do not expose every field.

### Reading the values

| Reading | Meaning |
| --- | --- |
| CPU | System utilization since the previous sample, plus logical processors in Details. The first sample after a pause establishes a baseline. |
| Memory | Used is total minus available. Capacity uses binary units. |
| GPU | Per-device utilization, dedicated video memory and temperature when available. Shared memory and driver reservations are distinct. NVIDIA uses NVML with a bounded `nvidia-smi` fallback. New drivers expose reserved memory separately. |
| Other GPUs | Linux uses DRM sysfs for available AMD and Intel fields. Windows uses DXGI and PDH with the busiest GPU engine per adapter. macOS reads IOAccelerator counters and display inventory. Unified memory is labeled, without treating per-process allocations as device load. |
| Storage | Capacity belongs to the selected mount. Read and write rates use byte deltas and elapsed time for a matching block device. **Whole system** indicates no reliable volume-to-device mapping. Network volumes are excluded. |

The extension does not request network or instance permissions. It publishes metric summaries and device names within Hanafubuki. It keeps no usage log or list of file names or process commands. The Windows engine calculation groups local counters before publication.

## 中文

在 Hanafubuki 0.4.76 及以上的 0.4 系列版本中安装发行 ZIP 并启用。首次启用时宿主会安装 Python 依赖。顶部栏会显示整机读数，点击或按回车键打开置顶悬浮窗。窗口较窄时可从顶部栏更多菜单，或“设置 → 扩展 → 性能监测 → 显示悬浮窗”进入。

- 分别选择顶部栏和浮窗样式，支持紧凑数字、占用条和最近一分钟趋势图。设置页可实时预览。数字模式可选两项，趋势模式可选一项。悬停或聚焦挂件会显示 CPU、内存、GPU 和磁盘四项读数。
- 拖动浮窗顶部移动位置。齿轮进入设置，详情列出逻辑处理器、各张显卡与各个卷，返回箭头回到主视图。按 Esc 或点击关闭只收起浮窗。暂停会同时暂停所有视图，停用扩展后释放采集器。
- 所有视图共用一个采样器。采样间隔可选 1、2 或 5 秒，容量约每 10 秒更新一次。仅在内存中保留一分钟趋势。首帧、暂停后首帧和计数器重置后的速率显示“—”。缺失与真实的零值分开显示。选定设备断开后可重新连接或切回自动。
- 内存已用量按总量减可用量计算。显卡按设备列出核心利用率、显存和温度，具体取决于驱动。共享内存、统一内存和驱动保留空间分别标注。旧版 NVML 可能将保留空间算入已用量。
- 卷容量和设备速率分别采集。读写速率使用单调时钟和累计字节差计算。无法对应到设备时标注“整机”。不探测远程文件系统的容量。
- 扩展无需联网或实例权限。设备名称和指标经宿主发送给本地视图，不记录长期日志、文件清单或进程命令行。

## Development

Use a Python 3.11+ virtual environment and Node.js with npm and Bun. The tests exercise the real machine when a driver is available. They also cover offline volumes, partial telemetry, device changes, suspended counters, the Kardia guest and settings propagation.

```sh
python -m pip install -r requirements.txt 'pykardia[host]==0.7.0' pytest ruff ty
python -m ruff check backend tests scripts
python -m ty check backend tests scripts
python -m pytest -q
cd web
npm ci
bun run check
bun run test
bun run build
cd ..
python scripts/package.py
```

`backend/collectors/` owns device reads, `backend/sampling/` owns timing and history, and `backend/protocol/` binds the host. `web/src/` builds the committed `ui/`. The package script creates an installable ZIP and `dist/latest-0.4.76.json` with its SHA-256.

### Updating from 0.1.0

Upgrade Hanafubuki to 0.4.76 or a newer 0.4 release first, then install the new ZIP manually once. Subsequent updates use `latest-0.4.76.json`.

从 0.1.0 升级时，先将宿主升级到 0.4.76 或更高的 0.4 系列版本，再手动安装一次新 ZIP。之后可在宿主内检查更新。

When publishing, attach the ZIP and `latest-0.4.76.json`. Keep the original 0.1.0 `latest.json` unchanged alongside them for older clients. Verify that it still points to the original 0.1.0 archive. Older hosts select updates by platform and architecture before reading the ZIP's host requirement.
