#!/usr/bin/env python3
"""
POC: OCR边界框绘制方法验证脚本
对比4种绘制方法的实际效果和精度
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from paddleocr import PaddleOCR
import json
import sys
import os
from datetime import datetime

# ==================== 工具函数 ====================

def calculate_precision_loss(original_bbox, converted_bbox):
    """计算精度损失"""
    errors = []
    for orig, conv in zip(original_bbox, converted_bbox):
        error = np.sqrt((orig[0] - conv[0])**2 + (orig[1] - conv[1])**2)
        errors.append(error)

    return {
        'max_error': max(errors),
        'avg_error': sum(errors) / len(errors),
        'vertex_errors': errors
    }

def parse_ocr_results(results):
    """解析PaddleOCR结果"""
    ocr_results = []

    if results and len(results) > 0:
        result_dict = results[0]
        if isinstance(result_dict, dict):
            dt_polys = result_dict.get('dt_polys', [])
            rec_texts = result_dict.get('rec_texts', [])
            rec_scores = result_dict.get('rec_scores', [])

            for bbox, text, score in zip(dt_polys, rec_texts, rec_scores):
                bbox_list = bbox.tolist() if hasattr(bbox, 'tolist') else bbox
                if len(bbox_list) >= 4:
                    ocr_results.append({
                        'bbox': bbox_list[:4],
                        'text': text,
                        'confidence': float(score)
                    })

    return ocr_results

# ==================== 四种绘制方法 ====================

class MethodA_IntTruncation:
    """方法A: int()截断 + draw.line() - 当前方法"""
    name = "Method A: int() + line"
    color = 'red'

    def draw(self, draw, bbox, width=3):
        points = [(int(p[0]), int(p[1])) for p in bbox]
        for i in range(4):
            start = points[i]
            end = points[(i + 1) % 4]
            draw.line([start, end], fill=self.color, width=width)

    def get_converted_coords(self, bbox):
        return [(int(p[0]), int(p[1])) for p in bbox]

class MethodB_Rounding:
    """方法B: round()四舍五入 + draw.line()"""
    name = "Method B: round() + line"
    color = 'green'

    def draw(self, draw, bbox, width=3):
        points = [(round(p[0]), round(p[1])) for p in bbox]
        for i in range(4):
            start = points[i]
            end = points[(i + 1) % 4]
            draw.line([start, end], fill=self.color, width=width)

    def get_converted_coords(self, bbox):
        return [(round(p[0]), round(p[1])) for p in bbox]

class MethodC_Rectangle:
    """方法C: draw.rectangle() - 轴对齐边界框"""
    name = "Method C: rectangle (AABB)"
    color = 'blue'

    def draw(self, draw, bbox, width=3):
        xs = [p[0] for p in bbox]
        ys = [p[1] for p in bbox]
        x1, y1 = int(min(xs)), int(min(ys))
        x2, y2 = int(max(xs)), int(max(ys))
        draw.rectangle([(x1, y1), (x2, y2)], outline=self.color, width=width)

    def get_converted_coords(self, bbox):
        xs = [p[0] for p in bbox]
        ys = [p[1] for p in bbox]
        x1, y1 = int(min(xs)), int(min(ys))
        x2, y2 = int(max(xs)), int(max(ys))
        return [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]

class MethodD_Polygon:
    """方法D: draw.polygon() - 推荐方法"""
    name = "Method D: polygon (推荐)"
    color = 'purple'

    def draw(self, draw, bbox, width=3):
        points = [(round(p[0]), round(p[1])) for p in bbox]
        draw.polygon(points, outline=self.color, width=width)

    def get_converted_coords(self, bbox):
        return [(round(p[0]), round(p[1])) for p in bbox]

# ==================== 可视化生成 ====================

def generate_individual_viz(image, ocr_results, method, output_path):
    """生成单个方法的可视化"""
    viz = image.copy()
    draw = ImageDraw.Draw(viz)

    try:
        font = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 14)
        title_font = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 20)
    except:
        font = ImageFont.load_default()
        title_font = ImageFont.load_default()

    # 绘制标题
    draw.text((10, 10), method.name, fill=method.color, font=title_font)

    # 绘制所有边界框
    for idx, result in enumerate(ocr_results[:10]):  # 只显示前10个
        method.draw(draw, result['bbox'])

        # 标注序号
        center_x = sum(p[0] for p in result['bbox']) / 4
        center_y = sum(p[1] for p in result['bbox']) / 4
        draw.text((center_x-10, center_y-10), str(idx+1), fill=method.color, font=font)

    viz.save(output_path)
    print(f"   ✅ {output_path}")

def generate_comparison_grid(image, ocr_results, methods, output_path):
    """生成2x2对比网格"""
    # 创建2x2网格
    gap = 20
    grid_width = image.width * 2 + gap * 3
    grid_height = image.height * 2 + gap * 3
    grid_image = Image.new('RGB', (grid_width, grid_height), 'white')

    positions = [
        (gap, gap),
        (image.width + gap * 2, gap),
        (gap, image.height + gap * 2),
        (image.width + gap * 2, image.height + gap * 2)
    ]

    for method, pos in zip(methods, positions):
        method_viz = image.copy()
        draw = ImageDraw.Draw(method_viz)

        try:
            title_font = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 16)
        except:
            title_font = ImageFont.load_default()

        # 绘制标题
        draw.rectangle([(0, 0), (image.width, 30)], fill='black')
        draw.text((10, 5), method.name, fill=method.color, font=title_font)

        # 绘制边界框
        for result in ocr_results[:10]:
            method.draw(draw, result['bbox'])

        grid_image.paste(method_viz, pos)

    grid_image.save(output_path)
    print(f"   ✅ {output_path}")

def generate_detail_zoom(image, ocr_results, methods, output_path, zoom_factor=3):
    """生成局部放大对比图"""
    if not ocr_results:
        return

    # 选择第二个文本区域（通常是主标题）
    bbox = ocr_results[min(1, len(ocr_results)-1)]['bbox']

    # 计算裁剪区域
    xs = [p[0] for p in bbox]
    ys = [p[1] for p in bbox]
    padding = 30
    x1 = max(0, int(min(xs)) - padding)
    y1 = max(0, int(min(ys)) - padding)
    x2 = min(image.width, int(max(xs)) + padding)
    y2 = min(image.height, int(max(ys)) + padding)

    # 裁剪并放大
    cropped = image.crop((x1, y1, x2, y2))
    zoomed = cropped.resize(
        (cropped.width * zoom_factor, cropped.height * zoom_factor),
        Image.LANCZOS
    )

    draw = ImageDraw.Draw(zoomed)

    try:
        font = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 14)
    except:
        font = ImageFont.load_default()

    # 调整坐标
    adjusted_bbox = [[(p[0]-x1)*zoom_factor, (p[1]-y1)*zoom_factor] for p in bbox]

    # 叠加绘制所有方法
    for method in methods:
        method.draw(draw, adjusted_bbox, width=2)

    # 添加图例
    legend_y = 10
    for method in methods:
        draw.text((10, legend_y), f"{method.name} ({method.color})",
                 fill=method.color, font=font)
        legend_y += 22

    zoomed.save(output_path)
    print(f"   ✅ {output_path}")

# ==================== 分析和报告 ====================

def analyze_methods(ocr_results, methods):
    """分析所有方法的精度"""
    analysis = []

    for result in ocr_results[:5]:  # 分析前5个
        text = result['text']
        bbox = result['bbox']

        method_analysis = []
        for method in methods:
            converted = method.get_converted_coords(bbox)
            loss = calculate_precision_loss(bbox, converted)
            method_analysis.append({
                'method': method.name,
                'loss': loss
            })

        analysis.append({
            'text': text,
            'methods': method_analysis
        })

    return analysis

def print_summary(analysis, methods):
    """打印摘要"""
    print("\n" + "="*80)
    print("📊 精度分析摘要")
    print("="*80)

    # 计算每种方法的平均误差
    method_errors = {method.name: [] for method in methods}

    for item in analysis:
        for method_data in item['methods']:
            method_errors[method_data['method']].append(method_data['loss']['avg_error'])

    print("\n平均精度损失（像素）:")
    for method in methods:
        errors = method_errors[method.name]
        avg = sum(errors) / len(errors) if errors else 0
        max_val = max(errors) if errors else 0
        print(f"  {method.name:30} 平均: {avg:.3f}px  最大: {max_val:.3f}px")

    # 推荐
    best_method = min(methods, key=lambda m: sum(method_errors[m.name])/len(method_errors[m.name]) if method_errors[m.name] else float('inf'))

    print(f"\n🏆 推荐方法: {best_method.name}")
    print(f"\n理由:")
    print(f"  ✅ 精度损失最小")
    if 'polygon' in best_method.name.lower():
        print(f"  ✅ 支持倾斜文本")
        print(f"  ✅ PIL 官方推荐")

# ==================== 主函数 ====================

def main(image_path):
    output_dir = 'poc_output'
    os.makedirs(output_dir, exist_ok=True)

    print("="*80)
    print("🔬 POC: OCR边界框绘制方法验证")
    print("="*80)

    # Step 1: 加载图片和运行OCR
    print("\n📖 Step 1: 运行OCR...")
    image = Image.open(image_path).convert('RGB')
    print(f"   图片尺寸: {image.size[0]}x{image.size[1]} 像素")

    ocr = PaddleOCR(lang='ch')
    results = ocr.predict(np.array(image))

    ocr_results = parse_ocr_results(results)
    print(f"   ✅ 检测到 {len(ocr_results)} 个文本区域")

    # Step 2: 初始化方法
    print("\n🎨 Step 2: 初始化4种绘制方法...")
    methods = [
        MethodA_IntTruncation(),
        MethodB_Rounding(),
        MethodC_Rectangle(),
        MethodD_Polygon()
    ]
    for method in methods:
        print(f"   • {method.name} ({method.color})")

    # Step 3: 分析
    print("\n📊 Step 3: 执行精度分析...")
    analysis = analyze_methods(ocr_results, methods)

    # Step 4: 生成可视化
    print("\n🖼️  Step 4: 生成可视化图片...")

    for method in methods:
        filename = method.name.split(':')[0].replace(' ', '_').lower() + '.png'
        output_path = os.path.join(output_dir, filename)
        generate_individual_viz(image, ocr_results, method, output_path)

    grid_path = os.path.join(output_dir, 'comparison_grid.png')
    generate_comparison_grid(image, ocr_results, methods, grid_path)

    zoom_path = os.path.join(output_dir, 'detail_zoom.png')
    generate_detail_zoom(image, ocr_results, methods, zoom_path)

    # Step 5: 打印摘要
    print_summary(analysis, methods)

    print("\n✅ POC验证完成!")
    print(f"   结果保存在: {output_dir}/")
    print(f"\n查看对比图:")
    print(f"   open {grid_path}")
    print(f"   open {zoom_path}")

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python3 poc_bbox_verification.py <image_path>")
        sys.exit(1)

    main(sys.argv[1])
