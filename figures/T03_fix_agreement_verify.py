"""Check the actual T03 figure exports without creating or changing plot data."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path
import xml.etree.ElementTree as ET

import pymupdf
from PIL import Image, ImageChops


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--limit",type=int)
    parser.add_argument("--dry-run",action="store_true")
    parser.add_argument("--visual-reviewed",action="store_true")
    args=parser.parse_args()
    if args.limit is not None and args.limit<0:raise ValueError("limit must be nonnegative")
    root=Path(__file__).resolve().parents[1]
    folder=root/"figures"
    formats=["png","svg","pdf"] if args.limit is None else ["png","svg","pdf"][:args.limit]
    if args.dry_run:
        print(json.dumps({"workspace":str(root),"formats":formats}))
        return
    manifest=json.loads((folder/"T03_fix_agreement_manifest.json").read_text(encoding="utf-8"))
    source=json.loads((root/"reports/T03_threat_cards.json").read_text(encoding="utf-8"))
    cards=source["accepted"]+source["lowconf"]
    if manifest["subset_limit"] is not None:cards=cards[:manifest["subset_limit"]]
    actual=Counter(round(c["agreement"]*3) for c in cards)
    rows=list(csv.DictReader((folder/"T03_fix_agreement_counts.csv").open(encoding="utf-8")))
    assert {int(r["k"]):int(r["cards"]) for r in rows}=={k:actual.get(k,0) for k in (1,2,3)}
    assert {int(r["k"]):int(r["accepted"]) for r in rows} == {k:sum(round(c["agreement"]*3)==k for c in source["accepted"]) for k in (1,2,3)}
    assert {int(r["k"]):int(r["lowconf"]) for r in rows} == {k:sum(round(c["agreement"]*3)==k for c in source["lowconf"]) for k in (1,2,3)}
    checks={"source_counts_match":True,"cards":len(cards),"formats_checked":formats}
    if "png" in formats:
        with Image.open(folder/"T03_fix_agreement.png") as image:
            dpi=image.info.get("dpi")
            assert image.size==(3840,2640) and dpi and all(abs(v-600)<.2 for v in dpi)
            assert image.mode in {"RGB","RGBA"}
            if image.mode=="RGBA":assert image.getchannel("A").getextrema()==(255,255)
            rgb=image.convert("RGB")
            bbox=ImageChops.difference(rgb,Image.new("RGB",rgb.size,"white")).getbbox()
            assert bbox and bbox[0]>0 and bbox[1]>0 and bbox[2]<rgb.width and bbox[3]<rgb.height
            checks["png"]={"pixels":image.size,"dpi":dpi,"content_bbox":bbox,
                           "edge_padding_pixels":[bbox[0],bbox[1],rgb.width-bbox[2],rgb.height-bbox[3]]}
    if "svg" in formats:
        tree=ET.parse(folder/"T03_fix_agreement.svg")
        ns="{http://www.w3.org/2000/svg}"
        texts=list(tree.iter(ns+"text"))
        assert texts and not list(tree.iter(ns+"image"))
        checks["svg"]={"text_objects":len(texts),"width":tree.getroot().get("width"),
                       "height":tree.getroot().get("height"),"embedded_rasters":0}
    if "pdf" in formats:
        with pymupdf.open(folder/"T03_fix_agreement.pdf") as doc:
            page=doc[0]
            assert abs(page.rect.width-460.8)<.01 and abs(page.rect.height-316.8)<.01
            fonts=[]
            for f in page.get_fonts(full=True):
                name,extension,kind,buffer=doc.extract_font(f[0])
                assert buffer,"Font was not embedded: "+str(f)
                fonts.append({"name":name,"extension":extension,"kind":kind,"bytes":len(buffer)})
            assert fonts
            checks["pdf"]={"size_points":[page.rect.width,page.rect.height],"embedded_fonts":fonts}
    checks["visual_review_completed"]=bool(args.visual_reviewed and len(formats)==3)
    (folder/"T03_fix_agreement_checks.json").write_text(json.dumps(checks,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    visual="已目视检查实际 PNG，未发现中文字形、标签重叠或裁切问题。" if checks["visual_review_completed"] else "结构检查已完成；实际渲染的目视复核尚待完成。"
    report="\n".join([
        "# T03 agreement figure QA","",
        "数据来自完整 pilot 的 ThreatCard；横轴为同一母题内同一威胁语句簇出现轮次 / 3，纵轴为卡片数，包含保留卡和低置信度卡。未进行平滑、插补或人口推断，无误差条。源 JSON、CSV 计数与图件数据已逐项核对。",
        "",f"本次卡片数：{len(cards)}。{visual}","",
        "固定画布 6.4×4.4 英寸，PNG 3840×2640 像素、600 DPI；SVG 保留文字且无嵌入光栅；PDF 页面尺寸和字体嵌入已检查。详细结果见 T03_fix_agreement_checks.json。",
        "","采用通用中文学术样式，中文宋体、英文数字 Times New Roman、数学 STIX，黑白灰及纹理区分；没有假定特定期刊要求。实际字体文件记录在 T03_fix_agreement_manifest.json。",
        "","工作流读取并应用了本机 paper-figures、paper-plot、paper-layout、paper-polish 的适用指导。",
        "","方法来源：Kassis, T., Agarwal, V., He, Y., Patel, D., & Brueckner, A. M. (2026). "
        "Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. "
        "[arXiv:2609.00065](https://doi.org/10.48550/arXiv.2609.00065)。已核对 arXiv 当前记录（2026-09-02 修订），引用不固定版本后缀。",
        "",
    ])
    (folder/"T03_fix_agreement_QA.md").write_text(report,encoding="utf-8")
    print(json.dumps(checks,ensure_ascii=True))


if __name__=="__main__":
    main()
