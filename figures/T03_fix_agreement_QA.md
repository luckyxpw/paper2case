本图读取 reports/T03_threat_cards.json 的 257 张真实卡片：母题支持度 1/3、2/3、3/3 分别为 14、26、217 张。堆叠颜色按实际保留集与低置信度集划分，不能用母题支持度独自判断保留。

已在 . 核对工作区并执行绘图与验证脚本，查看实际 PNG。宋体中文、Times New Roman 数字及 STIX 数学符号显示完整，无图例遮挡、文本重叠或裁切。PNG 3840×2640、约 600 DPI；SVG 保留文字、没有嵌入位图；PDF 字体全部嵌入。量化检查见 T03_fix_agreement_checks.json。旧 T03_agreement.* 保留为历史基线。

复现：${PAPERPLOTS_PYTHON} figures/T03_fix_agreement.py；核验：同一解释器运行 figures/T03_fix_agreement_verify.py --visual-reviewed。全部代码、图件和检查文件均位于本工作区 figures/。

绘图过程沿用已读取的 paper-figures、paper-plot、paper-layout 和 paper-polish 指导。流程来源署名：Kassis, T., Agarwal, V., He, Y., Patel, D., Brueckner, A. M. (2026). Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents, arXiv:2609.00065, https://doi.org/10.48550/arXiv.2609.00065 。该文为工作流参考，不是本图数据来源。
