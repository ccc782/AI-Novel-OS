# AI Novel OS - 产品基线文档

## 1. 产品概述

AI Novel OS 是一个基于多智能体协作的 AI 小说创作系统。
核心流程：**Plan（大纲）→ Write（写作）→ Audit（审核）→ (Pass → Diff → Merge | Fail → Rewrite → Audit)**

---

## 2. 架构与模块

### 2.1 Python 后端模块

| 文件 | 职责 |
|------|------|
| `main.py` | FastAPI 服务入口，所有 API 路由定义 (端口 8001) |
| `models.py` | 数据模型定义 (dataclass + Enum)，包括 StateSnapshot 及所有子模型 |
| `state_engine.py` | 状态引擎：序列化/反序列化、快照保存/加载、Diff 合并、回收站操作 |
| `loop_controller.py` | 主控制循环：编排写作→审核→重写流程，集成 SquadOrchestrator |
| `writer.py` | WriterAgent：调用 LLM 生成章节正文 |
| `auditor.py` | AuditorAgent：检查章节一致性 |
| `rewriter.py` | RewriterAgent：根据审核意见重写 |
| `consistency_auditor.py` | 一致性审核器 (Phase 4) |
| `story_planner.py` | StoryPlannerAgent：生成总纲/卷纲/章纲 |
| `planner.py` | 旧版大纲规划器 (兼容) |
| `narrative_lib.py` | 流派模板库 (修仙/都市/科幻)，GENRE_TEMPLATES 定义 |
| `proposal.py` | ProposalGenerator：从创意种子生成立项书 |
| `card_system.py` | CardDrawer：抽卡系统 (世界观/角色/金手指卡池) |
| `model_center.py` | ModelCenter：多模型提供者管理，支持切换/配置 |
| `agent_squad.py` | SquadOrchestrator：专业叙事智能体编队 (Phase 4) |
| `character_tree.py` | CharacterTreeManager：角色成长树管理 (Phase 4) |
| `timeline_system.py` | TimelineManager：增强时间线系统 (Phase 4) |
| `world_state_machine.py` | WorldStateManager：世界状态机 (Phase 4) |
| `demo.py` | 演示/测试入口 |

### 2.2 前端

| 文件 | 职责 |
|------|------|
| `static/index.html` | 单页应用：CSS + HTML + JavaScript 全部内联在单个文件中 |

### 2.3 数据存储

- 项目文件：`projects/{project_id}.json` (JSON 格式)
- 回收站：`projects/trash/{project_id}.json`
- 存储目录在启动时自动创建

---

## 3. API 端点清单

### 3.1 项目管理
| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/start_project` | 创建项目 {title, seed, total_chapters} |
| GET | `/list_projects` | 列出所有活动项目 |
| GET | `/get_state?project_id=` | 获取项目完整状态 |

### 3.2 章节生成
| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/generate_next_chapter?project_id=` | 生成下一章 |
| POST | `/generate_all?project_id=` | 后台批量生成所有剩余章节 |
| GET | `/batch_status?project_id=` | 轮询批量生成进度 |
| POST | `/batch_cancel?project_id=` | 取消批量生成 |

### 3.3 回收站
| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/trash_project?project_id=` | 移到回收站 |
| POST | `/restore_project?project_id=` | 从回收站还原 |
| GET | `/list_trash` | 列出回收站项目 |
| POST | `/empty_trash` | 清空回收站 |
| POST | `/delete_forever?project_id=` | 永久删除单个项目 |

### 3.4 模型管理
| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/models` | 列出所有可用模型 |
| GET | `/models/active` | 获取当前激活模型 |
| POST | `/models/switch` | 切换模型 {model_id} |
| POST | `/models/configure` | 配置模型 {provider, api_key, api_base} |

### 3.5 立项与抽卡
| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/generate_proposal` | 生成立项书 {seed} |
| POST | `/proposal_reshuffle` | 重新抽取单类卡片 {seed, genre, section} |
| POST | `/draw_cards` | 多卡池抽卡 {genre, world_count, char_count, finger_count} |
| POST | `/draw_world_cards` | 世界观卡池 |
| POST | `/draw_character_cards` | 角色卡池 |
| POST | `/draw_golden_finger_cards` | 金手指卡池 |

### 3.6 根路径
| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/` | 返回 index.html (SPA) 或服务信息 |

---

## 4. 用户界面设计系统

### 4.1 主题系统 (3 套)
- **light** (日间)：暖白底色 `#f5f1eb`，棕色点缀 `#8b5e3c`
- **sepia** (羊皮纸)：复古米黄 `#e8dcc8`，深棕点缀 `#8b4513`
- **dark** (夜间)：深蓝 `#1a1a2e`，金色点缀 `#c9a96e`
- 全部通过 CSS 变量实现，`body` 的 class 控制切换

### 4.2 布局结构
```
Shelf 视图（首页）：
  ┌─────────────────────────┐
  │  Header (标题 + 按钮栏)  │
  ├─────────────────────────┤
  │  Grid 书架 (项目卡片)    │
  └─────────────────────────┘

Reader 视图（阅读页）：
  ┌─────────┬──────────────────────┐
  │ 左侧 TOC │   中间内容区          │
  │ 260px   │   flex:1             │
  │         │   max-width:700px     │
  │         │   衬线字体阅读         │
  └─────────┴──────────────────────┘
```

### 4.3 按钮系统
- `.btn` — 基础按钮 `padding:8px 18px; border-radius:6px; font-size:13px`
- `.btn-primary` — 实心主色背景 `background:var(--accent); color:#fff`
- `.btn-outline` — 边框主色 `border:1.5px solid var(--accent)`
- `.btn-ghost` — 透明背景，hover 显示灰色底
- `.btn-danger` — 红色危险按钮 `background:var(--red)`
- `.btn-sm` / `.btn-xs` — 小/极小尺寸

### 4.4 Modal 系统
- `.modal-overlay` — 全屏遮罩 `fixed; z-index:100`
- `.modal` — 居中卡片 `width:440px; border-radius:12px`
- 结构：`.modal-header` + `.modal-body` + `.modal-footer`
- 表单：`.form-group > label + input/textarea` (圆角6px, 边框 `var(--border)`)

### 4.5 书架卡片
- `.book-card` — 白色卡片 `border-radius:8px; box-shadow:var(--shadow)`
- `.book-cover` — 彩色封面条 (90px 高)
- `.book-info` — 标题 + 元数据 + 进度条
- `.book-del` — 右上角删除按钮 (hover 显示)
- 封面颜色按流派：修仙/都市/科幻

### 4.6 抽卡系统
- 浮动按钮 `.card-draw-btn` 右下角固定
- 全屏遮罩 `.card-draw-overlay`
- 面板 `.cdp-panel` 含抽卡/卡牌库 tab
- 卡片翻转动画 `transform: rotateY(180deg)`
- 卡片详情 `.card-detail-card`

### 4.7 Toast 通知
- 固定顶部居中 `position:fixed; top:20px; left:50%`
- 三种类型：`.ok` (绿), `.err` (红), `.info` (蓝)
- 2.5 秒自动消失

### 4.8 响应式
- 断点 900px: TOC 缩小到 220px
- 断点 640px: TOC 收起为全屏侧滑，卡片网格缩小

### 4.9 阅读器
- 衬线字体 `Noto Serif SC / STSong / SimSun`
- 字号 18px (可通过 A+/A- 调整)
- 行高 2.1，段首缩进 2 字符
- 分页控件 `.pagination` 含上一章/下一章
- 阅读模式：隐藏 TOC，内容居中

---

## 5. 数据模型 (models.py)

核心模型 `StateSnapshot` 包含：
- `project_id`, `title`, `seed`, `genre`
- `total_chapters_planned`, `current_chapter`
- `story_outline` (dict), `world` (WorldState)
- `characters` (CharacterState), `timeline` (TimelineState)
- `chapters` (ChapterState), `diff_log` (list[StateDiff])
- `novel_outline`, `volume_outlines`, `chapter_outlines` (Phase 1)
- `character_growth`, `timeline_system`, `world_machine` (Phase 4)

状态变更通过 `StateDiff` → `StateEngine.merge_diff()` 实现。

---

## 6. 服务器配置

- 框架：FastAPI + uvicorn
- 端口：8001
- 启动命令：`uvicorn main:app --host 0.0.0.0 --port 8001`
- CORS：允许所有来源（开发阶段）
- 静态文件：`static/` 目录挂载

---

## 7. 代码规范

### 7.1 Python
- `from __future__ import annotations` 开头的类型注解风格
- dataclass 配合 Optional/field 实现默认值
- 模块级路径常量：`BASE_DIR`, `STATIC_DIR`, `STATE_DIR`, `TRASH_DIR`
- 方法级 docstring (单行，说明返回值)
- API 错误处理：`raise HTTPException(4xx, "中文错误描述")`

### 7.2 JavaScript
- 单文件 SPA，所有逻辑在 `<script>` 中
- `async function api(path, opts={})` 统一 API 调用封装
- `function toast(msg, type='info')` 统一通知
- `function esc(s)` 统一 HTML 转义
- 状态变量：`currentPid`, `currentData`, `currentCh`, `currentTheme`
- 事件绑定用 `onclick=` 属性（无框架）

### 7.3 CSS
- 纯 CSS 变量主题系统，无预处理器
- 选择器命名：`.kebab-case`
- 过渡动画统一 `transition: all .15s` / `.3s`
- 滚动条自定义 `::-webkit-scrollbar`
- 动画用 `@keyframes`

---

## 8. 启动与测试

```bash
# 启动服务器
cd mvp_novel_os
uvicorn main:app --host 0.0.0.0 --port 8001

# 验收测试
python test_e2e.py          # 端到端：创建项目 + 生成章节
python test_ui_smoke.py     # UI 冒烟测试
python test_trash_delete.py # 回收站测试 (临时)
```

---

## 9. 注意事项

- 新增 API 端点时必须在 main.py 中注册
- 新增数据模型时必须在 models.py 中定义，并在 state_engine.py 中添加序列化/反序列化
- 前端修改在 static/index.html 中完成（CSS / HTML / JS 全部内联）
- 项目文件为 JSON 格式，直接读写磁盘，无数据库依赖
- 所有用户面向的文本错误提示使用中文
- 回收站操作使用物理文件移动 (`os.renames`) 和删除 (`os.remove`)
- 批量生成使用后台线程 (`threading.Thread`)