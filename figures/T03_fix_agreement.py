"""Plot actual T03 card counts by motif agreement; no synthetic values.

Run with a Python environment providing Matplotlib and the required fonts.
Source: reports/T03_threat_cards.json and T03_threats_audit.json.
The plotting guidance was read from the local paper-figures / paper-plot /
paper-layout / paper-polish skills; no journal-specific requirements assumed.
"""

import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.font_manager import FontProperties
from matplotlib.ft2font import FT2Font
from matplotlib.patches import Patch
from matplotlib.ticker import MaxNLocator


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--limit",type=int)
    parser.add_argument("--dry-run",action="store_true")
    parser.add_argument("--force",action="store_true")
    args=parser.parse_args()
    if args.limit is not None and args.limit<0:
        raise ValueError("limit must be nonnegative")
    root=Path(__file__).resolve().parents[1]
    assert (root/"pyproject.toml").is_file() and Path(__file__).parent.resolve()==root/"figures"
    source=root/"reports/T03_threat_cards.json"
    audit_path=root/"reports/T03_threats_audit.json"
    audit=json.loads(audit_path.read_text(encoding="utf-8"))
    if audit["incomplete_papers"] or audit["paper_count"]!=16:
        raise ValueError("The 16-document pilot is incomplete; no histogram is produced")
    exported=json.loads(source.read_text(encoding="utf-8"))
    cards=exported["accepted"]+exported["lowconf"]
    if args.limit is not None:
        cards=cards[:args.limit]
    counts=Counter(round(card["agreement"]*3) for card in cards)
    retained_ids={c["card_id"] for c in exported["accepted"]}
    kept=Counter(round(c["agreement"]*3) for c in cards if c["card_id"] in retained_ids)
    low=Counter(round(c["agreement"]*3) for c in cards if c["card_id"] not in retained_ids)
    assert all(abs(card["agreement"]*3-round(card["agreement"]*3))<1e-8 for card in cards)
    print(json.dumps({"cards":len(cards),"counts":dict(counts),"workspace":str(root)},ensure_ascii=True))
    if args.dry_run:
        return
    if not cards:
        raise ValueError("There are no cards; do not invent a distribution")
    output=root/"figures/T03_fix_agreement"
    targets=[output.with_suffix(s) for s in (".svg",".pdf",".png")]
    if not args.force and any(path.exists() for path in targets):
        raise FileExistsError("Existing output; explicit --force is needed")
    sun=font_manager.findfont("SimSun",fallback_to_default=False)
    times=font_manager.findfont("Times New Roman",fallback_to_default=False)
    labels="三轮抽取的母题支持度出现比例卡片数低置信度保留子集"
    missing=[char for char in set(labels) if not FT2Font(sun).get_char_index(ord(char))]
    if missing:
        raise ValueError("Missing Chinese glyphs: "+repr(missing))
    cn=FontProperties(fname=sun,size=11,math_fontfamily="stix")
    legend_cn=FontProperties(fname=sun,size=10,math_fontfamily="stix")
    with plt.rc_context({
        "font.family":["Times New Roman","SimSun"],
        "font.size":10.5,"mathtext.fontset":"stix","text.usetex":False,
        "axes.linewidth":.8,"axes.unicode_minus":False,
        "svg.fonttype":"none","pdf.fonttype":42,"ps.fonttype":42,
        "savefig.bbox":None,"hatch.linewidth":.6,
    }):
        fig,ax=plt.subplots(figsize=(6.4,4.4),layout="constrained")
        values=[counts.get(k,0) for k in (1,2,3)]
        bars=ax.bar([1,2,3],[kept.get(k,0) for k in (1,2,3)],width=.56,color=".55",
                    edgecolor="black",linewidth=.8,zorder=3)
        ax.bar([1,2,3],[low.get(k,0) for k in (1,2,3)],
               bottom=[kept.get(k,0) for k in (1,2,3)],width=.56,color="white",
               edgecolor="black",linewidth=.8,hatch="///",zorder=3)
        ax.set_xticks([1,2,3],["1/3","2/3","1"])
        ax.set_xlim(.4,3.6)
        ax.set_ylim(0,max(values)*1.28)
        ax.yaxis.set_major_locator(MaxNLocator(nbins=6,integer=True))
        ax.grid(axis="y",color=".88",linewidth=.5,zorder=0)
        ax.set_axisbelow(True)
        ax.spines[["top","right"]].set_visible(False)
        ax.set_xlabel("母题出现比例 "+r"$k/n$"+"（"+r"$n=3$"+"）",fontproperties=cn,labelpad=8)
        ax.set_ylabel("卡片数",fontproperties=cn,labelpad=8)
        ax.set_title("三轮抽取的母题支持度"+("（子集）" if args.limit is not None else ""),
                     fontproperties=FontProperties(fname=sun,size=13),pad=12)
        for bar,value in zip(bars,values):
            ax.annotate(str(value),(bar.get_x()+bar.get_width()/2,value),
                        xytext=(0,5),textcoords="offset points",ha="center",va="bottom")
        ax.legend(handles=[
            Patch(facecolor="white",edgecolor="black",hatch="///",label="低置信度"),
            Patch(facecolor=".55",edgecolor="black",label="保留卡片"),
        ],loc="upper right",frameon=False,prop=legend_cn)
        for target in targets:
            fig.savefig(target,dpi=600,facecolor="white")
            if target.suffix == ".svg":
                # Matplotlib path-command line endings contain insignificant blanks.
                text = target.read_text(encoding="utf-8")
                text = re.sub(r'(<path\b[^>]*?\bd=")([^"]*)(")',
                    lambda m: m[1]+"\n".join(line.rstrip() for line in m[2].split("\n"))+m[3], text)
                target.write_text(text,encoding="utf-8")
        plt.close(fig)
    with (output.parent/"T03_fix_agreement_counts.csv").open("w",encoding="utf-8",newline="") as handle:
        writer=csv.DictWriter(handle,fieldnames=["k","n","agreement","cards","accepted","lowconf"])
        writer.writeheader()
        writer.writerows({"k":k,"n":3,"agreement":k/3,"cards":counts.get(k,0),"accepted":kept.get(k,0),"lowconf":low.get(k,0)} for k in (1,2,3))
    metadata={
        "source":str(source),"source_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),
        "audit_sha256":hashlib.sha256(audit_path.read_bytes()).hexdigest(),
        "counts":dict(counts),"cards":len(cards),"subset_limit":args.limit,
        "unit":"ThreatCard by motif supporting runs / 3; stacks use actual hybrid retention",
        "uncertainty":"No error bars: observed discrete counts, not population inference",
        "size_inches":[6.4,4.4],"png_dpi":600,"matplotlib":matplotlib.__version__,
        "chinese_font":sun,"latin_font":times,"svg_text":True,"pdf_fonttype":42,
    }
    (output.parent/"T03_fix_agreement_manifest.json").write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
