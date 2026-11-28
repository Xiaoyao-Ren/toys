"""Slot inventory + evidence. All RGB numbers are neutral preview values, not paint codes."""
from pathlib import Path
import json,csv,shutil,struct
ROOT=Path(__file__).resolve().parents[1]
def entry(slots,kind,confidence,evidence,note,grey=.55,rough=.55,metal=0,style='plain'):
 return [dict(slot=s,type=kind,type_confidence=confidence,evidence=evidence,qualification=note,
  colour_status='非核定色号',preview_rgba_linear=[grey,grey,grey,1],roughness=rough,metallic=metal,shader_style=style,
  texture_status='程序化示意纹理；不是原材质扫描；粗糙度和金属度不是实测数据') for s in slots.split()]
rows=[]
def add(*a,**k):rows.extend(entry(*a,**k))
add('plaster_ext plaster_int ceiling','抹灰与涂层','高：材料类别；具体房间涂层配方未核定','CMP35/37/41','表面有平滑与粗糙差别；不把今日修复涂层配方直接等同1926。',.72,.70,style='plaster')
add('plinth','含云母的灰色抹灰','高：类别；颜色数值未核定','CMP35/37','灰色及云母有文献；粒径和灰度仅示意。',.24,.62,style='plaster')
add('concrete_struct','钢筋混凝土基体','高：结构；逐件表面状态待核','CMP35','该槽是结构基体，不意味着所有柱梁1926均裸露混凝土；原有饰面另查。',.50,.74,style='plaster')
add('steel_frame','涂装钢窗构件','高：钢材；具体涂层待核','CMP37; G1930图50','非铝合金；双企口钢型材有文字依据，模型型材细节仍推定。',.17,.36)
add('glass','平板玻璃／抛光玻璃；走廊高窗为双层玻璃','高：类别','CMP37; G1930图53','玻璃本体无色；外幕墙与高窗构造不同。IOR和透射均为渲染参数。',.96,.055,style='glass')
add('terrazzo_light terrazzo_dark','水磨石（浅／深）','高：主楼梯黑白水磨石','G1930图54; CMP61','黑白类别有依据，骨料分布、抛光程度及数值色不作实测复原。',.65,.32,style='terrazzo')
add('floor_stonewood floor_magnesium','石木地坪 Steinholzestrich／镁氧质含木屑地坪','高：材料及教室、走廊等用途','CMP61/63','不是木地板，也不是混凝土水磨石；1926目标采用无红色颜料的中性表现。',.38,.39,style='stonewood')
add('floor_triolin','Triolin：硝化纤维素基覆于麻网的地面材料','高：连桥办公室材料；逐间边界待核','CMP61','不同于亚麻油地毡。提供独立材质，未批量覆盖旧楼板槽。',.30,.31,style='plain')
add('floor_top','未分区核定的地面占位槽','低：需逐间选择具体材料','CMP61/63','旧模型通用槽。不可把此槽作为全楼统一地面材料证据。',.43,.45)
add('roof','屋面表面占位；沥青相关构造另见文献','中：构造类型；可见面待核','CMP37','文献描述含沥青泥炭板保温，不等于确认所有外露表面。',.34,.75)
add('door cabinet cabinet_back fold_panel','门板、柜体与折叠隔断面板／涂饰中性表面','中：构件形式；基材、涂层待核','G1930图53/56/71; CMP45','不指定木种；折叠门的面板芯材、饰面及五金均未核定。',.55,.60,style='plaster')
add('wood furniture_wood','家具木材／木质板件','中：木质家具；树种及涂装未知','CMP45; G1930图69/71','不指定橡木、榉木等树种；无夸张木纹，数值仅中性预览。',.42,.48,style='wood')
add('nickel','镀镍钢管／金属表面','高：礼堂座椅；其他五金为类推','CMP45; G1930图56','不要改称镀铬；此槽被其他小五金复用时，仅为示意。',.64,.24,.85)
add('furniture_tube','钢管家具，表面处理逐件待核','中','CMP45','礼堂指定镀镍使用nickel槽；本通用槽不自动继承该证据。',.50,.30,.65)
add('rail_tube radiator','涂装金属／管状构件','中：构件类型；涂装未知','G1930图53/54; CMP39','散热器为Junkers管型示意，不以今日铸铁片式代替1926。',.18,.43)
add('textile','座椅棉织物／通用织物','高：礼堂牢固杂色棉织物；其他用途待核','CMP45','渲染纹理只表现织物粗糙度；不复原具体经纬与配色。',.55,.9,style='textile')
add('linen weave_dark weave_light curtain','织物占位槽','低至中：寝具/帘布形式，纤维及织样待核','G1930图71','linen是继承槽名，并不能证明亚麻纤维；织样非原作复制。',.63,.90,style='textile')
add('porcelain enamel rubber light_diffuser','器具表面占位（陶瓷／涂釉／弹性材料／扩散罩）','低：具体材质未核','第二轮照片比例示意','继承技术槽名，不构成材质鉴定。灯罩仅示意透光扩散。',.72,.35)
add('letter','招牌字面占位','中：形式；饰面待核','G1930外立面照片','沿用白模；不由灰值推断1926颜色。',.55,.50)
add('site_road site_walk site_grass site_path site_board tree figure','场地／树／比例人物示意','低：不是1926材质考据','第一轮场地示意','不属于室内1926核定材质；保留兼容槽名。',.60,.88)
add('section_cap','剖切补面显示材质','不适用：解释图形','本项目教学制图','深灰仅区分截面，不是历史材料或结构层次证据。',.20,.70)
for r in rows:
 if r['slot']=='terrazzo_dark':r['preview_rgba_linear']=[.07,.07,.07,1]
 if r['slot']=='weave_dark':r['preview_rgba_linear']=[.25,.25,.25,1]
slots=set()
for p in (ROOT/'models').rglob('*.glb'):
 b=p.read_bytes();n=struct.unpack_from('<I',b,12)[0];j=json.loads(b[20:20+n]);slots.update(m['name'] for m in j['materials'])
assert slots<=set(r['slot'] for r in rows),slots-set(r['slot'] for r in rows)
(ROOT/'materials/materials_1926.json').write_text(json.dumps({'policy':'全部为非核定色号；类别证据与颜色证据分开；真实材质并不等于白模预览色。','materials':rows},ensure_ascii=False,indent=2))
with (ROOT/'materials/materials_1926.csv').open('w',newline='',encoding='utf-8-sig') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
md=['# 1926 材质槽与证据','', '所有槽的数值均是 **非核定色号**。材质类别可信，不代表颜色、粗糙度、颗粒、五金表面已经实测。没有使用修复补色 RAL 8022/7039/7044/9010 冒充1926原色。','', '| 槽名 | 材料类别 | 类型可信度 | 证据 | 使用限制 |','|---|---|---|---|---|']
for r in rows:md.append('|'+ '|'.join(str(r[k]).replace('|','/') for k in ['slot','type','type_confidence','evidence','qualification'])+'|')
md+=['','## 原文定位','','- G1930：Walter Gropius，《bauhausbauten dessau》，1930年，图53（书页62）、图54（63）、图56（65）、图69（77）、图71（79）。[免费扫描](https://luc.devroye.org/Bauhaus/WalterGropius-BauhausbautenDessau-1930.pdf)。','- CMP：Bauhaus Dessau Foundation，Conservation Management Plan，2022。35/37/39/41/45/61/63指PDF页，局部页图在references。[免费原文](https://www.getty.edu/foundation/pdfs/kim/conservation_management_plan_bauhaus_dessau_2022_en.pdf)。','- [德国文物保护基金会](https://www.denkmalschutz.de/denkmal/bauhausgebaeude.html)亦确认原始地坪包括水磨石、石木与Triolin。','','## 使用方式','','Blender打开材料库blend，或在Preferences → File Paths → Asset Libraries添加materials文件夹；材质均已标为资产。也可File → Append → Material。材质名严格保留槽名。','运行 `blender --background 场景.blend --python src/apply_material_library.py -- --save 输出.blend` 按同名槽替换。此操作只替换着色，不自动判定旧floor_top应当属于哪种地面。','新走廊已明确使用floor_stonewood；floor_triolin提供独立资产，连桥旧楼板仍需依据具体房间边界分槽后应用。Blender节点程序纹理不随基础GLB完整迁移；Three.js端可读JSON的中性PBR值。']
(ROOT/'materials/1926材质证据表.md').write_text('\n'.join(md))
print('Material slots:',len(rows),'covered:',len(slots))
