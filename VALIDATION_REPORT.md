# 独立后端验证记录

2026-12-02，候选版本 `1.0.0.dev1`，测试源码提交 `ed2049b7b1609727b9d74a56f33273cf06cee2f5`。本轮裁决为 **LICENSE_CLEARANCE_REQUIRED**。独立后端已通过以下自动化验证；真实 Windows Word 与 MathType 的编辑验收单独标记为 **PENDING_DESKTOP_VALIDATION**。两项门禁均阻止正式发行。

## 冻结基线与本地验证

| 检查 | 实际结果 |
| --- | --- |
| Git 与文件基线 | 远端带注释标签 v1.0.0-rc1 的标签对象为 69a5e632，解引用后为 208c673b2c6e2c92d2fba608edfcffb053460617。八个文件通过原始 SHA-256 清单核对，核心为 03c782800d32d67f9c25eee520b47c01049db1b8fd98bd821385457a2c5abcb7。 |
| 历史工具链 | 在 PR #2 的 f5fff39 单独检出并运行，原回归 7/7、原发行门禁 6/6。安装旧 wheel 后在仓库外执行 build 和 validate，quickstart 的两条公式通过。 |
| 黄金与 V11 | 新旧编译器均匹配 29 条黄金表达式的完整 MTEF 正文。历史 DOCX 摘要及全部 100 个 OLE、100 个 Equation Native 摘要通过原断言；新安装包的验证器也能完整读取此 DOCX。历史桌面结论沿用原记录。 |
| 独立后端 | 在 Linux x86-64 / CPython 3.12.14，分别以 mathtext 环境及真实 latex+dvipng 环境执行新套件，各 24/24。原套件在最终树重新执行 7/7，发行门禁新套件 9/9。 |
| CFB 与 MTEF | olefile 0.47 严格模式回读；覆盖 mini stream、4095/4096/4097 字节分界、多 FAT 和 1 MiB 原生正文上限。检查嵌套终止、矩阵槽数、截断、声明长度、记录顺序、行内位及链重复。 |
| 输入和写入 | 对损坏的 DOCX、关系、图片、XML、原生流、重名标识、未初始化和损坏的本地配置有回归覆盖。测试非 ASCII 路径、并发生成及替换失败保留旧文件。 |
| 本地配置 | 从受控旧引擎生成的单公式 DOCX 中读取 DSMT7 设置，再用新容器写入分式。配置测试另用合成非默认字体和间距，用于验证设置保留和样本正文排除。 |
| 独立百公式 | IND-001 至 IND-105，35 条行内、70 条独立；另有 10 条应拒输入。102 条正文精确匹配冻结编译器，另外 3 条各有一个有来源依据的符号修正。三项差异均有逐字节断言。 |

首次远程 Windows 运行发现 8 次同名配置并发初始化会触发 WinError 5。修复在 Windows 文件共享冲突时对原子替换进行有界重试，保留永久错误。相同并发用例随后在 Windows 托管运行器通过。七项远程作业涵盖 Ubuntu Python 3.10/3.11/3.12/3.13、Windows 和 macOS Python 3.12，以及完整 TeX、百公式和两种隔离安装。此处记录测试代码提交，后续仅更新验证记录的提交可在 PR 查看。[首轮失败记录](https://github.com/waterboyNick/academic-mathtype-engine/actions/runs/46855915930/job/143372292284) · [修复后的 7/7 运行](https://github.com/waterboyNick/academic-mathtype-engine/actions/runs/46856605941) · [PR #3](https://github.com/waterboyNick/academic-mathtype-engine/pull/3)

## 本地候选与实机包

在全新构建目录执行 PEP 517 构建，由 sdist 构建 wheel。两份归档通过严格 Twine 检查及发行清单审计。wheel 的 17 个文件和 sdist 的 25 个文件逐项核查，均无冻结模板、旧引擎、历史文档和用户配置。两次隔离安装使用不同 venv，从仓库外调用 CLI 和 API。测试覆盖无配置生成、单对象样本初始化、使用指定配置生成、校验和重置。两份归档只保留在本轮获准的本地交付目录。

| 本地文件 | SHA-256 |
| --- | --- |
| academic_mathtype_engine-1.0.0.dev1-py3-none-any.whl | e0e5146dad6b228134279d21086898a029a79eef2daaf58f200a4e62c5ed739e |
| academic_mathtype_engine-1.0.0.dev1.tar.gz | f18c48bcb58231aec3f485fbcf609fe54df5c85bce4deacd36ac62040dce64f8 |
| Independent-MathType-105.docx，从上表 wheel 安装后生成 | bec9b50ad1aea5a47e3f7f7e120654d9b98d0117003a456085c84b9800ef9d3b |
| 独立 LaTeX 输入 JSON | 4c6f98138729ee79134eea53e48f0ad12ec879c0deeb59a73dec64fabbcd06fc |
| 门禁计算的运行源码指纹 | af1c281c81a060fe93a9afd6e94d35ff9b54ed319fec9e458fc7eb78cba266a9 |

文档中的 105 个原生对象均通过关系定位、独立 CFB 读取、完整 MTEF 正文和行内位比较。105 张 PNG 可解码，均有非空内容和四边留白。验收包同时提供输入、逐式数学检查点、双语步骤及 CSV。630 个实机观察字段仍全部待填。请记录 Windows、Word 与 MathType 的版本、文件摘要，以及每条的预览、双击、表达式、修改、回存和重开结果。当出现 Word 修复提示、对象激活错误或数学差异时，记录公式 ID 并保留原始文档。Linux 生成对象的剪贴板字段和独立字体默认值也是实机检查对象。[复现与验收步骤](validation/README.md) · [原生格式说明](docs/NATIVE_FORMAT.md)

## 发行裁决依据

真实台账的 rights 命令以退出码 1 返回八项未清权范围。所有者仍需确认历史来源、独立代码权属、本地样本设置的允许用途、最终许可证以及拟分发的准确文件；技术复核使用的临时模拟审批记录未进入台账。PyPI Trusted Publisher、GitHub 生产环境人工审批和实际上传均需在权属和桌面验收完成后由所有者处理。[独立门禁复核](docs/INDEPENDENT_REVIEW.md) · [许可证审计和询证草案](LICENSE_AUDIT.md) · [发行参数](PYPI_RELEASE_READINESS.md)
