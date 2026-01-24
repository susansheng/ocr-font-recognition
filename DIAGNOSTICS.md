# 诊断工具说明

本目录包含用于调试和分析OCR边界框准确性的诊断工具。

## 工具列表

### 1. 尺寸验证工具
**文件**: `size_verification.py`

验证图片在整个OCR流程中是否被缩放。

```bash
python3 size_verification.py <image_path>
```

**输出**:
- 追踪图片尺寸: PIL加载 → RGB转换 → NumPy数组 → OCR输入 → 输出
- 验证坐标是否在图片范围内
- 生成带边框标注的验证图

---

### 2. OCR精度分析
**文件**: `analyze_ocr_accuracy.py`

分析OCR返回的边界框与实际文字的对齐情况。

```bash
python3 analyze_ocr_accuracy.py <image_path>
```

**输出**:
- `ocr_accuracy_simple.png` - 简单边界框视图
- `ocr_accuracy_detailed.png` - 详细标注视图（含坐标）
- `ocr_accuracy_zoom.png` - 局部放大对比（3倍）

---

### 3. 偏移测量工具
**文件**: `measure_offset.py`

通过颜色分析测量OCR边界框与实际文字的像素偏移。

```bash
python3 measure_offset.py <image_path>
```

**输出**:
- 测量前5个高置信度文本区域的偏移量
- 统计平均偏移（上/下/左/右）
- 生成对比可视化（红框=OCR，绿框=实际文字）
- 诊断结论和建议

---

### 4. 边界框绘制方法对比
**文件**: `poc_bbox_verification.py`

对比4种不同的边界框绘制方法，找出最精确的实现。

```bash
python3 poc_bbox_verification.py <image_path>
```

**测试方法**:
- Method A: `int()` + `draw.line()`
- Method B: `round()` + `draw.line()`
- Method C: `draw.rectangle()` (AABB)
- Method D: `draw.polygon()` (推荐)

**输出**:
- 4个单独的可视化图
- `comparison_grid.png` - 2x2对比网格
- `detail_zoom.png` - 局部放大对比

---

### 5. OCR参数测试
**文件**: `test_unclip_ratios.py`

测试不同的 `text_det_unclip_ratio` 参数值对边界框大小的影响。

```bash
python3 test_unclip_ratios.py
```

**测试值**: 2.0 (默认), 1.5, 1.3, 1.0, 0.8

**输出**: 每个参数值生成一张可视化图，方便对比选择最佳配置。

---

### 6. 位置修正调试
**文件**: `debug_bbox_position.py`

调试边界框位置修正算法，对比优化前后的效果。

```bash
python3 debug_bbox_position.py <image_path>
```

**输出**:
- `debug_original.png` - 原始OCR边界框（红色）
- `debug_optimized.png` - 优化后边界框（绿色）
- `debug_overlay.png` - 叠加对比图（红+绿）
- 统计每个区域的位置修正量（Δx, Δy）

---

## 诊断流程建议

如果遇到边界框偏移问题，建议按以下顺序诊断：

1. **验证图片尺寸** (`size_verification.py`)
   - 确认图片没有被意外缩放

2. **分析OCR精度** (`analyze_ocr_accuracy.py`)
   - 查看OCR检测的准确性
   - 观察偏移的视觉表现

3. **测量偏移量** (`measure_offset.py`)
   - 量化偏移的具体像素值
   - 确定是否为OCR模型本身的限制

4. **测试OCR参数** (`test_unclip_ratios.py`)
   - 找出最优的 `text_det_unclip_ratio` 值
   - 减小边界框尺寸，使其更贴合文字

5. **验证绘制方法** (`poc_bbox_verification.py`)
   - 确保绘制方法没有引入额外误差

---

## 已知问题

### OCR边界框位置偏移

**现象**: PaddleOCR返回的边界框与实际文字存在位置偏移（平均17.2px）

**原因**: OCR检测模型的固有限制，无法通过参数完全解决

**当前优化**:
- 使用 `text_det_unclip_ratio=1.0` 减小边界框尺寸
- 边界框大小改善，但xy位置偏移依然存在

**解决方案**:
1. 接受当前精度（适用于大多数场景）
2. 升级到更高精度的OCR模型（如商业API）
3. 使用手动标注（仅适用于固定布局）

---

## 参考文档

- [PaddleOCR文档](https://github.com/PaddlePaddle/PaddleOCR)
- [text_det_unclip_ratio参数说明](https://github.com/PaddlePaddle/PaddleOCR/blob/release/2.7/doc/doc_ch/inference_args.md)
