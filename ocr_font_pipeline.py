#!/usr/bin/env python3
"""
完整的 OCR + 字体识别 Pipeline 演示

功能：
1. 使用 PaddleOCR 检测并识别文本
2. 对每个文本区域识别字体
3. 估算字体大小和颜色
4. 可视化结果
5. 导出结构化数据
"""

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import json
import sys

# 导入 PaddleOCR
from paddleocr import PaddleOCR

# 导入字体识别器
from font_recognizer import FontRecognizer


class TextLayer:
    """文本层数据结构"""
    def __init__(self, text, bbox, font_name, font_size, color, confidence_ocr, confidence_font):
        self.text = text
        self.bbox = bbox  # [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]
        self.font_name = font_name
        self.font_size = font_size
        self.color = color
        self.confidence_ocr = confidence_ocr
        self.confidence_font = confidence_font

    def to_dict(self):
        """转换为字典"""
        return {
            'text': self.text,
            'bbox': self.bbox,
            'font_name': self.font_name,
            'font_size': self.font_size,
            'color': [int(c) for c in self.color],
            'confidence_ocr': float(self.confidence_ocr),
            'confidence_font': float(self.confidence_font),
            'center': self.get_center(),
            'width': self.get_width(),
            'height': self.get_height()
        }

    def get_center(self):
        """获取中心点"""
        xs = [p[0] for p in self.bbox]
        ys = [p[1] for p in self.bbox]
        return (sum(xs) / 4, sum(ys) / 4)

    def get_width(self):
        """获取宽度"""
        xs = [p[0] for p in self.bbox]
        return max(xs) - min(xs)

    def get_height(self):
        """获取高度"""
        ys = [p[1] for p in self.bbox]
        return max(ys) - min(ys)

    def __repr__(self):
        return (f"TextLayer(text='{self.text[:20]}...', font='{self.font_name}', "
                f"size={self.font_size}pt, color={self.color})")


class OCRFontPipeline:
    """
    OCR + 字体识别 Pipeline
    """

    def __init__(self, lang='en', use_gpu=False):
        """
        初始化 Pipeline

        参数:
            lang: OCR 语言 ('ch', 'en', 'japan', 'korean', etc.)
            use_gpu: 是否使用 GPU
        """
        print("🚀 Initializing OCR + Font Recognition Pipeline...")

        # 保存配置
        self.lang = lang

        # 初始化 OCR
        print("   📝 Loading PaddleOCR...")
        self.ocr = PaddleOCR(lang=lang)

        # 初始化字体识别器
        print("   🔤 Loading Font Recognizer...")
        self.font_recognizer = FontRecognizer()

        print("✅ Pipeline ready!\n")

    def process(self, image_path, visualize=True, save_json=True):
        """
        处理图像

        参数:
            image_path: 图像路径
            visualize: 是否可视化结果
            save_json: 是否保存 JSON 结果

        返回:
            List[TextLayer]: 文本层列表
        """
        print(f"🔍 Processing: {image_path}\n")

        # 加载图像并确保是RGB格式
        image = Image.open(image_path)

        # 转换为RGB（处理RGBA、灰度等格式）
        if image.mode != 'RGB':
            image = image.convert('RGB')

        image_np = np.array(image)

        # Step 1: OCR 检测和识别
        print("📖 Step 1: OCR Detection & Recognition...")
        ocr_results = self._run_ocr(image_np)
        print(f"   ✅ Detected {len(ocr_results)} text regions\n")

        # Step 2: 对每个文本区域识别字体
        print("🔤 Step 2: Font Recognition...")
        text_layers = []

        for idx, ocr_result in enumerate(ocr_results, 1):
            print(f"   [{idx}/{len(ocr_results)}] Processing text region...")

            # 裁剪文本区域
            text_crop = self._crop_text_region(image, ocr_result['bbox'])

            # 识别字体
            font_result = self.font_recognizer.recognize(text_crop)

            # 估算属性
            font_size = self._estimate_font_size(ocr_result['bbox'])
            color = self._extract_color(image_np, ocr_result['bbox'])

            # 创建文本层
            layer = TextLayer(
                text=ocr_result['text'],
                bbox=ocr_result['bbox'],
                font_name=font_result['font_name'],
                font_size=font_size,
                color=color,
                confidence_ocr=ocr_result['confidence'],
                confidence_font=font_result['confidence']
            )

            text_layers.append(layer)

            # 打印信息
            print(f"       Text: '{layer.text}'")
            print(f"       Font: {layer.font_name} ({layer.confidence_font:.1%} confidence)")
            print(f"       Size: {layer.font_size}pt")
            print(f"       Color: RGB{tuple(layer.color)}")
            print()

        print(f"✅ Step 2 Complete: Recognized fonts for {len(text_layers)} regions\n")

        # Step 3: 可视化结果
        if visualize:
            print("🎨 Step 3: Visualizing results...")
            viz_path = self._visualize_results(image, text_layers, image_path)
            print(f"   ✅ Visualization saved: {viz_path}\n")

        # Step 4: 保存 JSON
        if save_json:
            print("💾 Step 4: Saving structured data...")
            json_path = self._save_json(text_layers, image_path)
            print(f"   ✅ JSON saved: {json_path}\n")

        return text_layers

    def _run_ocr(self, image_np):
        """运行 OCR"""
        results = self.ocr.predict(image_np)

        formatted_results = []

        # PaddleOCR 3.x 返回一个列表，第一个元素是字典
        if results and len(results) > 0:
            result_dict = results[0] if isinstance(results, list) else results

            if isinstance(result_dict, dict):
                dt_polys = result_dict.get('dt_polys', [])
                rec_texts = result_dict.get('rec_texts', [])
                rec_scores = result_dict.get('rec_scores', [])

                for bbox, text, score in zip(dt_polys, rec_texts, rec_scores):
                    # bbox 是 numpy array，需要转换为列表
                    bbox_list = bbox.tolist() if hasattr(bbox, 'tolist') else bbox

                    # 确保 bbox 是 [[x1,y1], [x2,y2], [x3,y3], [x4,y4]] 格式
                    if len(bbox_list) == 4 and len(bbox_list[0]) == 2:
                        formatted_results.append({
                            'bbox': bbox_list,
                            'text': text,
                            'confidence': float(score)
                        })

        return formatted_results

    def _crop_text_region(self, image, bbox):
        """裁剪文本区域"""
        xs = [p[0] for p in bbox]
        ys = [p[1] for p in bbox]

        x1, y1 = int(min(xs)), int(min(ys))
        x2, y2 = int(max(xs)), int(max(ys))

        # 添加 padding
        padding = 5
        x1 = max(0, x1 - padding)
        y1 = max(0, y1 - padding)
        x2 = min(image.width, x2 + padding)
        y2 = min(image.height, y2 + padding)

        return image.crop((x1, y1, x2, y2))

    def _estimate_font_size(self, bbox):
        """估算字体大小"""
        ys = [p[1] for p in bbox]
        height = max(ys) - min(ys)

        # 经验公式：字体高度 ≈ 字号 × 1.3
        font_size_pt = height / 1.3

        # 四舍五入到常见字号
        common_sizes = [8, 10, 12, 14, 16, 18, 20, 24, 28, 32, 36, 48, 60, 72]
        font_size_pt = min(common_sizes, key=lambda x: abs(x - font_size_pt))

        return int(font_size_pt)

    def _extract_color(self, image_np, bbox):
        """提取文本颜色（简化版）"""
        xs = [int(p[0]) for p in bbox]
        ys = [int(p[1]) for p in bbox]

        x1, y1 = max(0, min(xs)), max(0, min(ys))
        x2, y2 = min(image_np.shape[1], max(xs)), min(image_np.shape[0], max(ys))

        # 裁剪区域
        region = image_np[y1:y2, x1:x2]

        if region.size == 0:
            return (0, 0, 0)

        # 简单方法：取中值
        if len(region.shape) == 3:
            median_color = np.median(region.reshape(-1, region.shape[2]), axis=0)
        else:
            median_val = np.median(region)
            median_color = [median_val, median_val, median_val]

        return tuple(int(c) for c in median_color)

    def _visualize_results(self, image, text_layers, image_path):
        """可视化结果"""
        # 复制图像
        viz_image = image.copy()
        draw = ImageDraw.Draw(viz_image)

        # 绘制每个文本区域
        for idx, layer in enumerate(text_layers, 1):
            # 绘制边界框
            bbox_points = [(p[0], p[1]) for p in layer.bbox]
            draw.polygon(bbox_points, outline='red', width=3)

            # 绘制标签
            label = f"{idx}. {layer.font_name} ({layer.font_size}pt)"
            label_pos = (layer.bbox[0][0], layer.bbox[0][1] - 20)

            # 标签背景
            try:
                font = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 16)
            except:
                font = ImageFont.load_default()

            bbox_label = draw.textbbox(label_pos, label, font=font)
            draw.rectangle(bbox_label, fill='red')
            draw.text(label_pos, label, fill='white', font=font)

        # 保存
        output_path = Path(image_path).parent / f"{Path(image_path).stem}_annotated.png"
        viz_image.save(output_path)

        return str(output_path)

    def _save_json(self, text_layers, image_path):
        """保存为 JSON"""
        data = {
            'image': str(image_path),
            'num_text_regions': len(text_layers),
            'text_layers': [layer.to_dict() for layer in text_layers]
        }

        output_path = Path(image_path).parent / f"{Path(image_path).stem}_result.json"

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        return str(output_path)


# 命令行接口
if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='OCR + Font Recognition Pipeline')
    parser.add_argument('image', type=str, help='Path to input image')
    parser.add_argument('--lang', type=str, default='en', help='OCR language (en/ch/japan/korean)')
    parser.add_argument('--gpu', action='store_true', help='Use GPU for OCR')
    parser.add_argument('--no-viz', action='store_true', help='Disable visualization')
    parser.add_argument('--no-json', action='store_true', help='Disable JSON export')

    args = parser.parse_args()

    # 创建 Pipeline
    pipeline = OCRFontPipeline(lang=args.lang, use_gpu=args.gpu)

    # 处理图像
    text_layers = pipeline.process(
        args.image,
        visualize=not args.no_viz,
        save_json=not args.no_json
    )

    # 打印摘要
    print("=" * 60)
    print("📊 SUMMARY")
    print("=" * 60)
    print(f"Total text regions: {len(text_layers)}")
    print(f"\nDetected fonts:")
    fonts = {}
    for layer in text_layers:
        fonts[layer.font_name] = fonts.get(layer.font_name, 0) + 1

    for font, count in sorted(fonts.items(), key=lambda x: x[1], reverse=True):
        print(f"  • {font}: {count} region(s)")

    print("\n✅ Pipeline complete!")
