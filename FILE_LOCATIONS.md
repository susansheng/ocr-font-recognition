# 📁 项目文件完整清单

## 🏠 主目录位置

**所有文件都在**: `/Users/sxsheng/font-classify/`

```bash
cd /Users/sxsheng/font-classify
```

---

## 📂 目录结构

```
/Users/sxsheng/font-classify/
│
├── 📖 官方文件（Storia-AI 提供）
│   ├── README.md                          # 官方说明文档
│   ├── requirements.txt                   # Python 依赖列表
│   ├── dataset_generation.py              # 数据集生成工具
│   ├── train.py                           # 模型训练脚本
│   ├── infer.py                           # 推理脚本（自定义模型）
│   ├── infer_pretrained.py                # 推理脚本（预训练模型）
│   ├── google_fonts_mapping.tsv           # 字体名称映射表（3473个字体）
│   ├── class_names.txt                    # 类别名称列表
│   └── blacklisted_fonts.txt              # 黑名单字体
│
├── 🆕 我创建的核心文件
│   ├── font_recognizer.py                 # ⭐ 字体识别器封装（易用API）
│   ├── ocr_font_pipeline.py               # ⭐ OCR + 字体识别完整Pipeline
│   ├── INSTALLATION_COMPLETE.md           # 安装完成文档
│   └── PIPELINE_DEMO_SUCCESS.md           # Pipeline演示文档
│
├── 🧪 测试与演示文件
│   ├── create_demo_poster.py              # 创建演示海报
│   ├── create_simple_test.py              # 创建简单测试图
│   ├── test_font_recognition.py           # 字体识别测试
│   └── test_ocr.py                        # OCR测试
│
├── 📁 sample_data/                        # 示例数据目录
│   ├── backgrounds/                       # 背景图片（10张）
│   ├── fonts/                             # 示例字体（3个）
│   │   ├── Pacifico-Regular.ttf
│   │   ├── PermanentMarker-Regular.ttf
│   │   └── UnifrakturMaguntia-Book.ttf
│   ├── output/                            # 生成的数据集
│   │   ├── Pacifico-Regular/              # Pacifico字体样本（4张图）
│   │   ├── PermanentMarker-Regular/       # PermanentMarker样本
│   │   └── test/                          # 测试图片
│   └── textfile.txt                       # 示例文本
│
└── 📁 demo_output/                        # 演示输出目录
    ├── demo_poster.png                    # 演示海报（原图）
    ├── demo_poster_annotated.png          # 标注结果
    ├── demo_poster_result.json            # JSON数据
    ├── simple_test.png                    # 简单测试图（原图）
    ├── simple_test_annotated.png          # ⭐ 标注结果（可视化）
    └── simple_test_result.json            # ⭐ JSON结果（结构化数据）
```

---

## 💾 模型文件位置（自动下载）

### 1. font-classify 模型
**位置**: `~/.cache/huggingface/hub/models--storia--font-classify-onnx/`

```bash
# 查看模型文件
ls -lh ~/.cache/huggingface/hub/models--storia--font-classify-onnx/
```

**包含**:
- `model.onnx` - 字体识别模型（~50MB）
- `model_config.yaml` - 模型配置

### 2. PaddleOCR 模型
**位置**: `~/.paddlex/official_models/`

```bash
# 查看所有下载的OCR模型
ls -lh ~/.paddlex/official_models/
```

**包含**:
- `PP-OCRv5_server_det/` - 文本检测模型
- `en_PP-OCRv5_mobile_rec/` - 英文识别模型
- `PP-LCNet_x1_0_doc_ori/` - 文档方向分类
- `PP-LCNet_x1_0_textline_ori/` - 文本行方向
- `UVDoc/` - 文档矫正

---

## ⭐ 核心文件详解

### 1. `font_recognizer.py` - 字体识别器
**路径**: `/Users/sxsheng/font-classify/font_recognizer.py`

**功能**:
- 封装 font-classify 预训练模型
- 提供简单易用的 API
- 支持单张/批量识别
- 返回 Top-K 候选字体

**使用**:
```python
from font_recognizer import FontRecognizer

recognizer = FontRecognizer()
result = recognizer.recognize('image.png')
print(result['font_name'])
```

---

### 2. `ocr_font_pipeline.py` - 完整Pipeline
**路径**: `/Users/sxsheng/font-classify/ocr_font_pipeline.py`

**功能**:
- OCR 文本检测与识别（PaddleOCR）
- 字体识别（font-classify）
- 属性估算（字号、颜色）
- 可视化标注
- JSON 数据导出

**使用**:
```bash
# 命令行
python3 ocr_font_pipeline.py your_image.png

# Python
from ocr_font_pipeline import OCRFontPipeline
pipeline = OCRFontPipeline()
text_layers = pipeline.process('image.png')
```

---

### 3. 输出文件示例

#### `demo_output/simple_test_result.json`
**路径**: `/Users/sxsheng/font-classify/demo_output/simple_test_result.json`

**内容**:
```json
{
  "image": "demo_output/simple_test.png",
  "num_text_regions": 3,
  "text_layers": [
    {
      "text": "Hello World",
      "font_name": "Gothic A1",
      "font_size": 48,
      "color": [255, 255, 255],
      "confidence_ocr": 0.998,
      "confidence_font": 0.776,
      "bbox": [[31,29], [311,31], [311,86], [30,83]],
      "center": [170.75, 57.25],
      "width": 281,
      "height": 57
    }
    // ... 更多层
  ]
}
```

---

## 🔍 快速查找文件

```bash
# 进入项目目录
cd /Users/sxsheng/font-classify

# 列出所有Python文件
ls -lh *.py

# 查看所有Markdown文档
ls -lh *.md

# 查看演示输出
ls -lh demo_output/

# 查看生成的数据集
ls -lh sample_data/output/
```

---

## 📦 依赖与环境

### Python 包位置
**位置**: `~/Library/Python/3.9/lib/python/site-packages/`

**关键包**:
- `paddleocr/` - OCR 引擎
- `onnxruntime/` - 推理引擎
- `torch/` - PyTorch
- `PIL/` - 图像处理
- `numpy/` - 数值计算

### 查看已安装包
```bash
pip3 list | grep -E "paddleocr|onnxruntime|torch|timm|albumentations"
```

---

## 🚀 使用指南

### 快速启动
```bash
# 1. 进入项目目录
cd /Users/sxsheng/font-classify

# 2. 测试字体识别
python3 font_recognizer.py demo_output/simple_test.png

# 3. 运行完整Pipeline
python3 ocr_font_pipeline.py demo_output/simple_test.png

# 4. 处理你自己的图片
python3 ocr_font_pipeline.py ~/Desktop/my_poster.jpg
```

### 集成到你的项目
```python
import sys
sys.path.append('/Users/sxsheng/font-classify')

from font_recognizer import FontRecognizer
from ocr_font_pipeline import OCRFontPipeline

# 使用...
```

---

## 💡 重要路径总结

| 用途 | 路径 |
|------|------|
| **项目根目录** | `/Users/sxsheng/font-classify/` |
| **核心Pipeline** | `/Users/sxsheng/font-classify/ocr_font_pipeline.py` |
| **字体识别器** | `/Users/sxsheng/font-classify/font_recognizer.py` |
| **演示输出** | `/Users/sxsheng/font-classify/demo_output/` |
| **模型缓存** | `~/.cache/huggingface/hub/` 和 `~/.paddlex/` |
| **文档** | `/Users/sxsheng/font-classify/*.md` |

---

## 🗂️ 如果需要迁移项目

### 方式1: 复制整个目录
```bash
# 备份整个项目
cp -r /Users/sxsheng/font-classify ~/backup/font-classify

# 或者打包
cd /Users/sxsheng
tar -czf font-classify.tar.gz font-classify/
```

### 方式2: Git 管理
```bash
cd /Users/sxsheng/font-classify
git init
git add *.py *.md demo_output/ sample_data/
git commit -m "Initial commit"
```

### 方式3: 只复制核心文件
```bash
mkdir ~/my-project/font-recognition
cp /Users/sxsheng/font-classify/font_recognizer.py ~/my-project/
cp /Users/sxsheng/font-classify/ocr_font_pipeline.py ~/my-project/
```

**注意**: 模型会自动从 HuggingFace 下载，不需要手动复制。

---

## 📞 需要帮助？

如果找不到某个文件：
```bash
# 在项目目录搜索
cd /Users/sxsheng/font-classify
find . -name "文件名"

# 例如：搜索所有JSON文件
find . -name "*.json"
```

所有重要文件都在 `/Users/sxsheng/font-classify/` 下！
