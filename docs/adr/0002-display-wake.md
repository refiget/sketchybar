# 双屏唤醒时复用 SketchyBar 窗口

2026-12-11 在 macOS 15.7.9 上试用 [SketchyBar PR #847](https://github.com/FelixKratz/SketchyBar/pull/847)，固定提交为 `d0e2ab0ddfeae0fbabb5c499c53327025dd350b0`。上游实现负责在显示器及其排列相同时复用原生栏窗口。配置层按显示器 UUID 缓存布局，活动屏切换只更新焦点，显示器配置变化和唤醒才核对布局。试用期间已停用备用栏和像素采样。

## 实测

内屏和一块外屏共加载 106 个项目。12:53:35 和 12:53:41 的两次唤醒事件后，两块屏顶部各 49 个窗口的进程 ID 与窗口 ID 均与试用基线一致。最后一次布局检查命中缓存，用户反馈开盖后状态栏出现明显更快。此次验证覆盖屏幕排列未变的双屏场景；实际首帧时间、睡眠期间拔插和缩放变化仍待验证。

## 版本与恢复

本机 Homebrew 保留 v2.24.1。试用构建自报 v2.24.0，版本核对以 Git 提交和运行路径为准：

```sh
trial="$HOME/Library/Caches/sketchybar/upstream-847"
git -C "$trial" rev-parse HEAD
launchctl print "gui/$(id -u)/local.sketchybar.upstream-847"
```

试用服务只加载到当前登录会话。重新登录会启动 Homebrew 正式版。要在本次登录中提前恢复：

```sh
domain="gui/$(id -u)"
launchctl bootout "$domain/local.sketchybar.upstream-847" &&
  launchctl bootstrap "$domain" "$HOME/Library/LaunchAgents/sh.brew.sketchybar.plist"
```

本机试用构建仍在缓存目录时，可再次切换：

```sh
domain="gui/$(id -u)"
launchctl bootout "$domain/sh.brew.sketchybar" &&
  launchctl bootstrap "$domain" "$HOME/Library/Caches/sketchybar/upstream-847/trial.plist"
```

布局日志保存在 `~/Library/Logs/sketchybar/layout.log`。同一条 `trace` 可对照等锁、查询显示器和布局更新的耗时；计时起点是插件收到事件。
