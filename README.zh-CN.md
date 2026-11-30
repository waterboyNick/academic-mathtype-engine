# Academic MathType Engine

[English](README.md) · [实机验证记录](VALIDATION.md) · [Skill 使用说明](docs/SKILLS.md) · [授权状态](LICENSE_STATUS.md)

使用 Python 将受支持的 LaTeX 数学公式转换成 Word 文档内可编辑的 MathType 兼容 OLE 对象。生成端无需安装 Word 或 MathType；接收端需要安装并激活兼容的桌面版 MathType 才能编辑。

![V11 实际生成的公式预览](docs/benchmark-preview.png)

*从 V11 原始百公式文档中提取的第 015、043、083 条实际 PNG 预览，经缩放展示。对应公式同时含有可编辑 OLE 数据。*

**直接体验：[下载 100 条科研公式 Word 测试文档](regression_assets/MathType_7_V11_Benchmark_100.docx)。** 在桌面 Word 中双击公式即可进行实机验证。

## 快速开始

需要 Python 3.10 或更新版本。建议安装提供 `latex`、`dvipng`、`amsmath`、`amssymb` 的 TeX 发行版，覆盖复杂公式预览。无 TeX 时会尝试 Matplotlib mathtext，但支持范围较窄。目前请从已审阅的 GitHub 源码安装，尚未发布到 PyPI。

```sh
git clone https://github.com/waterboyNick/academic-mathtype-engine.git
cd academic-mathtype-engine
python -m pip install .
academic-mathtype build examples/quickstart.json demo.docx
academic-mathtype validate demo.docx --expected 2
```

也可用 `python -m academic_mathtype` 调用命令行。JSON 输入为非空列表，每项包含唯一的 `id`、`label`、`latex` 和可选布尔字段 `inline`。默认不覆盖已有输出文件，需显式传入 `--overwrite`。

```json
[
  {"id":"eq1","label":"分式","latex":"\\frac{x_i^2+1}{y_0}"},
  {"id":"eq2","label":"行内变量","latex":"x+1","inline":true}
]
```

## Python 接口

```python
from academic_mathtype import build_docx, compile_latex, pack_ole, validate_docx

cases = [{"id": "eq1", "label": "分式", "latex": r"\frac{x_i^2+1}{y_0}"}]
build_docx(cases, "equations.docx")
validate_docx("equations.docx", 1)
payload = pack_ole(compile_latex(cases[0]["latex"]))
```

底层链路为 LaTeX → 数学语法树 → MTEF 5 → CFB/OLE → DOCX，独立生成 PNG 预览并关联到对象。核心引擎已冻结。高级 API 当前生成公式集合文档，完整论文写作、任意已有 Word 中的插入、公式交叉引用与排版由独立模块负责。

## 实机验证与能力边界

| 验证项 | 结果 |
| --- | --- |
| V10 自动转换 | 用户实机反馈 13/13 |
| V11 百公式压力测试 | 用户实机反馈 100/100（77 个独立、23 个行内） |
| 黄金编码回归 | 29 条可逐字节复现 |
| V11 原始公式对象 | 100 个 OLE 与 Equation Native 哈希 |
| V12 论文样稿 | 用户确认公式部分可用 |

支持基本代数、部分希腊字母和数学符号、上下标、分式、平方根、矩阵、分段函数、括号、求和、积分、连乘、极限、粗体和重音符号。解析器对未支持语法报错，禁止静默回退到 OMML 或纯图片。当前限制包括 700 token、12×12 矩阵、原生数据流小于 4096 字节；不支持全部 LaTeX 语法。复杂大型算子请用花括号明确表达式范围。

```sh
python -m pip install -r requirements.txt
python -m unittest -v test_engine test_frozen test_document
python engine.py cases.json full-demo.docx
```

GitHub Actions 检查 Python 运行、历史编码、OLE 结构、DOCX 生成和打包。真正的 MathType 双击、编辑和回存仍需要桌面实机验证。原始百公式的完整 LaTeX 输入清单未保留，现有 100 个二进制样本完整可核查，其中 29 条输入/编码配对能够重新生成。

## ChatGPT 与 Codex

Codex Skill 位于 `.agents/skills/academic-mathtype`。ChatGPT 便携 Skill 位于 `skills/chatgpt/academic-mathtype`。符合 Skill 功能资格的工作区可以上传；其他账户可把说明与源码或 wheel 一起附加到支持 Python 执行的聊天。详见 [Skill 安装和能力边界](docs/SKILLS.md)。

## 维护和发布

`v1.0.0-rc1` 标签保持不变；`FROZEN_SHA256.json` 保护原有八个冻结文件。新的编码功能须在独立分支验证。

```sh
python -m pip install build twine
python -m build
python -m twine check dist/*
```

包名 `academic-mathtype-engine`，Python 导入名 `academic_mathtype`，PEP 440 版本 `1.0.0rc1`。本地构建完成不等同于已发布 PyPI。公开分发授权仍待核查，见 [授权状态](LICENSE_STATUS.md) 和 [第三方来源](THIRD_PARTY_NOTICES.md)。未随仓库提供用户原始 Word 样本。本项目为独立的互操作工具，与 MathType 和 Microsoft Word 厂商无隶属关系。

[更新记录](CHANGELOG.md)
