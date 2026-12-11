"""Generate the editable flow and export SVG with installed draw.io Desktop.

Only the Python standard library is required. Run from any directory; outputs
stay in this checkout. --limit counts diagrams (this script owns one diagram).
"""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[2]
FONT='Microsoft YaHei, PingFang SC, Noto Sans CJK SC, sans-serif'
DARK='#263238'
LIGHT='#EDF0F2'
WHITE='#FFFFFF'


def diagram_xml():
    model=ET.Element('mxGraphModel',{'dx':'1120','dy':'1220','grid':'1','gridSize':'10',
        'page':'1','pageWidth':'1120','pageHeight':'1220','background':WHITE,'adaptiveColors':'auto'})
    root=ET.SubElement(model,'root')
    ET.SubElement(root,'mxCell',{'id':'0'})
    ET.SubElement(root,'mxCell',{'id':'1','parent':'0'})
    base=f'html=0;whiteSpace=nowrap;fontFamily={FONT};fontColor={DARK};strokeColor={DARK};fontSize=17;'
    def vertex(key,text,x,y,w,h,style='',parent='1'):
        cell=ET.SubElement(root,'mxCell',{'id':key,'value':text,'style':base+style,'vertex':'1','parent':parent})
        ET.SubElement(cell,'mxGeometry',{'x':str(x),'y':str(y),'width':str(w),'height':str(h),'as':'geometry'})
        return cell
    def labelled_vertex(key,lines,x,y,w,h,style='',parent='1',*,padding=18,font_size=17,align='left'):
        """Keep the frame as the edge target; group native label lines by weight.

        Each line is (text, bold). Empty lines reserve the same vertical space,
        so titles, paragraphs and file rows remain editable without HTML labels.
        """
        vertex(key,'',x,y,w,h,style,parent)
        line_height=round(font_size*1.2)
        top=(h-len(lines)*line_height)/2
        index=0
        while index<len(lines):
            text,bold=lines[index]
            if not text:
                index+=1
                continue
            end=index+1
            while end<len(lines) and lines[end][0] and lines[end][1]==bold:end+=1
            label=vertex(f'{key}_text_{index}','\n'.join(line for line,_ in lines[index:end]),
                padding,top+index*line_height,w-2*padding,(end-index)*line_height,
                f'shape=text;strokeColor=none;fillColor=none;spacing=0;align={align};verticalAlign=middle;'
                f'fontSize={font_size};fontStyle={int(bold)};',key)
            label.set('connectable','0')
            index=end
    vertex('title','Paper2Case：从研究想法到分析报告',20,15,1080,45,
           'shape=text;strokeColor=none;fillColor=none;fontSize=25;fontStyle=1;align=center;')
    for key,name,x in [('you','你',20),('ai','AI',570)]:
        vertex(key,name,x,85,520,1045,f'swimlane;startSize=45;fillColor={LIGHT};fontSize=23;fontStyle=1;')
    card=f'rounded=1;arcSize=8;fillColor={WHITE};align=left;verticalAlign=middle;spacing=18;'
    labelled_vertex('idea',[('1　描述研究想法',True),('',False),
        ('X → Y、样本、背景与担心的问题',False),('设计或变异不确定也可开始',False)],
        35,75,450,145,card,'you')
    labelled_vertex('suggest',[('⓪　按需提供设计建议',True),('',False),
        ('2–3 个条件性候选 · 先例与识别威胁',False),('选择设计后进入审查',False),
        ('design_options.md · design_options.json',True)],35,75,450,145,card,'ai')
    labelled_vertex('review',[('2　设计审查',True),('',False),
        ('① 确认研究描述　② 选择修正方案',False),('③ 定稿台账',False),
        ('同题先例 · 同构威胁 · 基率 · 分层判断',False),('',False),
        ('query_spec.json · retrieval.json · ledger.md',True)],35,345,450,215,card,'ai')
    labelled_vertex('stop',[('只审查 → 结束',True),('保留台账，供你修改研究设计',False)],
        85,405,350,85,f'rounded=1;arcSize=40;fillColor={WHITE};align=center;','you',align='center')
    labelled_vertex('plan',[('阶段 3 准备：AI 先给出方案',True),('④ 确认方案及数据要求',False),
        ('plan.json · data_request.md',True)],35,605,450,115,card,'ai')
    labelled_vertex('data',[('3　按清单提供数据',True),('',False),
        ('准备 CSV / DTA，核对变量与层级',False),('放入研究输出目录的 data/',False),
        ('原始数据保留不改',False)],35,755,450,145,card,'you')
    labelled_vertex('run',[('4　自动运行 Stata',True),('',False),
        ('⑤ 确认变量映射后开始运行',False),('主估计 + 诊断 → 结果回填台账',False),('',False),
        ('report.md · results/ · logs/',True)],35,850,450,170,card,'ai')
    def edge(key,source,target,label='',parent='1',*,style='',label_position=None):
        cell=ET.SubElement(root,'mxCell',{'id':key,'value':label,'edge':'1','parent':parent,
            'source':source,'target':target,'style':base+f'edgeStyle=orthogonalEdgeStyle;rounded=1;strokeWidth=2;endArrow=block;endFill=1;labelWidth=110;labelBackgroundColor={WHITE};'+style})
        geometry=ET.SubElement(cell,'mxGeometry',{'relative':'1','as':'geometry'})
        if label_position is not None:geometry.set('x',str(label_position))
    edge('e1','idea','review','设计齐全',style='sourcePortConstraint=south;targetPortConstraint=north;')
    edge('e0','idea','suggest','需要建议')
    edge('e00','suggest','review','确认⓪后','ai',label_position=-0.5)
    edge('e2','review','stop','仅审查')
    edge('e3','review','plan','继续执行','ai')
    edge('e4','plan','data','按清单准备')
    edge('e5','data','run','数据就绪')
    labelled_vertex('footer',[('输出：./paper2case_outputs/<研究名>/',False),
        ('4 个阶段 · 确认点 ⓪–⑤（⓪ 仅在需要设计建议时出现）',True),
        ('诊断通过 ≠ 识别成立',True)],20,1140,1080,80,
        'shape=text;strokeColor=none;fillColor=none;',padding=0,font_size=18,align='center')
    ids=[cell.get('id') for cell in root]
    assert len(ids)==len(set(ids))
    assert root.find("mxCell[@id='1']").get('parent')=='0'
    return ET.tostring(model,encoding='unicode')+'\n'


def native_text_svg(exported):
    """Keep presentation attributes explicit for SVG readers such as MuPDF."""
    if any(token in exported for token in ('foreignObject','<switch','Text is not SVG')):
        raise RuntimeError('SVG export must contain only native text labels')
    namespace='http://www.w3.org/2000/svg'
    ET.register_namespace('',namespace)
    svg=ET.fromstring(exported)
    presentation={'fill','font-family','font-size','font-weight','font-style','text-anchor'}
    def visit(element,inherited):
        attrs=inherited|{k:v for k,v in element.attrib.items() if k in presentation}
        if element.tag==f'{{{namespace}}}text':
            # MuPDF does not reliably inherit these from draw.io's parent <g>.
            for key,value in attrs.items():element.set(key,value)
        for child in element:visit(child,attrs)
    visit(svg,{})
    return ET.tostring(svg,encoding='unicode')+'\n'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--drawio-bin',type=Path)
    parser.add_argument('--limit',type=int)
    parser.add_argument('--dry-run',action='store_true')
    args=parser.parse_args()
    if args.limit is not None and args.limit<0:parser.error('--limit must be nonnegative')
    source=ROOT/'figures/usage_flow.drawio'
    svg=source.with_suffix('.svg')
    documentation=ROOT/'docs/figures/usage_flow.svg'
    binary=args.drawio_bin or os.environ.get('DRAWIO_BIN') or shutil.which('draw.io') or shutil.which('drawio')
    if args.dry_run or args.limit==0:
        print(f'Workspace: {ROOT}\nSource: {source}\nSVG: {svg}\nDocumentation: {documentation}');return
    if not binary:parser.error('Pass --drawio-bin for the existing draw.io Desktop executable')
    source.parent.mkdir(parents=True,exist_ok=True)
    xml=diagram_xml()
    source.write_text(xml,encoding='utf-8')
    # Repair/validation pass: ElementTree escapes labels and verifies structure.
    ET.parse(source)
    result=subprocess.run([str(Path(binary).resolve()),'--export','--format','svg','--embed-diagram','--theme','light','--embed-svg-fonts','false',
        '--border','18','--output',str(svg),str(source)],capture_output=True,text=True,encoding='utf-8',errors='replace',
        creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),timeout=90)
    if result.returncode or not svg.is_file():raise RuntimeError('draw.io Desktop export failed: '+result.stderr[-700:])
    exported=svg.read_text(encoding='utf-8')
    if 'content=' not in exported:raise RuntimeError('SVG has no embedded editable diagram')
    svg.write_text(native_text_svg(exported),encoding='utf-8')
    shutil.copyfile(svg,documentation)
    print(f'Kept source: {source}\nExported: {svg}\nCopied: {documentation}')


if __name__=='__main__':main()
