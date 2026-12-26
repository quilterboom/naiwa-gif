---
name: naiwa-gif
version: 1.0.2
display_name: 奶蛙动图生成器
display_name_en: Naiwa GIF Maker
description: 生成奶蛙（Naiwa，黄色青蛙形态网络迷因形象）动图/GIF 表情包。当用户提到"奶蛙动图"、"奶蛙GIF"、"奶蛙表情包"、"生成奶蛙"、"做个奶蛙动图"、"奶蛙动画"、"奶蛙呆呆/呆萌表情"、"奶蛙大笑"等需求时使用本技能。固定两步工作流：第一步先询问 GIF 的场景/动作/表情气质，第二步根据场景分帧生成图片并合成为 GIF 动图。支持呆呆/呆萌、贱贱/欠揍、魔性癫笑等多种表情气质，用户已明确说出场景时可直接跳过询问进入生成。
description_zh: 生成奶蛙（Naiwa，黄色青蛙形态网络迷因形象）动图/GIF 表情包。两步工作流，先询问场景、动作和表情气质，再分帧或图生视频生成并合成为丝滑循环 GIF。支持呆萌、贱贱、魔性癫笑等多种表情气质，自定义文字标语（横幅/角标/嘴里喊话气泡）与慢速调节。当用户提到奶蛙动图、奶蛙 GIF、奶蛙表情包、生成奶蛙等需求时使用。
description_en: Generate smooth looping GIFs and stickers of Naiwa (Milk Frog), the yellow frog-like internet meme character. Two-step workflow, first ask for the scene, action and mood, then generate frames or image-to-video and assemble the GIF. Supports cute, cheeky and crazy-laugh moods, customizable captions (banner, corner, shout bubble) and speed control. Use for Naiwa GIF, Naiwa sticker or Naiwa animation requests.
agent_created: true
---

# 奶蛙动图生成

根据用户描述的场景，生成奶蛙（Naiwa，黄色梨形身材、绿色大凸眼的青蛙形态迷因形象）主题的 GIF 动图/表情包：分帧生成角色图片，再用脚本合成为循环动图。

## 工作流总览

```
第 1 步 询问场景 → 第 2 步 设计分帧 → 第 3 步 生成帧图 → 第 4 步 合成 GIF → 第 5 步 交付
```

## 第 1 步：询问 GIF 内容场景

先向用户确认动图内容，不要直接生成。若用户在需求里已说清场景（如"奶蛙打招呼动图"），跳过询问直接进入第 2 步，但缺省参数仍按下表默认值执行。

用 AskUserQuestion 一次性收集以下信息：

| 问题 | 选项示例 | 默认值 |
|------|----------|--------|
| 动图场景/动作 | 挥手打招呼、开心转圈、点头答应、哭泣、吃东西、跳舞、震惊、点赞（可多选/自定义） | 无（必填） |
| 表情气质 | 呆呆/呆萌、贱贱/欠揍、哭哭、开心大笑（可自定义） | 呆呆/呆萌（奶蛙默认气质） |
| 风格 | 贴纸表情包、场景插画、像素风、手绘涂鸦 | 贴纸表情包 |
| 画幅 | 1:1 方形（512px）、16:9 横版、9:16 竖版 | 1:1，512px |
| 播放节奏 | 较慢（400ms/帧）、正常（200ms/帧）、较快（100ms/帧） | 200ms/帧，无限循环 |

用户回复后简要复述确认（一句话），然后立即进入第 2 步，不再追问。

## 第 2 步：设计分帧

打开 `references/character.md`，读取形象铁律、分帧原则和常用动作分帧序列：

- 从"常用动作分帧序列"中选最接近的序列套用（表情气质按第 1 步确认值替换）；用户描述的场景不在表内时，按分帧原则自行设计 4~8 帧。
- 提示词只写**动作与表情**，角色形象完全交给参考图（见第 3 步）；需要循环播放的动图，保证末帧姿势能自然衔接回首帧。

## 第 3 步：生成帧图

用 ImageGen 工具生成每一帧，遵循以下规则：

1. **告知消耗**：生成前告知用户帧数与大致消耗（每张图约 5~10 积分）。
2. **准备参考图**：`assets/naiwa_prototype.jpeg`（形象原型）+ `assets/naiwa_sticker_ref.jpg`（市面表情包质感参考）作为 ImageGen `images` 参考图；用户另提供新参考图时以新图为准。用户反馈"形象不像"时，先用 WebSearch 图片搜索"奶蛙表情包"取真实表情包图作参考再重生成。**参考图必须先缩到 512px 以内、约 30KB 小体积**（Pillow 缩存 jpg）——直接传 2MB 级大图会触发 ImageGen 报错 `Maximum call stack size exceeded`。hy-image-3.5 不支持 `background: transparent`，白底生成（提示词加 `plain white background`）；要透明底生成后用抠图能力处理。
3. **先生成首帧**：`images` 传 [原型图, 质感参考图]，提示词只写"外观、五官、配色、身体比例与 image 1 完全一致，渲染质感与 image 2 一致" + 动作与表情 + 构图 + 白底。**禁止叠加风格描述词**（`flat 2D`、`thick outlines` 等会把 3D 渲染形象带偏），也**禁止虚构犄角/翅膀/耳朵**（形象铁律见 character.md）。画幅按第 1 步确认值设置 `aspect_ratio`。
4. **再派生后续帧**：`images` 传 **[原型图, 首帧图]**，提示词写明"image 1 是角色原型、image 2 是构图基准：保持角色与 image 1 一致、构图背景与 image 2 一致，仅改为：<该帧动作与表情>"。所有后续帧都以首帧为构图基准派生，不要以上一帧为基准，避免形象逐帧漂移。
5. 若派生帧角色形象走形，退回备用方案：各帧全部独立生成（均带原型图参考），提示词中角色部分保持逐字一致。
6. 帧图输出到工作区的 `naiwa_gif_<场景>/` 目录，命名为 `frame_01.png`、`frame_02.png`……

## 第 4 步：合成 GIF

用本技能脚本把帧图合成为动图：

```bash
python3 ~/.workbuddy/skills/naiwa-gif/scripts/make_gif.py naiwa_gif_<场景> -o naiwa_gif_<场景>/奶蛙_<场景>.gif -d 200 -w 512
```

- `-d` 填第 1 步确认的单帧时长（慢 400 / 正常 200 / 快 100）。
- `-w` 按画幅：1:1 用 512，16:9 用 640，9:16 用 360。
- 提示缺少 Pillow 时先执行 `pip3 install pillow` 再重跑。
- 脚本自动处理帧尺寸统一（等比缩放+补白，不拉伸）、透明背景和无限循环。

### 丝滑模式（视频级动图，重要）

当用户要求"丝滑 / 像视频一样 / 不要图片切换式的跳跃"时，弃用帧切换，改走视频路线：

1. 取**首帧 + 关键末帧**（如第 1 帧和第 5 帧），缩成 512px 方形小图（比例不一致时补白；参考图须 ≤30KB）。
2. **VideoGen 图生视频**（约 50~100 积分/5s，耗时 1~3 分钟，先告知用户）：`first_frame` / `last_frame` 传两端点图，prompt 完整描述中间动作过程，并强调"动作缓慢流畅连贯，镜头固定"。
3. 转 GIF：`python3 ~/.workbuddy/skills/naiwa-gif/scripts/video_to_gif.py in.mp4 -o out.gif -w 512 -f 18 --slow 1.3`。`--slow` 控制慢放倍数，`-f` 控制丝滑度（15~18fps 即可），默认正放+倒放拼接实现无缝循环。
4. 选型：形态变化大的动作（扭曲/变形/流动/压缩）适合丝滑模式；小动作（摆手/眨眼）用常规帧模式更省积分。3D 渲染风格的 GIF 体积偏大（5~10MB）属正常，要轻量就降 `-f` 和 `-w`。

### 加表情包文字

用户要"加文字/配字/标语"时用 `scripts/add_text_to_gif.py`（纯本地处理，不耗积分，改文案重跑即可）：

```bash
python3 ~/.workbuddy/skills/naiwa-gif/scripts/add_text_to_gif.py in.gif --text "被榨干了"
```

- **布局（--layout）**：`banner` 横幅条带（画面外新增文字条，**绝不遮挡人物**，默认；--position top/bottom/left/right）、`corner` 角标（画内四角）、`free` 自由位置（--position x,y 比例）。
- **出现动画（--anim）**：`pop` 弹出（默认）/ `fade` 淡入 / `slide` 滑入（--anim-dir 方向）/ `shake` 抖动 / `type` 打字机 / `none`。
- 样式：`--color`/`--size`/`--bg`（横幅底色，默认白）。
- 用户强调"不遮挡画面"时默认用 banner；想要方正贴纸画幅就用 corner。
- 用户要"从嘴里喊出来/喊话/说话"时改用 `scripts/add_shout_text.py`：漫画爆炸气泡（尖角指向嘴部）+ 弹出动画，`--mouth x,y`/`--bubble x,y`（相对比例）微调嘴部与气泡位置。
- 文案没给定时按场景起一句短梗文案（2~6 字），交付后主动提供换文案选项。

## 第 5 步：交付

1. 用 present_files 展示生成的 GIF 文件。
2. 一句话说明：场景、帧数、节奏。
3. 提示用户可迭代调整：改节奏（重新合成即可，无需重新生成帧图）、改动作/风格（需重新生成帧图）。

## 迭代修改

- **只改节奏/尺寸/循环**：直接重新执行第 4 步脚本，复用已有帧图（丝滑模式则重跑 video_to_gif.py 调 `--slow`/`-f`）。
- **个别帧不满意**：仅重新生成该帧（仍以原型图+首帧为参考图），再重新合成。
- **用户说"形象不像"**：用 WebSearch 图片搜索"奶蛙表情包"获取真实参考图重生成；检查提示词是否混入风格描述词或虚构配件。
- **换表情气质**（呆呆↔贱贱等）：换 character.md 对应表情序列，重走第 2~4 步。
- **改场景或风格**：从第 2 步重走全流程。
