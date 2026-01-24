#!/usr/bin/env python3
"""
OCR 检测精度分析脚本
分析 OCR 返回的边界框是否与实际文本位置一致
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from paddleocr import PaddleOCR
import sys

def main(image_path):
    print("="*80)
    print("🔍 OCR 检测精度分析")
    print("="*80)

    # 加载图片
    print("\n【步骤1】加载图片")
    image = Image.open(image_path)
    if image.mode != 'RGB':
        image = image.convert('RGB')
    print(f"  图片尺寸: {image.size[0]}x{image.size[1]}px")

    image_np = np.array(image)

    # 运行 OCR
    print("\n【步骤2】运行 OCR")
    ocr = PaddleOCR(lang='ch')
    results = ocr.predict(image_np)

    if results and len(results) > 0:
        result_dict = results[0]
        dt_polys = result_dict.get('dt_polys', [])
        rec_texts = result_dict.get('rec_texts', [])
        rec_scores = result_dict.get('rec_scores', [])

        print(f"  检测到 {len(dt_polys)} 个文本区域\n")

        # 分析前5个区域
        print("【步骤3】详细分析前5个文本区域")
        print("="*80)

        for i in range(min(5, len(dt_polys))):
            bbox = dt_polys[i].tolist() if hasattr(dt_polys[i], 'tolist') else dt_polys[i]
            text = rec_texts[i] if i < len(rec_texts) else "N/A"
            score = rec_scores[i] if i < len(rec_scores) else 0.0

            print(f"\n区域 {i+1}: '{text}'")
            print(f"  OCR 置信度: {score:.2%}")
            print(f"  边界框坐标 (OCR 返回):")

            for j, (x, y) in enumerate(bbox[:4]):
                print(f"    顶点{j+1}: ({x:7.2f}, {y:7.2f})")

            # 计算边界框尺寸
            xs = [p[0] for p in bbox[:4]]
            ys = [p[1] for p in bbox[:4]]
            width = max(xs) - min(xs)
            height = max(ys) - min(ys)

            print(f"  边界框尺寸: {width:.1f}px (宽) x {height:.1f}px (高)")

            # 检查是否为倾斜文本
            # 通过比较对角顶点的y坐标差异判断倾斜程度
            y_diff_top = abs(bbox[1][1] - bbox[0][1])
            y_diff_bottom = abs(bbox[2][1] - bbox[3][1])
            avg_tilt = (y_diff_top + y_diff_bottom) / 2

            if avg_tilt > 5:
                print(f"  ⚠️  检测到倾斜文本 (倾斜度: {avg_tilt:.1f}px)")
            else:
                print(f"  ✅ 文本基本水平 (倾斜度: {avg_tilt:.1f}px)")

        # 生成详细的可视化对比图
        print("\n" + "="*80)
        print("【步骤4】生成精度分析可视化")

        # 创建两个版本的可视化

        # 版本1: 只绘制OCR边界框（红色）
        viz1 = image.copy()
        draw1 = ImageDraw.Draw(viz1)

        # 版本2: 绘制OCR边界框 + 顶点标注 + 尺寸标注
        viz2 = image.copy()
        draw2 = ImageDraw.Draw(viz2)

        try:
            font_small = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 12)
            font_large = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 16)
        except:
            font_small = ImageFont.load_default()
            font_large = ImageFont.load_default()

        # 只处理前5个区域
        for i in range(min(5, len(dt_polys))):
            bbox = dt_polys[i].tolist() if hasattr(dt_polys[i], 'tolist') else dt_polys[i]
            text = rec_texts[i] if i < len(rec_texts) else "N/A"

            # 转换为整数坐标
            points = [(int(p[0]), int(p[1])) for p in bbox[:4]]

            # 版本1: 简单绘制边界框
            for j in range(4):
                start = points[j]
                end = points[(j + 1) % 4]
                draw1.line([start, end], fill='red', width=3)

            # 版本2: 详细标注
            for j in range(4):
                start = points[j]
                end = points[(j + 1) % 4]
                draw2.line([start, end], fill='red', width=3)

            # 标注顶点坐标
            for j, (x, y) in enumerate(bbox[:4]):
                # 在顶点位置绘制小圆点
                draw2.ellipse([(int(x)-3, int(y)-3), (int(x)+3, int(y)+3)], fill='yellow', outline='black')
                # 标注坐标
                coord_text = f"({x:.0f},{y:.0f})"
                draw2.text((int(x)+5, int(y)-15), coord_text, fill='yellow', font=font_small)

            # 标注文本内容和序号
            center_x = sum(p[0] for p in bbox[:4]) / 4
            center_y = sum(p[1] for p in bbox[:4]) / 4
            label = f"{i+1}. {text[:15]}"

            # 添加背景使文字更清晰
            bbox_text = draw2.textbbox((center_x, center_y), label, font=font_large)
            draw2.rectangle(bbox_text, fill='black')
            draw2.text((center_x, center_y), label, fill='white', font=font_large)

        # 保存两个版本
        output1 = 'ocr_accuracy_simple.png'
        output2 = 'ocr_accuracy_detailed.png'
        viz1.save(output1)
        viz2.save(output2)

        print(f"  ✅ 简单版本: {output1}")
        print(f"  ✅ 详细版本: {output2}")

        # 生成放大对比图（选择第二个区域）
        if len(dt_polys) > 1:
            print("\n【步骤5】生成局部放大对比")

            bbox = dt_polys[1].tolist() if hasattr(dt_polys[1], 'tolist') else dt_polys[1]
            text = rec_texts[1] if 1 < len(rec_texts) else "N/A"

            # 计算裁剪区域
            xs = [p[0] for p in bbox]
            ys = [p[1] for p in bbox]
            padding = 50
            x1 = max(0, int(min(xs)) - padding)
            y1 = max(0, int(min(ys)) - padding)
            x2 = min(image.width, int(max(xs)) + padding)
            y2 = min(image.height, int(max(ys)) + padding)

            # 裁剪并放大
            cropped = image.crop((x1, y1, x2, y2))
            zoom_factor = 3
            zoomed = cropped.resize(
                (cropped.width * zoom_factor, cropped.height * zoom_factor),
                Image.LANCZOS
            )

            draw_zoom = ImageDraw.Draw(zoomed)

            # 调整坐标到裁剪区域
            adjusted_bbox = [[(p[0]-x1)*zoom_factor, (p[1]-y1)*zoom_factor] for p in bbox]
            points_zoom = [(int(p[0]), int(p[1])) for p in adjusted_bbox]

            # 绘制边界框
            for j in range(4):
                start = points_zoom[j]
                end = points_zoom[(j + 1) % 4]
                draw_zoom.line([start, end], fill='red', width=2)

            # 标注顶点
            for j, (x, y) in enumerate(adjusted_bbox):
                draw_zoom.ellipse([(int(x)-4, int(y)-4), (int(x)+4, int(y)+4)], fill='yellow', outline='black')
                coord_text = f"V{j+1}"
                draw_zoom.text((int(x)+8, int(y)-8), coord_text, fill='yellow', font=font_large)

            # 添加标题
            title = f"区域2放大图 (3x): '{text}'"
            draw_zoom.text((10, 10), title, fill='yellow', font=font_large)

            output3 = 'ocr_accuracy_zoom.png'
            zoomed.save(output3)
            print(f"  ✅ 放大对比图: {output3}")

        # 总结
        print("\n" + "="*80)
        print("【分析总结】")
        print("="*80)

        print(f"\n已生成3个可视化文件:")
        print(f"  1. {output1} - 简单边界框视图")
        print(f"  2. {output2} - 详细标注视图（含坐标）")
        print(f"  3. {output3} - 局部放大对比（3倍）")

        print(f"\n请检查可视化图片，观察:")
        print(f"  • 红色边界框是否准确套住文字?")
        print(f"  • 是否存在统一方向的偏移（如整体向右/向下偏移）?")
        print(f"  • 放大图中边界框与文字的实际距离是多少像素?")

        print(f"\n如果边界框确实没有准确套住文字，可能原因:")
        print(f"  1. PaddleOCR 模型检测精度问题（模型本身的限制）")
        print(f"  2. 图片预处理影响了检测（但我们已确认没有缩放）")
        print(f"  3. 文字倾斜或特殊排版导致检测不准")

        print(f"\n查看可视化:")
        print(f"  open {output1}")
        print(f"  open {output2}")
        print(f"  open {output3}")

    else:
        print("❌ OCR 未返回结果")

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python3 analyze_ocr_accuracy.py <image_path>")
        sys.exit(1)

    main(sys.argv[1])
