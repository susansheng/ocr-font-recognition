#!/usr/bin/env python3
"""
Font-Classify Wrapper
简化的字体识别接口，封装 Storia-AI 的 font-classify 模型
"""

import numpy as np
from PIL import Image
import albumentations as A
import onnxruntime as ort
import huggingface_hub
import yaml
import csv
from pathlib import Path


class FontRecognizer:
    """
    字体识别器

    使用 Storia-AI 的预训练模型识别图像中的字体
    支持约 3,000 种 Google Fonts

    示例:
        recognizer = FontRecognizer()
        result = recognizer.recognize('text_image.png')
        print(f"字体: {result['font_name']}, 置信度: {result['confidence']:.2%}")
    """

    def __init__(self):
        print("🔄 Loading font-classify model...")

        # 下载模型和配置
        self.config_path = huggingface_hub.hf_hub_download(
            repo_id="storia/font-classify-onnx",
            filename="model_config.yaml"
        )
        self.model_path = huggingface_hub.hf_hub_download(
            repo_id="storia/font-classify-onnx",
            filename="model.onnx"
        )

        # 加载配置
        with open(self.config_path, 'r') as f:
            self.config = yaml.safe_load(f)

        # 加载字体映射表
        self.font_mapping = self._load_font_mapping()

        # 创建 ONNX 推理会话
        self.session = ort.InferenceSession(
            self.model_path,
            providers=['CPUExecutionProvider']  # 使用 CPU，如需 GPU 改为 CUDAExecutionProvider
        )

        # 预处理 pipeline
        from train import CutMax, ResizeWithPad
        input_size = self.config["size"]
        self.transform = A.Compose([
            A.Lambda(image=CutMax(1024)),
            A.Lambda(image=ResizeWithPad((input_size, input_size))),
            A.Normalize(
                mean=[0.485, 0.456, 0.406],
                std=[0.229, 0.224, 0.225]
            ),
        ])

        print(f"✅ Model loaded! Supports {len(self.config['classnames'])} fonts")

    def _load_font_mapping(self):
        """加载字体文件名到 Google Font 名称的映射"""
        mapping = {}
        mapping_path = Path(__file__).parent / "google_fonts_mapping.tsv"

        try:
            with open(mapping_path, 'r', encoding='utf-8') as f:
                reader = csv.reader(f, delimiter='\t')
                next(reader)  # Skip header
                for row in reader:
                    if len(row) >= 2:
                        filename, font_name = row[0], row[1]
                        mapping[filename] = font_name
        except FileNotFoundError:
            print(f"⚠️  Warning: {mapping_path} not found, using filename as font name")

        return mapping

    def recognize(self, image, top_k=5):
        """
        识别图像中的字体

        参数:
            image: PIL Image, numpy array, 或文件路径
            top_k: 返回 Top-K 候选字体（默认5个）

        返回:
            {
                'font_filename': 'Roboto-Regular.ttf',
                'font_name': 'Roboto',
                'confidence': 0.95,
                'top_k': [
                    {'font_name': 'Roboto', 'confidence': 0.95},
                    {'font_name': 'Open Sans', 'confidence': 0.03},
                    ...
                ]
            }
        """
        # 处理输入
        if isinstance(image, (str, Path)):
            image = Image.open(image)
        if isinstance(image, Image.Image):
            image = np.array(image)

        # 确保是 RGB
        if len(image.shape) == 2:  # 灰度图
            image = np.stack([image] * 3, axis=-1)
        elif image.shape[2] == 4:  # RGBA
            image = image[:, :, :3]

        # 预处理
        transformed = self.transform(image=image)["image"]
        transformed = np.transpose(transformed, (2, 0, 1))
        transformed = np.expand_dims(transformed, 0).astype(np.float32)

        # 推理
        logits = self.session.run(None, {"input": transformed})[0][0]
        probs = self._softmax(logits)

        # Top-1 结果
        top1_idx = probs.argmax()
        font_filename = self.config["classnames"][top1_idx]
        font_name = self.font_mapping.get(font_filename, font_filename)
        confidence = float(probs[top1_idx])

        # Top-K 结果
        top_k_indices = np.argsort(probs)[-top_k:][::-1]
        top_k_results = []
        for idx in top_k_indices:
            filename = self.config["classnames"][idx]
            name = self.font_mapping.get(filename, filename)
            top_k_results.append({
                'font_name': name,
                'font_filename': filename,
                'confidence': float(probs[idx])
            })

        return {
            'font_filename': font_filename,
            'font_name': font_name,
            'confidence': confidence,
            'top_k': top_k_results
        }

    def batch_recognize(self, images, top_k=5):
        """
        批量识别多个图像

        参数:
            images: 图像列表（PIL Image, numpy array, 或文件路径）
            top_k: 返回 Top-K 候选字体

        返回:
            List[dict]: 每个图像的识别结果
        """
        results = []
        for img in images:
            result = self.recognize(img, top_k=top_k)
            results.append(result)
        return results

    @staticmethod
    def _softmax(x):
        """Softmax 激活函数"""
        e_x = np.exp(x - np.max(x))
        return e_x / e_x.sum()


# 测试代码
if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='Font Recognition')
    parser.add_argument('image', type=str, help='Path to image file')
    parser.add_argument('--top-k', type=int, default=5, help='Number of top predictions')
    args = parser.parse_args()

    # 创建识别器
    recognizer = FontRecognizer()

    # 识别字体
    print(f"\n🔍 Analyzing: {args.image}")
    result = recognizer.recognize(args.image, top_k=args.top_k)

    # 打印结果
    print(f"\n🎯 Top-1 Prediction:")
    print(f"   Font: {result['font_name']}")
    print(f"   Confidence: {result['confidence']:.2%}")

    print(f"\n📊 Top-{args.top_k} Candidates:")
    for i, font in enumerate(result['top_k'], 1):
        print(f"   {i}. {font['font_name']:<30} {font['confidence']:.2%}")
