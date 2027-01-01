# Performance monitor for Hanafubuki

[中文](#中文) · [Download the extension ZIP](https://github.com/licyk/hanafubuki-ext-performance-monitor/releases/latest)

Use the title bar to check CPU, memory, GPU and storage while working. Click the widget or press Enter to open the always-on-top monitor. Install the release ZIP in Hanafubuki 0.5.3 or newer and enable it. On first use, the host installs the Python dependencies. No instance setup is needed.

- Choose compact numbers, utilization bars or a one-minute trend independently for each view in **Settings → Performance monitor**. The preview is live. Pick one trend metric or two numeric metrics, an adapter and a volume. Hover or focus the widget for four readings. Use **Show floating monitor** in settings when the title bar is too narrow.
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

The backend listens only on loopback; the snapshot and SSE endpoints require the host bridge bearer token. It sends metric summaries and device names directly to Hanafubuki. It keeps no usage log or list of file names or process commands. The Windows engine calculation groups local counters before publication.

## 中文

在 Hanafubuki 0.5.3 或更高版本中安装扩展 ZIP 并启用。首次运行时宿主会安装 Python 依赖。点击标题栏仪表或按回车可打开置顶浮窗；也可以从设置 → 性能监控 → 显示浮窗进入。

- 分别选择顶部栏和浮窗样式，支持紧凑数字、占用条和最近一分钟趋势图。设置页可实时预览。数字模式可选两项，趋势模式可选一项。悬停或聚焦挂件会显示 CPU、内存、GPU 和磁盘四项读数。
- 拖动浮窗顶部移动位置。齿轮进入设置，详情列出逻辑处理器、各张显卡与各个卷，返回箭头回到主视图。按 Esc 或点击关闭只收起浮窗。暂停会同时暂停所有视图，停用扩展后释放采集器。
- 所有视图共用一个采样器。采样间隔可选 1、2 或 5 秒，容量约每 10 秒更新一次。仅在内存中保留一分钟趋势。首帧、暂停后首帧和计数器重置后的速率显示“—”。缺失与真实的零值分开显示。选定设备断开后可重新连接或切回自动。
- 内存已用量按总量减可用量计算。显卡按设备列出核心利用率、显存和温度，具体取决于驱动。共享内存、统一内存和驱动保留空间分别标注。旧版 NVML 可能将保留空间算入已用量。
- 卷容量和设备速率分别采集。读写速率使用单调时钟和累计字节差计算。无法对应到设备时标注“整机”。不探测远程文件系统的容量。
- 扩展无需联网或实例权限。设备名称和指标经宿主发送给本地视图，不记录长期日志、文件清单或进程命令行。

## Development

The host supplies the v2 Python SDK; runtime dependencies are private to the extension, using the host-managed Standalone Python and PYTHONUSERBASE. The following commands use uv's isolated development tool cache, not a local project virtual environment. Tests cover live collectors, missing devices, paused sampling, an actual supervised HTTP backend against a mock Host Bridge, and two authenticated SSE streams.

```sh
cd web
npm ci
bun run check
bun run test
bun run build
bun run test:bundle
cd ..
uv run --no-project --with-requirements requirements.txt --with hanafubuki-extension==0.5.3 --with pytest --with jsonschema --with ruff python -m pytest -q
uv run --no-project --with ruff ruff check backend tests scripts
python scripts/package.py
```

Collectors and sampling remain independent. `backend/protocol/` owns the authenticated snapshot/SSE service and settings reconciliation. `web/src/index.ts` registers native Vue 3 slots and floating components through the SDK; `dist/index.js` shares the host's runtime and is not committed. CSS is scoped to the monitor. UI preferences keep their existing keys. The ZIP only contains the manifest, built ESM/CSS, Python runtime files, requirements, license and README.

### Updating from v1 (0.1.x)

Upgrade Hanafubuki to 0.5.3 or newer, then install this new ZIP once. The v1 manifest/iframe/stdio layout and old feed are deliberately replaced by the v2 `extension.json` and `latest.json` schema. The same extension ID and setting keys are retained. The standalone sampler and collectors are unchanged.

从 0.1.x 升级：先升级宿主到 0.5.3 或更新版本，再手动安装一次新 ZIP。v2 使用新的清单、本地 HTTP/SSE 后端和原生 Vue 前端，后续通过 `latest.json` 更新。扩展 ID、设置键及采集核心保持不变。

Push a matching `vX.Y.Z` Git tag after the verification workflow passes. The publishing workflow builds the extension, checks the tag against `extension.json`, and publishes the ZIP and SHA-256 update feed automatically.