# 证据包说明

版本：v1.1  
状态：frozen  
更新：2026-12-17  
作者：Kaito Ayano

## 1. 目录结构

```text
evidence/
├── README.md
├── evidence_manifest.csv
├── hash_manifest.csv
└── redacted/
    ├── screenshots/
    ├── chat_log_redacted.md
    ├── ticket_record_redacted.md
    ├── notes/
    ├── docs/
    ├── repro_02A/     # 155 个脱敏文件
    └── repro_02B/     # 45 个脱敏文件
```

## 2. 证据编号

| evidence_id | 文件 / 对象 | 用途 |
|---|---|---|
| E01-01 | `redacted/screenshots/E01-01_edge_white_screen.png` | Edge 白屏现象（`Loading CSS chunk 12474 failed`） |
| E01-02 | `redacted/screenshots/E01-02_chrome_normal.png` | Chrome 公开分享页正常 |
| E01-03 | `redacted/screenshots/E01-03_edge_incognito_welcome.png` | Edge 无痕公开分享页正常 |
| E01-04 | `redacted/notes/E01-04_network_header_notes.md` | 网络请求与响应头记录（含脱敏响应头摘录） |
| E01-05 | `redacted/screenshots/E01-05_edge_recovered_welcome.png` | 清缓存后 Edge 公开分享页恢复 |
| E01-06 | `redacted/screenshots/E01-06_chat_01_first_request.png` | 工单对话逐屏 01：首条问题（21:52:04） |
| E01-07 | `redacted/screenshots/E01-07_chat_02_first_request_cont.png` | 工单对话逐屏 02：首条问题续（响应头/影响） |
| E01-08 | `redacted/screenshots/E01-08_chat_03_initial_replies.png` | 工单对话逐屏 03：21:52:14、21:55:52 受理与夜间回复 |
| E01-09 | `redacted/screenshots/E01-09_chat_04_morning_triage.png` | 工单对话逐屏 04：21:52:14—05:50:46 核实与衔接 |
| E01-10 | `redacted/screenshots/E01-10_chat_05_user_report.png` | 工单对话逐屏 05：05:54:48 用户描述与截图（已脱敏） |
| E01-11 | `redacted/screenshots/E01-11_chat_06_engineer_check.png` | 工单对话逐屏 06：05:54:48 续与 05:58:54 工程师核实 |
| E01-12 | `redacted/screenshots/E01-12_chat_07_verification.png` | 工单对话逐屏 07：06:07:53 浏览器与唯一 Agent 对照 |
| E01-13 | `redacted/screenshots/E01-13_chat_08_clear_cache_advice.png` | 工单对话逐屏 08：06:12:03 清缓存建议与复测开头 |
| E01-14 | `redacted/screenshots/E01-14_chat_09_retest_result.png` | 工单对话逐屏 09：06:23:01—06:23:42 清缓存复测与回复 |
| E01-15 | `redacted/screenshots/E01-15_chat_10_engineer_conclusion.png` | 工单对话逐屏 10：06:47:13 坏副本与干净版本确认 |
| E01-16 | `redacted/screenshots/E01-16_chat_11_followup_and_ack.png` | 工单对话逐屏 11：07:16:06—07:16:38 请求根因与待确认 |
| E01-17 | `redacted/screenshots/E01-17_chat_12_root_cause_and_confirm.png` | 工单对话逐屏 12：07:18:10—07:33:29 最终结论与确认可关单 |
| E01-18 | `redacted/screenshots/E01-18_chat_13_confirmed.png` | 工单对话逐屏 13：07:35:10 用户“已确认” |
| E01-19 | `redacted/screenshots/E01-19_service_review.png` | 已提交工单评价截图（满意 + 四个标签 + 评语） |
| E01-20 | `redacted/notes/E01-20_timeline_redacted.md` | 时间线整理 |
| E01-21 | `redacted/chat_log_redacted.md` | 工单对话脱敏转录（13 屏全量，2026-12-15 21:52:04—2026-12-16 07:35:10） |
| E01-22 | `redacted/ticket_record_redacted.md` | 工单记录脱敏整理 |
| E02A-01 | `redacted/repro_02A/` | 02A 全量脱敏复现包（155 文件） |
| E02A-02 | `redacted/repro_02A/SELFTEST_REPORT.txt` | 02A 包级独立复现报告（9/9、13/13） |
| E02A-03 | `redacted/docs/E02A-03_人工否决与重算记录.md` | 02A 人工否决与重算记录（复盘整理） |
| E02B-01 | `redacted/repro_02B/` | 02B 全量脱敏支撑包（45 文件） |
| E02B-02 | `redacted/docs/E02B-02_AI工具使用详情_脱敏.docx` | 02B AI 工具使用详情 |
| E02B-03 | `redacted/docs/E02B-03_模拟审稿与元评审报告_脱敏.md` | 02B 模拟审稿与元评审报告 |

完整清单见 `evidence_manifest.csv`。

## 3. 脱敏与核对记录

- 02A：155 个文件；9/9 脚本链与 13/13 产物一致为作者侧记录，脚本与日志受控留存；顶层文件夹去掉队号；4 个带队号文件名改为 `论文定稿.md`、`论文排版稿.md`、`论文手稿.docx`、`论文手稿.pdf`；文本/代码/JSON/CSV 中的队号、本机路径替换；DOCX XML 与属性、PDF 文本（24 处红框删除）、PNG 元数据及 DOCX 内嵌图均处理。
- 02B：45 个文件；README 中大小写队号替换、路径占位符化；PNG 元数据清除；`AI工具使用详情.docx` 正文/页眉/属性脱敏；`模拟审稿与元评审报告.md` 中队伍号、学校名、指导教师姓名、本机路径替换。
- 截图：E01-01 裁掉浏览器标签栏/地址栏；E01-02 裁掉浏览器工具条/地址栏；E01-06—E01-18 为工单对话从首条消息到“已确认”的 13 张逐屏截图，裁掉地址栏及右侧工单/联系信息栏，对 appId、assistantId、short_code、知识库 query ID 与上传截图缩略图做像素级遮挡；E01-19 为工单详情页底部已提交评价卡片（满意 + 四个标签 + 评语），裁掉地址栏及右侧工单/联系信息栏；所有截图重新编码、无元数据。
- 敏感扫描与例外台账：复扫覆盖文本正文、文件名/相对路径、DOCX/XLSX 解包 XML（含 `docProps`）、PDF 文本层与元数据、PNG 信息键、PT/NPY 字节；2026-12-17 技术加固扩展开放集覆盖公开文本 180、45 PNG、9 PDF 内嵌图、182 页论文 OCR，候选 2617、人工复核 6 条误报、确认敏感 0。45 PNG 全量 OCR：45/45 成功、空框 0、失败 0、识别框 1232、低置信 235 框/31 张、确认敏感 0；9 PDF 内嵌图识别框 369、确认敏感 0；论文 182/182 页 OCR 成功、识别框 14941、候选 2、确认敏感 0。PT 权重已完成加载、结构与 CPU 前向有限值复核，Z.npy 已完成 TOPSIS 得分与排名勾稽；当前未发现 02A/02B 队号、学校名、指导教师名、本机用户名/主机名、本机用户目录等真实残留。数字 needle 的 10 个裸子串命中（3 个文件、9 行 10 个数值 token：FX-01 1 行、FX-02 1 行、FX-03 7 行；FX-01 1 + FX-02 1 + FX-03 8）已逐条裁定误报，例外编号 FX-01～FX-03 与裁定理由见 `../08_匿名化与证据说明.md` 第 9 节；未裁定 unresolved 0。OCR、PDF 双通道与开放集复核口径见 08 第 7 节。
- 说明：02A 包内 `MANIFEST.txt` 是脱敏前原始包的哈希清单，仅作历史记录保留，**不能**用于校验本目录脱敏副本；脱敏副本以 `hash_manifest.csv` 为准。

## 4. 清单与哈希

- `evidence_manifest.csv` 字段：`evidence_id, file_name, type, source, captured_at, related_doc, note`；其中 `file_name` 相对 `evidence/`。
- `hash_manifest.csv` 字段：`evidence_id, file_name, sha256, size_bytes, hashed_at`。
- `hash_manifest.csv` 覆盖公开版根目录下除自身以外的公开文件（含文档与证据文件）；`file_name` 为相对公开版根目录的路径。
- 哈希在脱敏完成后计算；`hashed_at` 为计算日期。哈希只能证明公开副本未改动，不能替代原始材料。

## 目录级对账摘要

- 当前公开版 241 个文件；哈希清单 240 行；未入清单仅 `hash_manifest.csv` 自身。
- `repro_02A` 155 个文件、`repro_02B` 45 个文件；证据清单 29 行。
- 该对账只证明脱敏后副本内部闭合，不提供原件—副本哈希映射，不证明脱敏前后逐格未改。

## 只读复现入口

1. 先读 `evidence_manifest.csv` 核对 `evidence_id`、路径与相关文档。
2. 02A 按包内脚本顺序与 `SELFTEST_REPORT.txt`、`ENVIRONMENT.txt` 核对；预期产物为 13/13 一致与 JSON 容差 `1e-9`。
3. 02B 可核对归档文件、指标 JSON/CSV、权重结构与训练/评估口径；2026-12-17 作者侧隔离复跑 249 片/747 文件、权重哈希一致、CPU 22.21 秒、逐片与聚合指标最大绝对差 0。附录 B 未随包模块、代码身份不一致等仍属 P0-3 归档记录；原始影像含个人信息，原始标签、缓存、掩码、预处理配置按隐私设计不公开且已闭环，公开包仅提供受控复跑摘要与脱敏证据；第三方不能仅凭公开包独立端到端重跑。
4. 包内未提供依赖锁文件；三套运行环境版本差异以 `ENVIRONMENT.txt` 与受控自检日志为准。

## 5. 5 分钟验证

1. 打开 `evidence_manifest.csv`，随机选 1 个 `evidence_id`，确认对应文件存在。
2. 在 `hash_manifest.csv` 中查找该文件，核对 `size_bytes`；用本机工具计算 SHA-256 并比对。
3. 打开对应截图/文档，确认展示内容与案例正文一致，且无姓名、学校、队号、工单号、账号等个人信息。
4. 在 `03_可复现工作流_人类版.md` 决策表中任选一条，检查是否能走回 `evidence_id`；走不回就标“待核”。
5. 抽查 `repro_02A` / `repro_02B` 的文件数量分别是 155 / 45。

## 6. 边界

- 案例 01 的根因口径区分“用户侧恢复”与“平台侧根因”；坏副本产生原因、源站缓存失效范围与 CDN 刷新时间不在公开证据内。
- 聊天记录为 13 屏逐屏完整转录；与案例无关的私人对话不收录。
- 02A 全国一等奖；E02A-04 为公开脱敏证书（学校/姓名/编号打码、无 EXIF），原图与证书编号不公开，脱敏证书为展示性佐证、不可被第三方独立核验；论文由作者独立完成，著作权归作者本人。
- 02B 当前状态“已参赛，结果待定”；22 个评审席位是模拟正式同行评审角色，不是 22 个独立模型实例，也不是期刊或会议真实审稿系统；结论不冒充官方评审结论或录用依据；作者侧受控隔离复跑结果见 08 第 7 节；原始影像含个人信息，原始标签、缓存、掩码、预处理配置按隐私设计不公开且已闭环，公开包不把这些列为待补材料。