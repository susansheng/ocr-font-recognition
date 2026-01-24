#!/usr/bin/env python3
"""
图片尺寸追踪诊断脚本
验证整个OCR流程中图片是否被缩放
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from paddleocr import PaddleOCR
import sys

def main(image_path):
    print("="*80)
    print("🔍 图片尺寸追踪诊断")
    print("="*80)

    # ===== 步骤1: 加载原始图片 =====
    print("\n【步骤1】加载原始图片")
    image = Image.open(image_path)
    print(f"  PIL Image.open() 返回:")
    print(f"    - image.size: {image.size} (宽x高)")
    print(f"    - image.mode: {image.mode}")
    print(f"    - image.width: {image.width}px")
    print(f"    - image.height: {image.height}px")

    # ===== 步骤2: 转换为RGB =====
    print("\n【步骤2】转换为RGB模式")
    if image.mode != 'RGB':
        image_rgb = image.convert('RGB')
        print(f"  转换前: {image.mode}")
        print(f"  转换后: {image_rgb.mode}")
        print(f"  尺寸变化: {image.size} → {image_rgb.size}")
        if image.size != image_rgb.size:
            print(f"  ⚠️  警告：RGB转换改变了尺寸！")
        image = image_rgb
    else:
        print(f"  已经是RGB模式，无需转换")
        print(f"  尺寸: {image.size}")

    # ===== 步骤3: 转换为NumPy数组 =====
    print("\n【步骤3】转换为NumPy数组（OCR输入）")
    image_np = np.array(image)
    print(f"  np.array(image) 返回:")
    print(f"    - shape: {image_np.shape} (高x宽x通道)")
    print(f"    - dtype: {image_np.dtype}")
    print(f"    - 高度: {image_np.shape[0]}px")
    print(f"    - 宽度: {image_np.shape[1]}px")

    # 验证PIL和NumPy的尺寸一致性
    print(f"\n  验证尺寸一致性:")
    print(f"    PIL width ({image.width}) == NumPy width ({image_np.shape[1]}): {image.width == image_np.shape[1]}")
    print(f"    PIL height ({image.height}) == NumPy height ({image_np.shape[0]}): {image.height == image_np.shape[0]}")

    if image.width != image_np.shape[1] or image.height != image_np.shape[0]:
        print(f"  ❌ 错误：PIL和NumPy尺寸不一致！")
        return
    else:
        print(f"  ✅ PIL和NumPy尺寸一致")

    # ===== 步骤4: 运行OCR =====
    print("\n【步骤4】运行PaddleOCR")
    print(f"  输入到OCR的数组尺寸: {image_np.shape}")
    ocr = PaddleOCR(lang='ch')
    results = ocr.predict(image_np)

    # ===== 步骤5: 检查OCR返回的坐标范围 =====
    print("\n【步骤5】检查OCR返回的坐标")
    if results and len(results) > 0:
        result_dict = results[0]
        if isinstance(result_dict, dict):
            dt_polys = result_dict.get('dt_polys', [])
            rec_texts = result_dict.get('rec_texts', [])

            print(f"  检测到 {len(dt_polys)} 个文本区域")

            # 分析前3个区域的坐标范围
            print(f"\n  前3个文本区域的坐标范围:")
            for i in range(min(3, len(dt_polys))):
                bbox = dt_polys[i].tolist() if hasattr(dt_polys[i], 'tolist') else dt_polys[i]
                text = rec_texts[i] if i < len(rec_texts) else "N/A"

                xs = [p[0] for p in bbox[:4]]
                ys = [p[1] for p in bbox[:4]]

                print(f"\n  区域 {i+1}: '{text}'")
                print(f"    X坐标范围: {min(xs):.1f} ~ {max(xs):.1f}")
                print(f"    Y坐标范围: {min(ys):.1f} ~ {max(ys):.1f}")
                print(f"    坐标是否在图片范围内:")
                print(f"      X: {min(xs) >= 0 and max(xs) <= image.width} (0 ~ {image.width})")
                print(f"      Y: {min(ys) >= 0 and max(ys) <= image.height} (0 ~ {image.height})")

                # 检查是否超出边界
                if max(xs) > image.width or max(ys) > image.height:
                    print(f"    ⚠️  警告：坐标超出图片范围！")
                    print(f"       图片尺寸: {image.width}x{image.height}")
                    print(f"       坐标最大值: {max(xs):.1f}x{max(ys):.1f}")

            # 统计所有坐标的范围
            print(f"\n  所有文本区域的坐标统计:")
            all_xs = []
            all_ys = []
            for bbox in dt_polys:
                bbox_list = bbox.tolist() if hasattr(bbox, 'tolist') else bbox
                all_xs.extend([p[0] for p in bbox_list[:4]])
                all_ys.extend([p[1] for p in bbox_list[:4]])

            print(f"    X坐标: {min(all_xs):.1f} ~ {max(all_xs):.1f}")
            print(f"    Y坐标: {min(all_ys):.1f} ~ {max(all_ys):.1f}")
            print(f"    图片尺寸: 0 ~ {image.width} (宽), 0 ~ {image.height} (高)")

            # 检查是否所有坐标都在范围内
            if max(all_xs) <= image.width and max(all_ys) <= image.height:
                print(f"    ✅ 所有坐标都在图片范围内")
            else:
                print(f"    ❌ 有坐标超出图片范围！")
                print(f"       可能原因：OCR内部对图片进行了缩放")

    # ===== 步骤6: 绘制验证图 =====
    print("\n【步骤6】生成验证图")
    viz_image = image.copy()
    print(f"  viz_image.size: {viz_image.size}")

    draw = ImageDraw.Draw(viz_image)

    # 绘制边界线，确认尺寸
    draw.line([(0, 0), (image.width-1, 0)], fill='yellow', width=2)  # 顶边
    draw.line([(0, image.height-1), (image.width-1, image.height-1)], fill='yellow', width=2)  # 底边
    draw.line([(0, 0), (0, image.height-1)], fill='yellow', width=2)  # 左边
    draw.line([(image.width-1, 0), (image.width-1, image.height-1)], fill='yellow', width=2)  # 右边

    # 添加尺寸标注
    try:
        font = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 20)
    except:
        font = ImageFont.load_default()

    draw.text((10, 10), f"Width: {image.width}px", fill='yellow', font=font)
    draw.text((10, 35), f"Height: {image.height}px", fill='yellow', font=font)

    # 绘制第一个文本框
    if results and len(results) > 0:
        result_dict = results[0]
        if isinstance(result_dict, dict):
            dt_polys = result_dict.get('dt_polys', [])
            if len(dt_polys) > 1:
                bbox = dt_polys[1].tolist() if hasattr(dt_polys[1], 'tolist') else dt_polys[1]
                points = [(int(p[0]), int(p[1])) for p in bbox[:4]]

                # 绘制红框
                for i in range(4):
                    start = points[i]
                    end = points[(i + 1) % 4]
                    draw.line([start, end], fill='red', width=3)

                # 标注坐标
                for i, (x, y) in enumerate(bbox[:4]):
                    draw.text((x+5, y), f"({x:.0f},{y:.0f})", fill='red', font=font)

    output_path = 'size_verification.png'
    viz_image.save(output_path)
    print(f"  ✅ 验证图保存: {output_path}")
    print(f"  保存的图片尺寸: {viz_image.size}")

    # ===== 步骤7: 验证保存的图片 =====
    print("\n【步骤7】验证保存的图片")
    saved_image = Image.open(output_path)
    print(f"  重新读取保存的图片:")
    print(f"    size: {saved_image.size}")
    print(f"    与原图尺寸一致: {saved_image.size == image.size}")

    # ===== 总结 =====
    print("\n" + "="*80)
    print("📊 诊断总结")
    print("="*80)
    print(f"\n原始图片尺寸: {image.width}x{image.height}px")
    print(f"OCR输入尺寸: {image_np.shape[1]}x{image_np.shape[0]}px")
    print(f"保存图片尺寸: {saved_image.size[0]}x{saved_image.size[1]}px")

    if image.width == image_np.shape[1] == saved_image.size[0] and \
       image.height == image_np.shape[0] == saved_image.size[1]:
        print(f"\n✅ 结论：图片尺寸在整个流程中保持一致，没有被缩放")
    else:
        print(f"\n❌ 结论：图片尺寸在流程中发生了变化！")

    print(f"\n查看验证图: open {output_path}")

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python3 size_verification.py <image_path>")
        sys.exit(1)

    main(sys.argv[1])
