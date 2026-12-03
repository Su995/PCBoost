# PCBoost

> **官网**：[su995.github.io/PCBoost](https://su995.github.io/PCBoost/)

本机自用的 Windows 性能监控与优化工具，界面参考鲁大师那类软件，但去掉了所有商业套路：
没有会员、没有广告、没有"一键加速 300%"这种假指标。

用 Python 3.12 + PySide6 写成，传感器走 LibreHardwareMonitor + NVML 直连，
打包成单文件 exe 和安装包。

## 适配范围

| 项目 | 支持 |
|---|---|
| 操作系统 | **仅 Windows 10 / 11 x64**，需要管理员权限 |
| CPU | Intel / AMD 全系列（LHM + PawnIO 驱动） |
| NVIDIA 显卡 | GeForce / RTX / Quadro，NVML 直连快路径（0.17 ms） |
| AMD / Intel 显卡 | Radeon、核显，自动退回 LHM 读取（每 2 秒一次） |
| 硬盘 | NVMe / SATA SSD / 机械盘 |
| 主板 | 主流 SuperIO 芯片（主板温度、机箱风扇） |

**不支持**：Linux、macOS、Win7/8、32 位系统。虚拟机可运行但传感器通常读不到。

Intel + NVIDIA 平台做过完整实测；AMD 平台是代码层面支持（LHM 本身兼容），
未做实机验证，个别型号若字段显示 `--`，跑 `python tools/check_sensors.py`
把输出给我补映射即可。双显卡目前只读 NVML 枚举到的第 0 块。

## 五个页面

| 页面 | 内容 |
|---|---|
| 硬件监控 | CPU / 显卡 / 主板 / 硬盘温度，风扇转速，各项负载与频率；硬件明细与设备信息 |
| 首页 | CPU / GPU 卡片、系统垃圾扫描与清理、内存占用、高占用进程列表 |
| 进程调优 | 三条实时曲线（流畅度 / CPU / 内存）+ 异常进程日志 |
| 开机启动 | 读注册表 Run 项和启动文件夹，逐项开关，标出建议禁用的项 |
| 服务管理 | 常用服务按用途分组（打印、蓝牙、VPN、远程控制等），整组或单项开关 |

## 温度浮窗

点标题栏左上角的 **◱**（或托盘菜单勾选「温度浮窗」），主界面会收起，只留一个置顶小窗显示 CPU / 显卡温度和负载。

- 拖动小窗换位置，位置会记住；双击或点右上角 × 还原主界面
- 右键菜单可以取消置顶、还原、退出
- 浮窗模式下仍然每秒刷新温度和负载，但**不扫描进程**，占用和停留在硬件监控页差不多
- 托盘图标双击随时可以退回主界面

优化动作（清理、整理空闲进程、禁用建议启动项）点击后按钮会显示旋转进度圈并变成「优化中…」，
任务结束自动复原，不会重复点击。

## 自己不能拖慢系统

一个"优化工具"如果自己吃 CPU，那就是本末倒置。所以采样做了分层，
不同数据用不同刷新频率：

| 项目 | 频率 | 单次耗时 |
|---|---|---|
| CPU / 内存 负载 | 1 秒 | 约 1.3 ms |
| 显卡（NVML 直连） | 1 秒 | 约 0.2 ms |
| 进程扫描 | 2 秒 | 约 14 ms |
| CPU 温度 / 功耗 | 5 秒 | 约 241 ms |
| 主板 / 机箱风扇 | 5 秒 | 约 5 ms |
| 硬盘 SMART | 30 秒 | 约 144 ms |

实测占用（`tools/bench5.py`、`tools/live_test.py`）：

| 场景 | 单核占用 | 整机占用（20 线程） |
|---|---|---|
| 停留在硬件监控 / 首页 | 5.1% | 0.25% |
| 切到进程 / 启动 / 服务页 | 0.9% | 0.04% |
| 温度浮窗（置顶小窗） | ≈ 硬件监控页，约 5% | ≈ 0.2% |
| 隐藏到托盘 | 0.02% | 0.003% |

常驻内存约 220 MB，稳态 23 个线程，其中只有 1 个是本程序创建的采样线程。

长跑观察（`tools/longrun_mem.py`）：停在进程页跑 7~10 分钟，RSS 在第 1 分钟随 .NET / Qt 预热升到约 208 MB，
之后基本持平（第 6 分钟 GC 后回落到约 198 MB）。曲线 120 点、日志 300 条、历史 120 点都封顶，没有持续增长。

几个关键点：

- **显卡不用 LibreHardwareMonitor**。它走 NVAPI 读一次要 77 ms，改用 `nvml.dll` ctypes 直连只要 0.17 ms，快 450 倍。代价是 NVML 不提供转速，所以显卡风扇显示百分比。
- **CPU 温度 5 秒才读一次**。装了 PawnIO 驱动后 LHM 的 CPU 有 87 个传感器（每核心温度、每线程负载、每核频率），单次 Update 要 241 ms——这是逐核读 MSR 的固有开销。温度受热惯性影响，5 秒完全够；CPU 负载走 psutil，仍然是每秒刷新。
- **页面感知**。只有硬件监控页和首页需要温度，切到其他页时这 241 ms 直接跳过。

## 运行

```bash
pip install PySide6 psutil pythonnet
python main.py
```

CPU 温度 / 主板温度 / 机箱风扇需要 PawnIO 签名驱动（开源，来自 winget 官方源）：

```bash
winget install namazso.PawnIO
```

也可以直接点硬件监控页右上角的「安装传感器驱动」，程序会调用 winget 装好并自动重载传感器。

## 打包

```bash
python build.py              # 便携单文件 exe → dist/PCBoost.exe
python build.py --console    # 带控制台的调试版，能看报错
```

安装包用 Inno Setup 6：

```bash
"C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer.iss
```

## 换图标

设计稿放 `assets/icon_src.jpg`（白底圆角方形即可），然后：

```bash
python tools/make_icon.py
```

脚本会自动找出主体包围盒、把白底抠成透明、边缘羽化，输出 16/24/32/48/64/128/256 七档 ico
（小尺寸单独锐化）和界面用的 png。

## 自检工具

```bash
python tools/selftest.py         # 界面自检，五个页面各截一张图
python tools/selftest_float.py   # 浮窗自检：显隐、数据转发、采样状态切换
python tools/audit.py            # 功能审计：清理过滤、回收站、启动项、服务、传感器
python tools/bench5.py           # 性能实测，三种场景的每秒占用
python tools/live_test.py 60     # 真实跑 60 秒，从外部测 CPU / 内存 / 线程
python tools/longrun_mem.py 600  # 停在进程页跑 10 分钟，观察内存是否增长
python tools/check_bundle.py     # 检查 exe 里该有的模块和资源是否齐全
python tools/thread_base.py      # 线程基线，区分框架自带和本程序新增
```

都是只读的，不会删真实文件（清理过滤逻辑用临时目录做隔离测试）。

## 目录结构

```
main.py              程序入口
theme.py             配色与全局样式
core/                采集层
    sensors.py       LibreHardwareMonitor 封装与传感器归一化
    nvml.py          显卡 NVML 直连
    monitor.py       采样线程（分层调度）
    cleaner.py       垃圾扫描与清理
    startupmgr.py    开机启动项
    svcmgr.py        服务管理
ui/                  界面层
    widgets.py       自绘控件（环形仪表、开关、折线图、矢量图标）
    mini_window.py   置顶温度浮窗
    page_*.py        五个页面
vendor/LHM/          LibreHardwareMonitor 的 .NET 组件
assets/              图标（设计稿 + 生成的 ico/png）
tools/               自检与基准脚本
build.py             打包脚本
installer.iss        安装包脚本
```

## 关于"内存一键优化"

没做成那种把进程工作集强行换出到页面文件的假优化——任务管理器数字会变好看，
但下次访问要重新读盘，实际更卡。这里的"内存优化"只对长时间空闲的进程做，
并会如实告诉你换出了多少，不吹效果。

注册表清理同理，收益接近零、风险不小，没有做。
