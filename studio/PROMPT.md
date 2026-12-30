# SketchyBar · Space 应用字形 A

## 复制下面这段提示词

为 macOS SketchyBar 的 Space 区补画「{应用名}」。以 {参考图路径} 和应用的原生标志为识别依据。先查看 ~/.config/sketchybar/studio/previews/actual.png，再看studio/assets/apps/ 下的 Emacs.svg（Emacs）、Safari.svg（Safari）、kitty.svg（kitty）和 WeChat.svg（微信）。与这些定稿并排设计。

把标志当作一枚和 Chakra Petch Bold 桌面编号并排的字形。先概括两个最能辨认应用的特征，优先保留外轮廓、负空间或独特笔势。保留一到两种代表色，必要时加一档明暗。暖纸色 #ECE8D7 和选中琥珀黄 #EFBF54 上都要清楚。可用墨色 #292D25 和米白 #FFF8E4。移去无辨识作用的底板、细碎纹理、渐变、投影和光泽。圆弧干净，转折克制，不强制像素阶梯。不要为统一而给所有应用套同一个框。

透明 SVG，viewBox 为 0 0 32 32，独立母稿 512 × 512，矢量路径绘制。主体通常占 26–30 单位，主笔约 3–4 单位，重要负空间至少 2 单位，按视觉重心微调。导出透明 32 × 32 PNG，按 16 × 16 pt 显示。图标间距由栏控制。请给出母稿、原尺寸双底对照、与相邻编号和图标并排的预览。以 16 pt 下能一眼认出为验收标准。

## 补图流程

1. 在 `~/.config/sketchybar/studio/` 下操作。以 yabai 报告的应用名为准，保留大小写和空格。未收录应用的参考图保存在 `~/Library/Caches/sketchybar/pixel-icons/`，文件名采用 URL 编码。
2. 直接新增或更新 `assets/apps/应用名.svg`。名称含斜杠时，先在 studio.py 的 app_art 中设置文件名别名。不要修改历史试稿的编号或重新运行旧导出器。
3. 单独预览可用 `rsvg-convert -w 32 assets/apps/Emacs.svg -o /tmp/emacs.png`。按 16 pt 检查纸色、琥珀色和相邻应用。用 `python3 studio.py check` 检查素材。
4. 收到应用指令后运行 `python3 studio.py events`，再用 `../preview /tmp/studio.png` 核对运行画面。没有专属图标时应显示窗口，真正空桌面显示方框。
