#!/usr/bin/env python3
"""
调试边界框位置问题
对比原始OCR坐标 vs 优化后坐标
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from paddleocr import PaddleOCR
import sys

def find_actual_text_bounds(crop):
    """找到实际文字边界"""
    if len(crop.shape) == 3:
        gray = np.mean(crop, axis=2)
    else:
        gray = crop

    threshold = 200
    binary = gray < threshold

    rows = np.any(binary, axis=1)
    cols = np.any(binary, axis=0)

    if not rows.any() or not cols.any():
        return None

    row_indices = np.where(rows)[0]
    col_indices = np.where(cols)[0]

    return (row_indices[0], row_indices[-1], col_indices[0], col_indices[-1])

def refine_bbox(image_np, bbox):
    """优化边界框（我的实现）"""
    xs = [int(p[0]) for p in bbox]
    ys = [int(p[1]) for p in bbox]
    x1, y1 = max(0, min(xs)), max(0, min(ys))
    x2, y2 = min(image_np.shape[1], max(xs)), min(image_np.shape[0], max(ys))

    if x2 <= x1 or y2 <= y1:
        return bbox

    crop = image_np[y1:y2, x1:x2]

    bounds = find_actual_text_bounds(crop)
    if bounds is None:
        return bbox

    actual_top, actual_bottom, actual_left, actual_right = bounds

    # 计算新坐标（相对于原图）
    padding = 3
    new_y1 = max(0, y1 + actual_top - padding)
    new_y2 = min(image_np.shape[0], y1 + actual_bottom + padding)
    new_x1 = max(0, x1 + actual_left - padding)
    new_x2 = min(image_np.shape[1], x1 + actual_right + padding)

    return [
        [float(new_x1), float(new_y1)],
        [float(new_x2), float(new_y1)],
        [float(new_x2), float(new_y2)],
        [float(new_x1), float(new_y2)]
    ]

def main(image_path):
    print("="*80)
    print("🔍 调试边界框位置修正")
    print("="*80)

    # 加载图片
    image = Image.open(image_path)
    if image.mode != 'RGB':
        image = image.convert('RGB')
    image_np = np.array(image)

    # 运行OCR
    print("\n【步骤1】运行OCR获取原始坐标")
    ocr = PaddleOCR(lang='ch', det_db_unclip_ratio=1.5)
    results = ocr.predict(image_np)

    result_dict = results[0]
    dt_polys = result_dict.get('dt_polys', [])
    rec_texts = result_dict.get('rec_texts', [])

    print(f"  检测到 {len(dt_polys)} 个文本区域\n")

    # 创建3个可视化版本
    print("【步骤2】生成3个对比版本")

    # 版本1: 原始OCR边界框 (红色)
    viz1 = image.copy()
    draw1 = ImageDraw.Draw(viz1)

    # 版本2: 优化后边界框 (绿色)
    viz2 = image.copy()
    draw2 = ImageDraw.Draw(viz2)

    # 版本3: 叠加对比 (红色=原始, 绿色=优化)
    viz3 = image.copy()
    draw3 = ImageDraw.Draw(viz3)

    try:
        font = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 14)
        font_large = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 18)
    except:
        font = ImageFont.load_default()
        font_large = ImageFont.load_default()

    # 只处理前5个文本
    position_corrections = []

    for i in range(min(5, len(dt_polys))):
        original_bbox = dt_polys[i].tolist() if hasattr(dt_polys[i], 'tolist') else dt_polys[i]
        text = rec_texts[i] if i < len(rec_texts) else ""

        # 优化边界框
        refined_bbox = refine_bbox(image_np, original_bbox)

        # 计算位置变化
        orig_x1 = min(p[0] for p in original_bbox[:4])
        orig_y1 = min(p[1] for p in original_bbox[:4])
        new_x1 = min(p[0] for p in refined_bbox[:4])
        new_y1 = min(p[1] for p in refined_bbox[:4])

        delta_x = new_x1 - orig_x1
        delta_y = new_y1 - orig_y1

        position_corrections.append({
            'text': text,
            'delta_x': delta_x,
            'delta_y': delta_y
        })

        print(f"\n区域 {i+1}: '{text[:20]}'")
        print(f"  原始位置: ({orig_x1:.1f}, {orig_y1:.1f})")
        print(f"  优化位置: ({new_x1:.1f}, {new_y1:.1f})")
        print(f"  位置修正: Δx={delta_x:+.1f}px, Δy={delta_y:+.1f}px {'✅' if abs(delta_x) > 5 or abs(delta_y) > 5 else ''}")

        # 绘制版本1: 原始框 (红色)
        points_orig = [(int(p[0]), int(p[1])) for p in original_bbox[:4]]
        for j in range(4):
            draw1.line([points_orig[j], points_orig[(j+1)%4]], fill='red', width=3)

        # 绘制版本2: 优化框 (绿色)
        points_refined = [(int(p[0]), int(p[1])) for p in refined_bbox[:4]]
        for j in range(4):
            draw2.line([points_refined[j], points_refined[(j+1)%4]], fill='lime', width=3)

        # 绘制版本3: 叠加对比
        # 红色 = 原始
        for j in range(4):
            draw3.line([points_orig[j], points_orig[(j+1)%4]], fill='red', width=2)
        # 绿色 = 优化
        for j in range(4):
            draw3.line([points_refined[j], points_refined[(j+1)%4]], fill='lime', width=3)

        # 标注修正向量
        center_x = sum(p[0] for p in original_bbox[:4]) / 4
        center_y = sum(p[1] for p in original_bbox[:4]) / 4

        if abs(delta_x) > 2 or abs(delta_y) > 2:
            # 绘制箭头显示修正方向
            arrow_text = f"→ Δx{delta_x:+.0f} Δy{delta_y:+.0f}"
            draw3.text((center_x, center_y), arrow_text, fill='yellow', font=font)

    # 添加标题
    draw1.rectangle([(10, 10), (350, 45)], fill='black')
    draw1.text((15, 15), "原始 OCR 边界框", fill='red', font=font_large)

    draw2.rectangle([(10, 10), (350, 45)], fill='black')
    draw2.text((15, 15), "优化后边界框", fill='lime', font=font_large)

    draw3.rectangle([(10, 10), (450, 45)], fill='black')
    draw3.text((15, 15), "叠加对比 (红=原始 绿=优化)", fill='yellow', font=font_large)

    # 保存
    viz1.save('debug_original.png')
    viz2.save('debug_optimized.png')
    viz3.save('debug_overlay.png')

    print("\n" + "="*80)
    print("【统计分析】")
    print("="*80)

    if position_corrections:
        avg_delta_x = sum(abs(c['delta_x']) for c in position_corrections) / len(position_corrections)
        avg_delta_y = sum(abs(c['delta_y']) for c in position_corrections) / len(position_corrections)

        print(f"\n平均位置修正量:")
        print(f"  X方向: {avg_delta_x:.1f}px")
        print(f"  Y方向: {avg_delta_y:.1f}px")

        if avg_delta_x > 5 or avg_delta_y > 5:
            print(f"\n✅ 优化有效 - 平均修正了 {max(avg_delta_x, avg_delta_y):.1f}px")
        else:
            print(f"\n⚠️  修正量较小 - 可能优化效果有限")

    print(f"\n生成的文件:")
    print(f"  1. debug_original.png  - 原始OCR边界框 (红色)")
    print(f"  2. debug_optimized.png - 优化后边界框 (绿色)")
    print(f"  3. debug_overlay.png   - 叠加对比图 ⭐")

    print(f"\n查看对比:")
    print(f"  open debug_overlay.png")
    print(f"\n如果绿色框比红色框更贴合文字，说明优化有效")
    print(f"如果绿色框还是偏移，说明需要调整优化算法")

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python3 debug_bbox_position.py <image_path>")
        sys.exit(1)

    main(sys.argv[1])
