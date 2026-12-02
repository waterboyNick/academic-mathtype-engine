# Academic MathType Engine

在 Linux、macOS 或 Windows 上将 LaTeX 公式集合写入 Word。每条公式都含有一个 `Equation.DSMT4` 嵌入对象和与之关联的 PNG 预览。生成端使用 Python，编辑端需要兼容并已激活的桌面版 Word 和 MathType。

本分支的开发版本为 **1.0.0.dev1**。新对象的 Windows 实机编辑验收和公开发行授权仍待完成。历史 V11 的 100/100 为作者对冻结版本的实测反馈。[English](README.md) · [验证报告](VALIDATION_REPORT.md) · [授权状态](LICENSE_STATUS.md)

## 安装与使用

使用 Python 3.10 或更高版本。在获准使用的本地分支检出目录中创建虚拟环境，执行以下命令。项目拟采用的 PyPI 分发名称为 `academic-mathtype-engine`。

```sh
python -m pip install .
academic-mathtype doctor
academic-mathtype build examples/quickstart.json demo.docx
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

完整预览需要 TeX 环境提供 `latex`、`amsmath`、`amssymb` 和 `dvipng`。缺少命令时使用 Matplotlib mathtext，适用于较简单的公式。生成失败时查看错误中的公式 ID。使用 `doctor` 检查原生数据往返和 TeX 命令路径。未支持语法或预览失败会终止生成。

## 本地兼容配置

默认独立后端安装后即可使用。如需测试指定 MathType 环境的字体和首选项，可在适用条款允许的情况下，新建仅含一个简单 MathType 公式（例如 *x*）的 DOCX，在本机执行以下命令。

```sh
academic-mathtype init --sample sample.docx --profile office7
academic-mathtype doctor --profile office7
academic-mathtype build examples/quickstart.json local.docx --profile office7
academic-mathtype reset --profile office7
```

同名初始化会替换旧设置。本地用户目录只保存经校验的 MTEF 初始化数据，支持使用 `--config-dir` 指定目录。配置损坏、版本不兼容或指定名称缺失时会报错。样本和配置请保存在获准的设备上。[资产来源审计](ASSET_PROVENANCE.md)

## 验证与贡献

历史回归覆盖八个冻结文件、29 组精确编码、100 个历史对象及其原生流哈希。新测试集逐条记录预览、双击启动、数学语义、修改、回存和重新打开。新后端的 Word、MathType 版本范围以实际验收记录为准。[历史记录](VALIDATION.md) · [新验收材料](validation/) · [架构说明](ARCHITECTURE.md)

```sh
python -m pip install ".[test]"
python -m unittest -v test_engine test_frozen test_document
python -m unittest discover -s tests -v
python -m unittest discover -s release -v
```

贡献代码时请提供最小 LaTeX 输入、预期数学结构及回归验证。请保留冻结清单与标签，避免提交私有稿件、用户配置和第三方模板。当前依赖范围见 `pyproject.toml`，历史复现版本见 `requirements.txt`。[Agent 使用说明](docs/SKILLS.md) · [源码审计](SOURCE_PROVENANCE.md) · [第三方声明](THIRD_PARTY_NOTICES.md) · [发行门禁](PYPI_RELEASE_READINESS.md)
