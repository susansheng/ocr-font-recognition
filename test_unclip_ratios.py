#!/usr/bin/env python3
"""
对比不同的 det_db_unclip_ratio 参数值
找出最佳配置
"""
from paddleocr import PaddleOCR
from PIL import Image, ImageDraw, ImageFont
import numpy as np

image_path = '/Users/sxsheng/Desktop/test.png'
image = Image.open(image_path)
if image.mode != 'RGB':
    image = image.convert('RGB')
image_np = np.array(image)

print("="*80)
print("🔬 测试不同的 det_db_unclip_ratio 参数")
print("="*80)

# 测试不同的参数值
unclip_ratios = [2.0, 1.5, 1.3, 1.0, 0.8]

try:
    font = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 16)
except:
    font = ImageFont.load_default()

for ratio in unclip_ratios:
    print(f"\n📊 测试 unclip_ratio={ratio}")

    # 初始化OCR
    ocr = PaddleOCR(
        lang='ch',
        text_det_unclip_ratio=ratio,
    )

    # 运行OCR
    results = ocr.predict(image_np)
    result_dict = results[0]
    dt_polys = result_dict.get('dt_polys', [])
    rec_texts = result_dict.get('rec_texts', [])

    print(f"   检测到 {len(dt_polys)} 个文本区域")

    # 只分析第二个区域 "全季酒店..."
    if len(dt_polys) > 1:
        bbox = dt_polys[1].tolist() if hasattr(dt_polys[1], 'tolist') else dt_polys[1]
        text = rec_texts[1] if 1 < len(rec_texts) else ""

        # 计算边界框尺寸
        xs = [p[0] for p in bbox[:4]]
        ys = [p[1] for p in bbox[:4]]
        width = max(xs) - min(xs)
        height = max(ys) - min(ys)

        print(f"   第2区域 '{text}': {width:.0f}x{height:.0f}px")

    # 可视化
    viz = image.copy()
    draw = ImageDraw.Draw(viz)

    # 只绘制前5个区域
    for i in range(min(5, len(dt_polys))):
        bbox = dt_polys[i].tolist() if hasattr(dt_polys[i], 'tolist') else dt_polys[i]
        points = [(int(p[0]), int(p[1])) for p in bbox[:4]]

        for j in range(4):
            draw.line([points[j], points[(j+1)%4]], fill='red', width=3)

    # 添加标题
    draw.rectangle([(10, 10), (450, 45)], fill='black')
    draw.text((15, 15), f"unclip_ratio={ratio}", fill='red', font=font)

    output_file = f'unclip_{ratio}.png'
    viz.save(output_file)
    print(f"   ✅ {output_file}")

print("\n" + "="*80)
print("📊 对比说明")
print("="*80)
print("\nunclip_ratio 参数的作用:")
print("  - 数值越大，边界框越大 (包含更多背景)")
print("  - 数值越小，边界框越小 (更贴近文字)")
print("  - 默认值: 2.0")
print("\n建议:")
print("  查看生成的图片，选择框最贴合文字的参数值")
print("  通常1.0-1.5之间效果较好")

print("\n生成的文件:")
for ratio in unclip_ratios:
    print(f"  - unclip_{ratio}.png")

print(f"\n快速查看:")
print(f"  open unclip_*.png")
