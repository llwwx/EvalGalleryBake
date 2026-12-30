<h1 align="center">EvalGalleryBake</h1>

<p align="center"><strong>用一份离线 HTML 交付图表、指标与排名。</strong></p>

<p align="center"><a href="README.md">English</a> · <strong>简体中文</strong> · <a href="examples/">示例</a> · <a href="tests/">测试</a></p>

<p align="center"><img src="assets/banner.zh-CN.svg" alt="合成吸收曲线和覆盖 63 个像素的六个分块示意。" width="960"></p>

**一分钟对比两张导出图** · 按[实测字节数](examples/sizes.json)升序排列。在本地打开 `sizes.html`，选择第一行即可跳到文件较小的图卡。

```bash
python evalgallerybake.py examples/sizes.json --rank-by image_bytes --lower-is-better --out sizes.html
```

```text
wrote gallery
ranked 2 cards by image_bytes (lower first)
```

`tiles.png` 以 68,652 字节排在第一位。摘要用于核对图片，排名取自清单中填写的指标。

<p align="center"><img src="assets/badges.zh-CN.svg" alt="Python 3.11+ · 运行依赖 0 · 版本 0.1.0 · Ruff 0.17.8 · 许可 0BSD" width="531"></p>

[快速开始](#快速开始) · [集成方式](#集成方式) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [适用范围与限制](#适用范围与限制) · [开发与验证](#开发与验证)

## 为什么使用 EvalGalleryBake

随附图册把合成吸收曲线与峰深放在一起，也把分块方案与像素数放在一起。将生成的 HTML 移到别处，两张图仍能离线显示。

- 图片目录移动后，审阅者打开报告发现图丢了。
- 指标表与对应图表分离，难以逐一核对。
- 重新生成的图片沿用旧文件名，字节内容却发生变化。

![tiles.png 的字节数最少，图卡仍按原始顺序排在第二。](assets/concept.zh-CN.svg)

## 快速开始

在仓库根目录运行，使用 Python 3.11+ · 仅需标准库。

重复运行可检查覆盖保护。第二次调用预期退出 `2`。下方 JSON 示例仅选取完整清单中的第一张图卡。

```bash
python -m pip install .
evalgallerybake examples/manifest.json --out gallery.html
```

![命令行写入首份图册，拒绝覆盖，再以新文件名生成带排名的报告。](assets/demo.zh-CN.svg)

原始示例见[集成记录](examples/integration-receipt.json)。

## 集成方式

从清单目录解析图片路径，检查 PNG 或 JPEG 文件头及字节限制，再将图片作为 Base64 数据 URI 嵌入页面。图卡沿用输入顺序，标题和指标名会转义，每张卡片都可展开查看 SHA-256。

```python
import json
from pathlib import Path
from evalgallerybake import bake

root = Path("examples")
spec = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
page = bake(spec, root)
assert page == (root / "gallery.html").read_text(encoding="utf-8")
assert page.count("<article>") == 2
```

[完整清单](examples/manifest.json) · [已保存的 HTML](examples/gallery.html) · [图册截图](assets/gallery.png)。可在本地打开生成的 HTML。直接运行源码时使用 `python evalgallerybake.py examples/manifest.json --out preview.html`。

安装完成后，可在工作流中加入这一步。

```yaml
- name: Bake the gallery
  run: python -m evalgallerybake examples/manifest.json --out report.html
```

### 跨图卡比较同一指标

![离线排名表、两张图卡和实测文件字节数](assets/ranked.png)

宽屏下用 **Full width** 放大查看小字，用 **Side by side** 并排对照。焦点在切换控件上时可用方向键选择。窄屏自动单列显示。点击 **Back to ranking** 返回排名表，展开 **Image SHA256** 查看摘要。仅在提供并通过摘要核验时显示 **Pin matched**。

```python
import json
from pathlib import Path
from evalgallerybake import bake

root = Path("examples")
spec = json.loads((root / "sizes.json").read_text(encoding="utf-8"))
page = bake(spec, root, rank_by="image_bytes", lower_is_better=True)
assert page.index('href="#card-2"') < page.index('href="#card-1"')
```

所有图卡都须提供待比较的指标，并使用可比的单位。同值项目保留原顺序且共享名次，例如 1、1、3。下方图卡仍按清单顺序排列。可选的 `sha256` 字段应填图片原始字节的 64 位十六进制摘要。缺少排序指标或摘要不符时，程序会在创建输出文件之前停止。

## 输入与输出

| 字段 | 约束与含义 |
|---|---|
| `title, items` | 字符串标题，1 至 40 张图卡。拒绝重复 JSON 键。 |
| `image` | 清单目录内的 PNG 或 JPEG 相对路径。单张最多 2 MiB，图卡累计最多 20 MiB。 |
| `title, caption, metrics` | 每张卡需要标题、图注和从指标名到有限数值的映射。不接受布尔值。 |
| `HTML` | 独立页面，包含图像、指标和原始图片摘要。 |

```json
{
  "title": "Scientific workflow verification",
  "items": [
    {
      "title": "Spectral continuum",
      "caption": "Synthetic triangular absorption fixture",
      "image": "continuum.png",
      "metrics": {
        "peak_depth": 0.5,
        "absorption_area": 0.75
      }
    }
  ]
}
```

## 命令行参考

| 参数 | 作用 |
|---|---|
| `manifest` | JSON 清单路径。 |
| `--rank-by METRIC` | 增加带跳转链接的排名表，默认从高到低。 |
| `--lower-is-better` | 从低到高排列，须与 `--rank-by` 同用。 |
| `--out FILE` | 新建 HTML 文件，拒绝覆盖已有目标。 |
| `--version` | 显示版本号。 |
| `-h, --help` | 查看参数和用法。 |

| 退出码 | 含义 |
|---|---|
| `0` | 图册已生成。 |
| `2` | 输入无效、文件不可用或目标已存在。 |

## 适用范围与限制

请使用可信图片。文件头无法验证整张图的有效性。页面直接展示提供的指标，不会重新计算。编码后的 HTML 可能大于原始输入文件。

## 开发与验证

请在独立环境中运行，并确保 `dist/` 为空。[CI](.github/workflows/ci.yml) 覆盖 Linux、Windows 和 macOS 上的 Python 3.11、3.12。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

上面的 wheel 通配符适用于 Bash。在 PowerShell 中请填写生成的 wheel 文件完整路径。

[贡献说明](CONTRIBUTING.md) · [变更记录](CHANGELOG.md) · [GitHub Actions](https://github.com/llwwx/EvalGalleryBake/actions/workflows/ci.yml)

## 许可证

[0BSD](LICENSE)
