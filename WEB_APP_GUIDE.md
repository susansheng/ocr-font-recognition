# 🌐 Font Recognition Web App 使用指南

## 📍 项目位置
`~/Documents/文稿/代码/公共调用文件/font-classify/`

---

## 🚀 启动服务器

### 方式1: 命令行启动
```bash
cd ~/Documents/文稿/代码/公共调用文件/font-classify
python3 app.py
```

### 方式2: 后台启动
```bash
cd ~/Documents/文稿/代码/公共调用文件/font-classify
nohup python3 app.py > server.log 2>&1 &
```

### 启动成功标志
看到以下输出说明服务器启动成功：
```
============================================================
🌐 Font Recognition Web App
============================================================
📍 Server: http://localhost:5000
🔤 Supported fonts: 3473
🌍 Language: en
============================================================

 * Running on http://127.0.0.1:5000
```

---

## 🖥️ 使用网页界面

### 1. 打开浏览器
访问: **http://localhost:5000**

### 2. 上传图片
- **点击**上传区域选择图片
- 或者**拖拽**图片到上传区域
- 支持格式: PNG, JPG, JPEG, BMP, TIFF, WEBP
- 最大大小: 16MB

### 3. 选择语言
- **English** (默认) - 适合英文文字
- **Chinese** (中文) - 适合中文文字
- **Japanese** (日本語) - 适合日文文字
- **Korean** (한국어) - 适合韩文文字

### 4. 识别字体
点击 **🚀 Recognize Fonts** 按钮

### 5. 查看结果
结果包含：
- **统计摘要**
  - 文本区域数量
  - 唯一字体数量
  - 平均置信度

- **标注图片**
  - 红框标出所有文本区域
  - 显示识别的字体和字号

- **文本层详情**
  - 文本内容
  - 字体名称
  - 字号大小
  - 颜色值
  - OCR置信度
  - 字体识别置信度
  - 位置坐标

---

## 🔌 API 使用方法

### 1. 健康检查
```bash
curl http://localhost:5000/api/health
```

**返回:**
```json
{
  "status": "healthy",
  "pipeline_lang": "en",
  "supported_fonts": 3473
}
```

### 2. 字体识别 API

**端点:** `POST /api/recognize`

**参数:**
- `image` (file, required): 图片文件
- `lang` (string, optional): OCR语言，默认 'en'

**示例 (curl):**
```bash
curl -X POST \
  -F "image=@your_image.png" \
  -F "lang=en" \
  http://localhost:5000/api/recognize
```

**返回示例:**
```json
{
  "success": true,
  "image": "poster.png",
  "timestamp": "20260122_123456",
  "num_text_regions": 3,
  "annotated_image": "20260122_123456_poster_annotated.png",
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
  ]
}
```

### 3. 获取标注图片

**端点:** `GET /api/result/<filename>`

**示例:**
```bash
curl http://localhost:5000/api/result/20260122_123456_poster_annotated.png \
  --output result.png
```

---

## 🐍 Python 集成示例

### 使用 requests 库
```python
import requests

# 上传图片进行识别
with open('poster.png', 'rb') as f:
    files = {'image': f}
    data = {'lang': 'en'}
    response = requests.post('http://localhost:5000/api/recognize',
                             files=files, data=data)

result = response.json()

# 打印结果
print(f"检测到 {result['num_text_regions']} 个文本区域")
for i, layer in enumerate(result['text_layers'], 1):
    print(f"\n[{i}] 文本: {layer['text']}")
    print(f"    字体: {layer['font_name']}")
    print(f"    字号: {layer['font_size']}pt")
    print(f"    置信度: {layer['confidence_font']:.1%}")

# 下载标注图片
annotated_url = f"http://localhost:5000/api/result/{result['annotated_image']}"
img_response = requests.get(annotated_url)
with open('annotated_result.png', 'wb') as f:
    f.write(img_response.content)
```

### 批量处理
```python
import requests
import glob

for img_path in glob.glob('images/*.jpg'):
    print(f"Processing {img_path}...")

    with open(img_path, 'rb') as f:
        response = requests.post(
            'http://localhost:5000/api/recognize',
            files={'image': f},
            data={'lang': 'en'}
        )

    result = response.json()
    print(f"  Found {result['num_text_regions']} text regions")

    # 收集所有字体
    fonts = [layer['font_name'] for layer in result['text_layers']]
    print(f"  Fonts: {', '.join(set(fonts))}")
```

---

## 💡 使用技巧

### 1. 提高识别准确率
- ✅ 使用高分辨率图片 (推荐 > 1000px)
- ✅ 确保文字清晰可辨
- ✅ 文字与背景对比度高
- ✅ 选择正确的OCR语言

### 2. 性能优化
- 图片尺寸越大，处理时间越长
- 首次启动需要加载模型（~10秒）
- 后续请求速度较快（~2-5秒/张）

### 3. 多语言支持
```bash
# 英文（默认）
curl -F "image=@english.png" -F "lang=en" http://localhost:5000/api/recognize

# 中文
curl -F "image=@chinese.png" -F "lang=ch" http://localhost:5000/api/recognize

# 日文
curl -F "image=@japanese.png" -F "lang=japan" http://localhost:5000/api/recognize

# 韩文
curl -F "image=@korean.png" -F "lang=korean" http://localhost:5000/api/recognize
```

---

## 🛠️ 配置说明

### 修改端口
编辑 `app.py` 最后一行:
```python
app.run(debug=True, host='0.0.0.0', port=5000)  # 改为其他端口
```

### 修改最大文件大小
编辑 `app.py`:
```python
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB，可以修改
```

### 更改默认语言
编辑 `app.py`:
```python
pipeline = OCRFontPipeline(lang='en')  # 改为 'ch', 'japan', 'korean' 等
```

---

## 🔍 故障排除

### Q1: 启动时报错 "Address already in use"
**原因:** 端口5000已被占用

**解决方案:**
```bash
# 查找占用进程
lsof -i :5000

# 杀掉进程
kill -9 <PID>

# 或者修改端口
# 在 app.py 中改为其他端口如 5001
```

### Q2: 访问 http://localhost:5000 显示无法连接
**检查:**
1. 确认服务器是否正在运行
2. 检查防火墙设置
3. 尝试使用 http://127.0.0.1:5000

### Q3: 上传图片后一直加载
**可能原因:**
1. 图片太大（超过16MB）
2. 服务器处理中（大图需要更长时间）
3. 后端崩溃

**解决方案:**
1. 检查浏览器控制台错误信息
2. 查看服务器日志输出
3. 减小图片尺寸重试

### Q4: OCR没有检测到文字
**原因:**
- 文字太小或模糊
- 对比度太低
- 选择了错误的语言

**解决方案:**
1. 使用更高质量的图片
2. 确保选择了正确的OCR语言
3. 调整图片对比度

---

## 🎯 实战示例

### 示例1: 分析设计海报
```bash
# 启动服务器
python3 app.py

# 在浏览器打开 http://localhost:5000
# 上传海报图片
# 查看识别出的所有字体和属性
```

### 示例2: 批量分析品牌素材
```python
import requests
import json
from collections import Counter

fonts_used = []

for img in ['ad1.jpg', 'ad2.jpg', 'ad3.jpg']:
    with open(img, 'rb') as f:
        response = requests.post(
            'http://localhost:5000/api/recognize',
            files={'image': f}
        )

    result = response.json()
    for layer in result['text_layers']:
        fonts_used.append(layer['font_name'])

# 统计最常用的字体
font_counts = Counter(fonts_used)
print("品牌最常用字体:")
for font, count in font_counts.most_common(5):
    print(f"  {font}: {count}次")
```

### 示例3: 导出为CSV
```python
import requests
import pandas as pd

with open('design.png', 'rb') as f:
    response = requests.post(
        'http://localhost:5000/api/recognize',
        files={'image': f}
    )

result = response.json()

# 转换为DataFrame
df = pd.DataFrame(result['text_layers'])

# 选择需要的列
df = df[['text', 'font_name', 'font_size', 'confidence_font', 'confidence_ocr']]

# 导出CSV
df.to_csv('font_analysis.csv', index=False)
print("已导出到 font_analysis.csv")
```

---

## 📂 文件结构

```
font-classify/
├── app.py                      # ⭐ Flask Web应用
├── templates/
│   └── index.html              # ⭐ 网页前端
├── font_recognizer.py          # 字体识别模块
├── ocr_font_pipeline.py        # OCR Pipeline
├── 快速使用指南.md              # 命令行使用指南
└── WEB_APP_GUIDE.md            # 本文档
```

---

## 🎉 开始使用

### 快速启动三步走：
```bash
# 1. 进入目录
cd ~/Documents/文稿/代码/公共调用文件/font-classify

# 2. 启动服务器
python3 app.py

# 3. 打开浏览器访问
# http://localhost:5000
```

---

**有问题随时问！享受字体识别吧！ 🚀**
