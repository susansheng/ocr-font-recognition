# Font-Classify 安装完成！✅

## 📦 安装内容

✅ Storia-AI font-classify 仓库已克隆
✅ 所有依赖已安装
✅ 预训练模型已测试（支持 3,473 种 Google Fonts）
✅ Python 包装器已创建

---

## 🚀 快速使用

### 方法1: 使用包装器类（推荐）

```python
from font_recognizer import FontRecognizer

# 初始化识别器（首次运行会自动下载模型）
recognizer = FontRecognizer()

# 识别单张图片
result = recognizer.recognize('your_image.png')
print(f"字体: {result['font_name']}")
print(f"置信度: {result['confidence']:.2%}")

# 查看 Top-5 候选
for i, font in enumerate(result['top_k'], 1):
    print(f"{i}. {font['font_name']}: {font['confidence']:.2%}")

# 批量识别
images = ['img1.png', 'img2.png', 'img3.png']
results = recognizer.batch_recognize(images)
```

### 方法2: 命令行使用

```bash
# 单个图片
python3 font_recognizer.py your_image.png

# 指定返回Top-K个结果
python3 font_recognizer.py your_image.png --top-k 10
```

### 方法3: 使用原始脚本

```bash
# 识别文件夹中的所有图片
python3 infer_pretrained.py --data_folder=path/to/images/
```

---

## 📁 目录结构

```
/Users/sxsheng/font-classify/
├── README.md                    # 官方文档
├── requirements.txt             # 依赖列表
├── font_recognizer.py          # 🆕 Python 包装器（易用）
├── infer_pretrained.py         # 原始推理脚本
├── dataset_generation.py       # 数据集生成
├── train.py                    # 模型训练
├── google_fonts_mapping.tsv    # 字体名称映射表
└── sample_data/                # 测试数据
    ├── backgrounds/            # 背景图片
    ├── fonts/                  # 示例字体
    └── output/                 # 生成的测试图片
```

---

## 🎯 集成到你的项目

### 场景1: OCR后的字体识别

```python
from font_recognizer import FontRecognizer
from paddleocr import PaddleOCR
from PIL import Image

# 初始化
ocr = PaddleOCR(lang='ch')
font_recognizer = FontRecognizer()

# 读取图片
image = Image.open('poster.png')

# OCR识别文本区域
ocr_results = ocr.ocr('poster.png')

# 对每个文本区域识别字体
for line in ocr_results[0]:
    bbox, (text, confidence) = line

    # 裁剪文本区域
    x1, y1 = int(bbox[0][0]), int(bbox[0][1])
    x2, y2 = int(bbox[2][0]), int(bbox[2][1])
    text_crop = image.crop((x1, y1, x2, y2))

    # 识别字体
    font_result = font_recognizer.recognize(text_crop)

    print(f"文本: {text}")
    print(f"字体: {font_result['font_name']}")
    print(f"置信度: {font_result['confidence']:.2%}\n")
```

### 场景2: 设计工具集成

```python
from font_recognizer import FontRecognizer
from PIL import Image, ImageDraw, ImageFont

recognizer = FontRecognizer()

# 识别字体
result = recognizer.recognize('text_sample.png')
font_name = result['font_name']

# 如果置信度高，使用识别的字体重新渲染
if result['confidence'] > 0.8:
    print(f"✅ 高置信度识别: {font_name}")

    # 查找本地字体文件
    font_path = f"/path/to/fonts/{result['font_filename']}"
    font = ImageFont.truetype(font_path, size=48)

    # 重新渲染
    img = Image.new('RGB', (400, 200), 'white')
    draw = ImageDraw.Draw(img)
    draw.text((50, 80), "Rendered Text", font=font, fill='black')
    img.save('output.png')
else:
    print(f"⚠️  低置信度: {result['confidence']:.2%}，请人工确认")
```

---

## 🔧 进阶功能

### 1. 训练自定义字体模型

如果需要识别非 Google Fonts（如中文字体、商业字体）：

```bash
# 1. 准备字体文件
mkdir my_fonts
cp /path/to/chinese/fonts/*.ttf my_fonts/

# 2. 生成训练数据
python3 dataset_generation.py 10000 \
    --backgrounds=sample_data/backgrounds \
    --fonts=my_fonts \
    --output=my_dataset

# 3. 训练模型
python3 train.py \
    --image_folder=my_dataset \
    --output_folder=my_model \
    --network_type=resnet50 \
    --epochs=50
```

### 2. 混合识别器（Google Fonts + 自定义字体）

```python
class HybridFontRecognizer:
    def __init__(self):
        # Google Fonts 识别器
        self.google_recognizer = FontRecognizer()

        # 自定义字体识别器（需要先训练）
        # self.custom_recognizer = CustomRecognizer('my_model/')

    def recognize(self, image):
        # 先尝试 Google Fonts
        result = self.google_recognizer.recognize(image)

        if result['confidence'] > 0.85:
            return result

        # 置信度低，尝试自定义模型
        # custom_result = self.custom_recognizer.recognize(image)
        # return custom_result if custom_result['confidence'] > result['confidence'] else result

        return result
```

---

## 📊 性能优化

### GPU 加速

编辑 `font_recognizer.py`，修改第 44 行：

```python
# CPU (默认)
providers=['CPUExecutionProvider']

# 改为 GPU
providers=['CUDAExecutionProvider', 'CPUExecutionProvider']
```

需要安装 GPU 版本：
```bash
pip3 uninstall onnxruntime
pip3 install onnxruntime-gpu
```

### 批量处理优化

```python
# 不推荐：逐张处理
for img in images:
    result = recognizer.recognize(img)  # 每次都有预处理开销

# 推荐：批量处理
results = recognizer.batch_recognize(images)  # 更高效
```

---

## 📝 限制与注意事项

1. **字体覆盖**：
   - ✅ 支持 3,473 种 Google Fonts
   - ❌ 不支持商业字体（Adobe, Monotype 等）
   - ⚠️  中文字体支持有限（Google Fonts 中文字体较少）

2. **输入要求**：
   - 文本需要清晰可辨
   - 建议文本高度 > 20px
   - 支持程序化渲染和 AI 生成图像

3. **性能**：
   - CPU 推理：约 50-100ms/张
   - GPU 推理：约 10-20ms/张

---

## 🐛 故障排除

### 问题1: numpy 版本冲突

```bash
# 解决方案：降级到 numpy 1.x
pip3 install "numpy<2"
```

### 问题2: 模型下载失败

```bash
# 手动下载模型
huggingface-cli download storia/font-classify-onnx --local-dir ./models
```

### 问题3: 识别准确率低

```python
# 1. 检查图片质量
result = recognizer.recognize(image)
if result['confidence'] < 0.5:
    print("⚠️  图片质量可能不够清晰")

# 2. 查看 Top-5 候选
for font in result['top_k']:
    print(f"{font['font_name']}: {font['confidence']:.2%}")
```

---

## 📚 相关资源

- 🌐 官方仓库: https://github.com/Storia-AI/font-classify
- 🤗 预训练模型: https://huggingface.co/storia/font-classify-onnx
- 🎨 Google Fonts: https://fonts.google.com
- 🖥️  在线 Demo: https://lab.storia.ai?feature=detect_font

---

## ✅ 下一步

现在你可以：

1. **快速测试**：
   ```bash
   python3 font_recognizer.py sample_data/output/test/test_image.png
   ```

2. **集成到 OCR Pipeline**：
   参考"场景1: OCR后的字体识别"

3. **训练自定义模型**：
   如果需要识别中文字体或商业字体

4. **部署到生产**：
   使用 FastAPI/Flask 封装为 REST API

---

**🎉 安装完成！祝你使用愉快！**
