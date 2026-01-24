#!/usr/bin/env python3
"""
详细诊断 OCR 边界框问题
展示完整的数据流和可能的偏移原因
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from paddleocr import PaddleOCR
import sys

if len(sys.argv) < 2:
    print("Usage: python3 diagnose_bbox.py <image_path>")
    sys.exit(1)

image_path = sys.argv[1]

print("="*80)
print("📊 OCR 边界框诊断报告")
print("="*80)

# 1. 加载图像
print("\n【步骤1】加载图像")
image = Image.open(image_path)
print(f"  原始图像模式: {image.mode}")
print(f"  原始图像尺寸: {image.size} (宽x高)")

# 转换为 RGB
if image.mode != 'RGB':
    image = image.convert('RGB')
    print(f"  转换后模式: {image.mode}")

image_np = np.array(image)
print(f"  NumPy 数组形状: {image_np.shape} (高x宽x通道)")

# 2. 初始化 OCR
print("\n【步骤2】初始化 PaddleOCR")
ocr = PaddleOCR(lang='ch')

# 3. 运行 OCR
print("\n【步骤3】运行 OCR")
results = ocr.predict(image_np)

if results and len(results) > 0:
    result_dict = results[0]

    dt_polys = result_dict.get('dt_polys', [])
    rec_polys = result_dict.get('rec_polys', [])
    rec_texts = result_dict.get('rec_texts', [])
    rec_scores = result_dict.get('rec_scores', [])

    print(f"  检测到文本区域数: {len(rec_texts)}")
    print(f"  dt_polys 数量: {len(dt_polys)}")
    print(f"  rec_polys 数量: {len(rec_polys)}")

    # 4. 分析前3个文本区域
    print("\n【步骤4】详细分析前3个文本区域")
    print("="*80)

    for i in range(min(3, len(rec_texts))):
        print(f"\n区域 {i+1}: '{rec_texts[i]}'")
        print(f"  OCR 置信度: {rec_scores[i]:.2%}")

        if i < len(dt_polys):
            dt_bbox = dt_polys[i].tolist() if hasattr(dt_polys[i], 'tolist') else dt_polys[i]
            print(f"\n  dt_polys (检测框) - 这是 OCR 检测阶段返回的坐标:")
            for j, point in enumerate(dt_bbox[:4]):
                print(f"    顶点{j+1}: ({point[0]:6.1f}, {point[1]:6.1f})")

        if i < len(rec_polys):
            rec_bbox = rec_polys[i].tolist() if hasattr(rec_polys[i], 'tolist') else rec_polys[i]
            print(f"\n  rec_polys (识别框) - 这是 OCR 识别阶段返回的坐标:")
            for j, point in enumerate(rec_bbox[:4]):
                print(f"    顶点{j+1}: ({point[0]:6.1f}, {point[1]:6.1f})")

        # 检查是否相同
        if i < len(dt_polys) and i < len(rec_polys):
            dt_bbox = dt_polys[i].tolist() if hasattr(dt_polys[i], 'tolist') else dt_polys[i]
            rec_bbox = rec_polys[i].tolist() if hasattr(rec_polys[i], 'tolist') else rec_polys[i]

            is_same = np.allclose(dt_bbox[:4], rec_bbox[:4], atol=1.0)
            print(f"\n  ⚠️  dt_polys 和 rec_polys {'基本相同' if is_same else '存在差异'}")

    # 5. 可视化测试
    print("\n" + "="*80)
    print("【步骤5】生成可视化测试图")

    viz_image = image.copy()
    draw = ImageDraw.Draw(viz_image)

    try:
        font = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 14)
    except:
        font = ImageFont.load_default()

    # 使用 dt_polys 绘制
    for i, text in enumerate(rec_texts[:5]):
        if i < len(dt_polys):
            bbox = dt_polys[i].tolist() if hasattr(dt_polys[i], 'tolist') else dt_polys[i]
            bbox_points = [(int(p[0]), int(p[1])) for p in bbox[:4]]

            # 绘制红框
            for j in range(4):
                start = bbox_points[j]
                end = bbox_points[(j + 1) % 4]
                draw.line([start, end], fill='red', width=3)

            # 绘制标签
            label = f"{i+1}. {text[:10]}..."
            min_y = min(p[1] for p in bbox[:4])
            label_x = int(bbox[0][0])
            label_y = int(max(0, min_y - 20))

            draw.text((label_x, label_y), label, fill='red', font=font)

    output_path = image_path.replace('.png', '_diagnose.png')
    viz_image.save(output_path)
    print(f"  ✅ 诊断图已保存: {output_path}")

    # 6. 总结
    print("\n" + "="*80)
    print("【诊断总结】")
    print("="*80)
    print("\n可能导致偏移的原因:")
    print("  1. 图像缩放问题 - 如果 Web 界面缩放了图片，坐标需要相应调整")
    print("  2. 坐标系统不一致 - PIL 和 numpy 的坐标系可能有差异")
    print("  3. 浏览器渲染问题 - CSS 缩放会导致显示偏移")
    print("  4. 绘制方法问题 - polygon vs line 的渲染差异")
    print("\n建议:")
    print("  - 检查 Web 界面是否对图片进行了缩放")
    print("  - 确保坐标使用的是原始图像尺寸")
    print("  - 查看诊断图片验证绘制是否正确")

else:
    print("❌ OCR 未返回结果")

print("\n" + "="*80)
