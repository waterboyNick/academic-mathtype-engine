# Academic MathType Engine

在 Linux、macOS 或 Windows 上将 LaTeX 公式集合写入 Word。每条公式都含有一个 `Equation.DSMT4` 嵌入对象和与之关联的 PNG 预览。生成端使用 Python，编辑端需要兼容并已激活的桌面版 Word 和 MathType。

**版本 1.0.0。** 作者已在 Windows Word 检查上轮交付的 105 式文档，反馈“我已经完成检查了，Word 没问题。”相同输入下，本版生成的 227 个文档部件与该文件逐字节一致。具体桌面版本及逐式编辑结果未单独报告。[English](README.md) · [验证报告](VALIDATION_REPORT.md) · [授权状态](LICENSE_STATUS.md)

**1.1.0。** 在已冻结的 1.0.0 基础上增加显式上标撇号、双曲函数、`\varepsilon`、转义百分号 `\%`，并修复 `\parallel` 在 MathType 编辑窗口中的缺字问题。详见 [1.1.0 验收记录](docs/V110_NOTATION.md)。PyPI 安装命令须在受保护的发布工作流成功后使用。

**1.1.1rc2（GitHub 最新源码）。** 引擎保留原有 OE 字体配置，修正同时上下标与嵌套字号、多行对齐锚点、大运算符及极值原生模板，并统一函数起始标记。默认使用修正后的编码，直接走原有 API 和 CLI，无需额外模块。详见 [原生符号与验证范围](docs/V111_NATIVE.md)。新版 Windows Word/MathType 桌面编辑验收和 PyPI 发布仍待完成。

## 安装与使用

使用 Python 3.10 或更高版本，在虚拟环境中直接安装 GitHub 最新整合版。

```sh
python -m pip install --upgrade "git+https://github.com/waterboyNick/academic-mathtype-engine.git@main"
academic-mathtype doctor
```

使用 CLI 时，可将下面的 UTF-8 数组保存为 `input.json`。

```json
[
  {"id":"eq1","label":"Quadratic fraction","latex":"\\frac{x_i^2+1}{y_0}"},
  {"id":"eq2","label":"Inline variable","latex":"x+1","inline":true}
]
```

```sh
academic-mathtype build input.json demo.docx
academic-mathtype validate demo.docx --expected 2
```

也可以直接运行以下 Python 示例。

```python
from academic_mathtype import build_docx, compile_latex, pack_ole, validate_docx

cases = [{"id": "q", "label": "归一化响应", "latex": r"\frac{x_i^2+1}{y_0}"},
         {"id": "r", "label": "行内残差", "latex": "r=x-y", "inline": True}]
build_docx(cases, "equations.docx")
validate_docx("equations.docx", len(cases))
ole_bytes = pack_ole(compile_latex(cases[0]["latex"]))
```

CLI 输入为 UTF-8 JSON 数组，字段见示例。JSON 字符串中的 LaTeX 反斜杠写成 `\\`。每条公式须有唯一 ID。`--title` 设置标题，`--per-page` 设置每组公式数量；CLI 覆盖已有文件需显式传入 `--overwrite`。Python API 在临时文件通过验证后替换目标。也可用 `python -m academic_mathtype` 调用同一入口。

## 公式与预览

支持部分希腊字母与数学符号、函数、上下标、分式、平方根、重音、向量、字体、围栏、矩阵、分段函数、积分、求和、连乘和下极限。大型算子的复合操作数请加花括号，例如 `\sum_{i=1}^{n}{a_i-b_i}`。当前边界包括单式 700 个词法单元、矩阵 12 × 12、原生表达式数据 1 MiB。任意宏、指定次数的根式及未列出的环境会触发错误。

完整预览需要 LaTeX、amsmath/amssymb 与 dvipng，或 XeLaTeX 和 Poppler（pdftoppm）。公式内中文另需本地中文衬线字体，例如宋体或 Noto Serif CJK SC。 缺少工具时，简单公式可使用 Mathtext；无法可靠预览的公式会停止生成并报错。

历史 PyPI 稳定版仍为 1.1.0。默认直接使用原有 API。仅复现历史字节时才需指定编译/生成参数 `profile="legacy"`，封装参数 `oe_profile=False`（CLI 为 `--legacy`）。双线体 1、长双向箭头的等义替换需显式授权 `allow_equivalent=True`（CLI 为 `--allow-equivalent`）。

## 验证与贡献

历史回归覆盖八个冻结文件、29 组精确编码、100 个历史对象及其原生流哈希。新测试集含 105 个有效输入和 10 个应拒输入，另附逐式编辑记录表。新后端的 Word、MathType 版本范围以实际验收记录为准。[历史记录](VALIDATION.md) · [新验收材料](validation/) · [架构说明](ARCHITECTURE.md)

```sh
python -m pip install ".[test]"
python -m unittest -v test_engine test_frozen test_document
python -m unittest discover -s tests -v
python -m unittest discover -s release -v
```

贡献代码时请提供最小 LaTeX 输入、预期数学结构及回归验证。请保留冻结清单与标签，避免提交私有稿件、用户配置和第三方模板。当前依赖范围见 `pyproject.toml`，历史复现版本见 `requirements.txt`。[Agent 使用说明](docs/SKILLS.md) · [源码审计](SOURCE_PROVENANCE.md) · [第三方声明](THIRD_PARTY_NOTICES.md) · [发行门禁](PYPI_RELEASE_READINESS.md)
