#!/usr/bin/env python3
"""
测量 OCR 边界框与实际文本的像素偏移
通过颜色分析找到实际文字的边界,与 OCR 返回的边界框对比
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from paddleocr import PaddleOCR
import sys

def find_actual_text_bounds(image_crop):
    """
    通过颜色分析找到实际文字的边界
    返回: (top, bottom, left, right) 相对于裁剪图的坐标
    """
    # 转灰度
    gray = np.array(image_crop.convert('L'))

    # 二值化 (文字通常是深色,背景是浅色)
    threshold = 200
    binary = gray < threshold

    # 找到非零像素的边界
    rows = np.any(binary, axis=1)
    cols = np.any(binary, axis=0)

    if not rows.any() or not cols.any():
        return None

    top = np.argmax(rows)
    bottom = len(rows) - np.argmax(rows[::-1]) - 1
    left = np.argmax(cols)
    right = len(cols) - np.argmax(cols[::-1]) - 1

    return (top, bottom, left, right)

def main(image_path):
    print("="*80)
    print("📏 OCR 边界框偏移测量")
    print("="*80)

    # 加载图片
    print("\n【步骤1】加载图片和运行 OCR")
    image = Image.open(image_path)
    if image.mode != 'RGB':
        image = image.convert('RGB')

    image_np = np.array(image)

    # 运行 OCR
    ocr = PaddleOCR(lang='ch')
    results = ocr.predict(image_np)

    if not results or len(results) == 0:
        print("❌ OCR 未返回结果")
        return

    result_dict = results[0]
    dt_polys = result_dict.get('dt_polys', [])
    rec_texts = result_dict.get('rec_texts', [])
    rec_scores = result_dict.get('rec_scores', [])

    print(f"  检测到 {len(dt_polys)} 个文本区域\n")

    # 分析前3个置信度高的区域
    print("【步骤2】测量偏移量")
    print("="*80)

    measurements = []

    for i in range(min(5, len(dt_polys))):
        bbox = dt_polys[i].tolist() if hasattr(dt_polys[i], 'tolist') else dt_polys[i]
        text = rec_texts[i] if i < len(rec_texts) else "N/A"
        score = rec_scores[i] if i < len(rec_scores) else 0.0

        # 只分析置信度高的区域
        if score < 0.8:
            continue

        print(f"\n区域 {i+1}: '{text}'")
        print(f"  OCR 置信度: {score:.2%}")

        # 裁剪 OCR 边界框区域
        xs = [p[0] for p in bbox[:4]]
        ys = [p[1] for p in bbox[:4]]
        x1, y1 = int(min(xs)), int(min(ys))
        x2, y2 = int(max(xs)), int(max(ys))

        # 添加小padding确保包含完整文字
        padding = 5
        x1 = max(0, x1 - padding)
        y1 = max(0, y1 - padding)
        x2 = min(image.width, x2 + padding)
        y2 = min(image.height, y2 + padding)

        crop = image.crop((x1, y1, x2, y2))

        # 找到实际文字边界
        actual_bounds = find_actual_text_bounds(crop)

        if actual_bounds is None:
            print("  ⚠️  无法检测到文字边界")
            continue

        actual_top, actual_bottom, actual_left, actual_right = actual_bounds

        # 计算偏移 (相对于OCR边界框)
        # OCR 边界框的尺寸
        ocr_width = x2 - x1
        ocr_height = y2 - y1

        # 实际文字在裁剪图中的位置
        text_top_in_crop = actual_top
        text_bottom_in_crop = actual_bottom
        text_left_in_crop = actual_left
        text_right_in_crop = actual_right

        # 计算边距 (OCR框与实际文字的距离)
        top_offset = text_top_in_crop - padding  # 减去我们添加的padding
        bottom_offset = (ocr_height - padding) - text_bottom_in_crop
        left_offset = text_left_in_crop - padding
        right_offset = (ocr_width - padding) - text_right_in_crop

        print(f"\n  OCR 边界框尺寸: {ocr_width - 2*padding}px × {ocr_height - 2*padding}px")
        print(f"  实际文字尺寸: {text_right_in_crop - text_left_in_crop}px × {text_bottom_in_crop - text_top_in_crop}px")
        print(f"\n  边界偏移量 (像素):")
        print(f"    上边距: {top_offset:+.1f}px  {'✅ 正常' if abs(top_offset) < 3 else '⚠️  偏移较大'}")
        print(f"    下边距: {bottom_offset:+.1f}px  {'✅ 正常' if abs(bottom_offset) < 3 else '⚠️  偏移较大'}")
        print(f"    左边距: {left_offset:+.1f}px  {'✅ 正常' if abs(left_offset) < 3 else '⚠️  偏移较大'}")
        print(f"    右边距: {right_offset:+.1f}px  {'✅ 正常' if abs(right_offset) < 3 else '⚠️  偏移较大'}")

        # 计算总偏移
        avg_offset = (abs(top_offset) + abs(bottom_offset) + abs(left_offset) + abs(right_offset)) / 4
        print(f"  平均偏移: {avg_offset:.1f}px")

        measurements.append({
            'text': text,
            'top_offset': top_offset,
            'bottom_offset': bottom_offset,
            'left_offset': left_offset,
            'right_offset': right_offset,
            'avg_offset': avg_offset
        })

        # 生成对比可视化
        if i == 1:  # 为第二个区域生成详细可视化
            viz = crop.copy()
            draw = ImageDraw.Draw(viz)

            # 绘制OCR边界框 (红色,减去padding)
            draw.rectangle([padding, padding, ocr_width-padding, ocr_height-padding],
                          outline='red', width=2)

            # 绘制实际文字边界 (绿色)
            draw.rectangle([actual_left, actual_top, actual_right, actual_bottom],
                          outline='green', width=2)

            # 放大3倍
            zoom_factor = 3
            viz_zoomed = viz.resize((viz.width * zoom_factor, viz.height * zoom_factor),
                                   Image.LANCZOS)

            draw_zoom = ImageDraw.Draw(viz_zoomed)

            try:
                font = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 14)
            except:
                font = ImageFont.load_default()

            # 添加图例
            legend_text = [
                "红色 = OCR 边界框",
                "绿色 = 实际文字边界",
                f"偏移: ↑{top_offset:.0f}px ↓{bottom_offset:.0f}px ←{left_offset:.0f}px →{right_offset:.0f}px"
            ]
            y_pos = 10
            for line in legend_text:
                draw_zoom.text((10, y_pos), line, fill='yellow', font=font)
                y_pos += 20

            viz_zoomed.save('offset_measurement.png')
            print(f"\n  💾 对比可视化已保存: offset_measurement.png")

    # 总结
    if measurements:
        print("\n" + "="*80)
        print("【测量总结】")
        print("="*80)

        avg_top = sum(m['top_offset'] for m in measurements) / len(measurements)
        avg_bottom = sum(m['bottom_offset'] for m in measurements) / len(measurements)
        avg_left = sum(m['left_offset'] for m in measurements) / len(measurements)
        avg_right = sum(m['right_offset'] for m in measurements) / len(measurements)
        overall_avg = sum(m['avg_offset'] for m in measurements) / len(measurements)

        print(f"\n平均偏移量 (基于{len(measurements)}个高置信度区域):")
        print(f"  上边: {avg_top:+.1f}px")
        print(f"  下边: {avg_bottom:+.1f}px")
        print(f"  左边: {avg_left:+.1f}px")
        print(f"  右边: {avg_right:+.1f}px")
        print(f"  总体平均: {overall_avg:.1f}px")

        print(f"\n🔍 诊断结论:")
        if overall_avg < 3:
            print(f"  ✅ OCR 边界框精度良好 (平均偏移 {overall_avg:.1f}px)")
            print(f"     这是正常的检测误差范围")
        elif overall_avg < 5:
            print(f"  ⚠️  OCR 边界框有轻微偏移 (平均偏移 {overall_avg:.1f}px)")
            print(f"     可能原因: PaddleOCR 模型的检测精度限制")
        else:
            print(f"  ❌ OCR 边界框偏移较大 (平均偏移 {overall_avg:.1f}px)")
            print(f"     建议考虑:")
            print(f"       1. 使用更高精度的 OCR 模型")
            print(f"       2. 对边界框坐标进行后处理校准")
            print(f"       3. 调整 PaddleOCR 的检测参数")

        print(f"\n查看对比图:")
        print(f"  open offset_measurement.png")
        print(f"     红色框 = OCR 返回的边界框")
        print(f"     绿色框 = 通过颜色分析找到的实际文字边界")

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python3 measure_offset.py <image_path>")
        sys.exit(1)

    main(sys.argv[1])
