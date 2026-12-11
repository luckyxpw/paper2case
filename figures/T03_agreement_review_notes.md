# T03 图件目视与方法复核

- 首轮渲染检出数学混排使用 DejaVu Sans；通过显式 math_fontfamily=stix 修正。字体修正阶段没有改变数据，基线保存在 T03_agreement_baseline.png。
- 最终图重新载入语句簇支持口径的数据：111 张支持 1/3，63 张支持 2/3，81 张支持 3/3。旧母题整体口径图及计数保存在 T03_agreement_motif_only.png 和相应 CSV。算法口径变化已在主报告与对照 JSON 中明确，不能将两张图当作仅样式不同。
- 目视核对最终 PNG：中文、数字、数学符号均可读；图例、数值标签与柱形没有重叠；没有观察到裁切。边距、像素尺寸、DPI、SVG 文字对象和 PDF 字体嵌入由 T03_agreement_checks.json 记录。
- 最终使用宋体、Times New Roman 和 STIX，黑白灰及纹理区分。图表为离散卡片计数，不显示置信区间，也不将一致率解释为统计置信概率。
- 可复现绘图代码、数据来源哈希和绘图工作流来源见同目录的 .py、manifest 和 QA 文件。
