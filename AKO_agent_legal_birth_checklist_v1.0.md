# AKO_Agent_Legal_Birth_Checklist v1.0

> **文档性质**：AKO 体系规范文件  
> **作者**：AKO_studio  
> **版本**：v1.0  
> **日期**：2026-07-30  
> **适用范围**：AKO 舰队全部 55 个存量 Agent 全面体检  
> **输出路径**：`E:\AKOBUILD\AKO_knowledge_base\AKO_inbox`

---

## 一、文档定位

本清单用于对 AKO 体系内所有存量 Agent 进行"合法出生条件"全面体检，确认每个 Agent 已回退至**基本功能状态**（无界面、纯 CLI/配置驱动），并符合 AKO 全生命周期管理规范、Agent Card 自注册规范、标签宪法、文件命名规范及署名规范。

---

## 二、基本功能状态检查（界面回退确认）

### 2.1 界面层彻底剥离

| 检查项 | 状态 | 备注 |
|--------|------|------|
| 项目根目录下**不存在** `src/gui/` 目录 | ☐ | 界面由 visual_design_agent 单独交付 |
| **不存在** `templates/`、`static/` 等 Web 界面目录 | ☐ | |
| **不存在** `.html`、`.css`、`.js` 前端文件 | ☐ | |
| 主入口为 CLI 或配置文件驱动，无 GUI 初始化代码 | ☐ | |
| 若存在历史界面代码，已移至 `archive/gui_deprecated/` 或已删除 | ☐ | |

### 2.2 核心功能纯净度

| 检查项 | 状态 | 备注 |
|--------|------|------|
| `src/core/` 或等效目录包含完整业务逻辑 | ☐ | |
| 可通过 `python main.py --config config.yaml` 直接运行 | ☐ | 或等效 CLI 命令 |
| 无硬编码路径，配置从 `config/` 或环境变量读取 | ☐ | |
| **无 GUI 框架导入**（PySide6、Tauri、Electron、Streamlit、Gradio、Tkinter 等） | ☐ | 重点检查 |
| 无 Web 服务器启动代码（Flask、FastAPI、Django 等） | ☐ | 除非该 Agent 本身就是 API 服务 |

---

## 三、全生命周期管理规范检查

### 3.1 目录结构标准

```
AKO_xxx_agent/
├── src/
│   ├── core/                    # 业务逻辑核心
│   └── __init__.py
├── config/
│   ├── default.yaml             # 默认配置
│   └── AKO_xxx_agent_config.yaml   # 运行配置
├── docs/
│   └── AKO_xxx_agent_whitepaper_vX.Y.md   # 白皮书
├── tests/
│   └── test_core.py             # 单元测试
├── AKO_agent_card.yaml          # Agent Card（自注册信息）
├── requirements.txt             # Python 依赖清单
├── README.md                    # 快速开始指南
├── CHANGELOG.md                 # 版本变更记录
└── .gitignore
```

| 检查项 | 状态 | 备注 |
|--------|------|------|
| 目录结构符合上述标准 | ☐ | |
| 白皮书存在且版本号与代码版本一致 | ☐ | |
| 单元测试存在且可运行 | ☐ | 至少覆盖核心函数 |
| `CHANGELOG.md` 存在 | ☐ | |

### 3.2 版本管理

| 检查项 | 状态 | 备注 |
|--------|------|------|
| Git 仓库已初始化 | ☐ | |
| 远程仓库绑定 Gitee | ☐ | `git remote -v` 验证 |
| Commit 消息符合规范：`[AKO-xxx] 功能描述` | ☐ | |
| 版本号遵循 SemVer（v1.0.0） | ☐ | |

### 3.3 依赖与部署

| 检查项 | 状态 | 备注 |
|--------|------|------|
| `requirements.txt` 完整无冗余 | ☐ | |
| 关键依赖标注版本号范围 | ☐ | 例：`requests>=2.28.0,<3.0.0` |
| 存在部署说明文档 | ☐ | 本地 / Docker / ECS |

---

## 四、Agent Card 自注册规范检查

### 4.1 文件存在性

| 检查项 | 状态 | 备注 |
|--------|------|------|
| 项目根目录存在 `AKO_agent_card.yaml` | ☐ | |
| 文件名全小写，下划线分隔 | ☐ | 非 `AgentCard.yaml` / `agent-card.yml` |

### 4.2 内容完整性

`AKO_agent_card.yaml` 必须包含以下字段：

```yaml
agent_id: "AKO_xxx_agent"           # 符合命名规范
name: "Agent 中文名称"               # 清晰可理解
version: "1.0.0"                    # 与代码版本一致
author: "AKO_studio"                # 必须为 AKO_studio
created_date: "2026-07-30"          # ISO 8601 格式
status: "active"                    # active / deprecated / dev / testing

description: "一句话描述功能"        # 不超过 50 字

capabilities:                        # 至少一项
  - "能力1"
  - "能力2"

dependencies:                        # 外部依赖清单
  - "python>=3.9"
  - "AKO_hub"

interfaces:                          # 输入输出规范
  input: "config.yaml / CLI 参数 / API 请求"
  output: "结果文件 / API 响应 / 日志"

health_probe:                        # 健康检查端点
  endpoint: "/health"
  expected_response: "ok"

registry:                            # 注册信息
  registry_agent: "AKO_registry_agent"
  registered: false                  # 初始 false，registry_agent 确认后改 true
```

| 检查项 | 状态 | 备注 |
|--------|------|------|
| 所有必填字段存在且非空 | ☐ | |
| `agent_id` 与项目文件夹名一致 | ☐ | |
| `author` 严格为 `"AKO_studio"` | ☐ | 无其他署名 |
| `registry.registered` 为布尔值 | ☐ | 非字符串 `"false"` |
| `tags` 字段存在且符合标签宪法 | ☐ | 见第五章 |

### 4.3 自注册功能代码

| 检查项 | 状态 | 备注 |
|--------|------|------|
| 代码中存在向 `AKO_registry_agent` 注册的函数 | ☐ | |
| 注册时机明确（启动自动 / 指令触发） | ☐ | |
| 注册失败有重试机制（至少 3 次，指数退避） | ☐ | |
| 注册失败有日志记录 | ☐ | |
| 注册成功更新 `AKO_agent_card.yaml` 中 `registered: true` | ☐ | |

---

## 五、AKO 标签宪法合规检查

### 5.1 标签使用规范

| 检查项 | 状态 | 备注 |
|--------|------|------|
| 仅使用 48 个叶子标签白名单中的标签 | ☐ | 禁止自创标签 |
| 单个 Agent 最多 5 个标签 | ☐ | |
| 标签仅写入 YAML Frontmatter | ☐ | 正文不留标签 |
| 按根节点权重排序 | ☐ | |
| 非叶子标签自动删除并提示 | ☐ | |
| 规则命中 ≥2 时跳过 LLM 直接写入 | ☐ | |

### 5.2 标签写入位置

| 检查项 | 状态 | 备注 |
|--------|------|------|
| `AKO_agent_card.yaml` 中存在 `tags:` 字段 | ☐ | |
| 白皮书 YAML Frontmatter 中存在 `tags:` 字段 | ☐ | |
| `README.md` 无标签残留 | ☐ | |
| 代码注释中无标签残留 | ☐ | |

---

## 六、文件命名与署名规范检查

### 6.1 命名规范

| 检查项 | 状态 | 备注 |
|--------|------|------|
| 项目文件夹：`AKO_xxx_agent` | ☐ | AKO 大写，其余小写，下划线分隔 |
| 白皮书：`AKO_xxx_agent_whitepaper_vX.Y.md` | ☐ | |
| 配置文件：`AKO_xxx_agent_config.yaml/.json` | ☐ | |
| 无空格、无连字符、无驼峰命名 | ☐ | |
| 所有文件符合 `AKO_xxx_agent_*` 前缀规范 | ☐ | |

### 6.2 署名规范

| 检查项 | 状态 | 备注 |
|--------|------|------|
| 白皮书作者署名为 `AKO_studio` | ☐ | |
| README 作者署名为 `AKO_studio` | ☐ | |
| 配置文件注释含 `Author: AKO_studio` | ☐ | |
| 代码文件头部注释含 `Author: AKO_studio` | ☐ | |
| 无个人署名、无日期署名 | ☐ | |
| 无"AI生成"、"自动生成"等标注 | ☐ | |

---

## 七、安全与合规检查

### 7.1 敏感信息

| 检查项 | 状态 | 备注 |
|--------|------|------|
| 无硬编码 API Key、密码、Token | ☐ | 全局搜索 `api_key`、`password`、`token`、`secret` |
| 敏感凭证从 `secrets.env` 读取 | ☐ | |
| `.gitignore` 包含 `secrets.env`、`.env`、`*.key` | ☐ | |
| 无 `.env` 文件被误提交到 Git | ☐ | `git ls-files` 检查 |

### 7.2 日志与监控

| 检查项 | 状态 | 备注 |
|--------|------|------|
| 使用结构化日志（非 `print()`） | ☐ | `logging` 模块或等效方案 |
| 日志级别可配置 | ☐ | DEBUG / INFO / WARNING / ERROR |
| 关键操作有审计日志 | ☐ | 注册、配置变更、异常 |
| 日志文件轮转配置 | ☐ | 防止无限膨胀 |

---

## 八、体检执行顺序

按优先级逐个体检，生成独立报告：

| 优先级 | Agent | 角色 | 原因 |
|--------|-------|------|------|
| P0 | `AKO_hub` | 总调度 | 舰队中枢，必须先合规 |
| P0 | `AKO_pipeline_agent` | 厂长 | 工单调度核心 |
| P0 | `AKO_registry_agent` | 注册中心 | 其他 Agent 依赖其注册 |
| P1 | `AKO_quote_agent` | 商业核心 | 首单收入来源 |
| P1 | `AKO_netwatch_agent` | 运维核心 | 保障舰队稳定运行 |
| P1 | `AKO_law_agent` | 立法者 | 规则制定者自身必须合规 |
| P1 | `AKO_qc_agent` | 质检者 | 质检者自身必须合规 |
| P1 | `AKO_tag_manager` | 标签执行 | 标签宪法执行者 |
| P2 | `AKO_pack_agent` | 打包器 | 交付流水线关键 |
| P2 | `AKO_visual_design_agent` | 界面设计 | 界面层剥离后的承接者 |
| P2 | `AKO_guardian_agent` | 集群巡检 | 健康保障 |
| P2 | `AKO_clinic_agent` | 健康诊疗 | 故障诊断 |
| P2 | `AKO_writer_agent` | 写作顾问 | 内容生产 |
| P2 | `AKO_customer_profile_agent` | 客户画像 | 商业支撑 |
| P3 | 其余 41 个 Agent | 业务 Agent | 按业务重要性排序 |

---

## 九、体检报告输出格式

每个 Agent 输出独立报告：

```markdown
# 体检报告：AKO_xxx_agent

> 体检日期：2026-07-30  
> 体检人：AKO_studio  
> 版本：v1.0

## 一、基本信息

| 字段 | 内容 |
|------|------|
| Agent ID | AKO_xxx_agent |
| 项目路径 | `E:\AKOBUILD\AKO_xxx_agent` |
| 代码版本 | vX.Y.Z |
| Git 状态 | clean / modified / untracked |

## 二、逐项检查结果

| 检查大类 | 检查项 | 状态 | 备注 |
|----------|--------|------|------|
| 基本功能 | 界面剥离 | ✅/❌ | |
| 基本功能 | 核心纯净度 | ✅/❌ | |
| 生命周期 | 目录结构 | ✅/❌ | |
| 生命周期 | 版本管理 | ✅/❌ | |
| 生命周期 | 依赖部署 | ✅/❌ | |
| Agent Card | 文件存在 | ✅/❌ | |
| Agent Card | 内容完整 | ✅/❌ | |
| Agent Card | 自注册代码 | ✅/❌ | |
| 标签宪法 | 标签合规 | ✅/❌ | |
| 命名规范 | 文件命名 | ✅/❌ | |
| 署名规范 | 文档署名 | ✅/❌ | |
| 安全合规 | 敏感信息 | ✅/❌ | |
| 安全合规 | 日志监控 | ✅/❌ | |

## 三、总体判定

**状态**：合法出生 / 需整改 / 严重违规

**合规项数**：X / 13

## 四、整改清单

1. [ ] xxx
2. [ ] xxx
3. [ ] xxx

## 五、复检记录

| 日期 | 复检人 | 结果 |
|------|--------|------|
| | | |
```

---

## 十、汇总总表格式

文件名：`AKO_agent_fleet_health_check_2026-07-30.md`

```markdown
# AKO Agent 舰队体检总表

> 体检日期：2026-07-30  
> 作者：AKO_studio  
> 版本：v1.0

## 一、体检概况

| 统计项 | 数值 |
|--------|------|
| 总 Agent 数 | 55 |
| 已体检 | X |
| 合法出生 | X |
| 需整改 | X |
| 严重违规 | X |
| 未体检 | X |

## 二、逐项汇总

| Agent | 界面剥离 | 目录结构 | Agent Card | 自注册 | 标签 | 命名 | 署名 | 安全 | 日志 | 总体 |
|-------|----------|----------|------------|--------|------|------|------|------|------|------|
| AKO_hub | | | | | | | | | | |
| AKO_pipeline_agent | | | | | | | | | | |
| ... | | | | | | | | | | |

## 三、优先整改队列

1. **P0 紧急**：xxx
2. **P1 重要**：xxx
3. **P2 一般**：xxx

## 四、舰队健康度评分

公式：`合法出生 Agent 数 / 总 Agent 数 × 100%`

当前健康度：**XX%**
```

---

## 十一、交付文件清单

| 文件名 | 说明 | 路径 |
|--------|------|------|
| `AKO_agent_legal_birth_checklist_v1.0.md` | 本文件（体检标准） | `E:\AKOBUILD\AKO_knowledge_base\AKO_inbox` |
| `AKO_xxx_agent_health_report.md` | 各 Agent 独立报告（55 份） | 同上 |
| `AKO_agent_fleet_health_check_2026-07-30.md` | 舰队体检总表 | 同上 |

---

> **执行指令**：将此清单交给 VS Code / Cline / 任意 AI 编码助手，按第八章顺序逐个 Agent 执行体检，输出独立报告，最终汇总为总表。  
> **复检机制**：整改完成后，逐项复检并更新报告状态。
