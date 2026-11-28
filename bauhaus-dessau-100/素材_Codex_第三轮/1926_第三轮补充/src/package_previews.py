"""Compose actual renders and captions. Requires free Pillow; does not synthesize model imagery."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,html
ROOT=Path(__file__).resolve().parents[1];P=ROOT/'previews'
FONT='/System/Library/Fonts/STHeiti Medium.ttc'
def font(n):return ImageFont.truetype(FONT,n)
ink='#24312f';paper='#f5f3ee';muted='#64706b'
titles={
 '01_corridor_section':('走廊借光 · 横剖','柜墙／柜顶双层玻璃／一侧教室／外窗；尺寸与桌子为示意'),
 '02_corridor_inside':('柜墙与高窗 · 段内视角','局部截段，不代表完整走廊尽端；非核定色号'),
 '03_auditorium':('礼堂 · 舞台与连续折叠隔断','162席有文字依据；9×18排法、台阶和折叠机构为示意'),
 '04_festive_section':('礼堂—舞台—食堂 · 打开状态','隐藏屋面与近侧外皮以说明空间；不代表历史敞顶状态'),
 '05_bridge_section':('连桥 · 封闭剖切版本','两层截段逐件补面；不表达实测施工构造'),
 '06_site_overlay':('全楼叠加场地与树','同原点、无额外变换；绿化为第一轮场景示意'),
}
for name,(title,note) in titles.items():
 im=Image.open(P/f'{name}.png').convert('RGB');w,h=im.size;out=Image.new('RGB',(w,h+140),paper);out.paste(im,(0,0));d=ImageDraw.Draw(out);d.text((42,h+18),title,font=font(36),fill=ink);d.text((42,h+78),note,font=font(24),fill=muted);out.save(P/f'{name}_说明.jpg',quality=93)
out=Image.new('RGB',(1920,1460),paper);d=ImageDraw.Draw(out);d.text((50,32),'包豪斯校舍｜第三轮补充预览',font=font(42),fill=ink);d.text((50,92),'1926目标 · 实际三维模型渲染 · 中性材质，非核定色号',font=font(26),fill=muted)
for k,name in enumerate(['01_corridor_section','03_auditorium','05_bridge_section','06_site_overlay']):
 im=Image.open(P/f'{name}.png').convert('RGB').resize((920,575),Image.Resampling.LANCZOS);x=30+(k%2)*960;y=155+(k//2)*640;out.paste(im,(x,y));d.text((x+12,y+584),titles[name][0],font=font(28),fill=ink)
out.save(P/'第三轮_总览.jpg',quality=94)
frames=[]
for k in range(49):
 im=Image.open(P/'fold_frames'/f'{k:03}.png').convert('RGB').resize((720,450),Image.Resampling.LANCZOS);out=Image.new('RGB',(720,510),paper);out.paste(im,(0,0));d=ImageDraw.Draw(out);d.text((20,462),'连续折叠机构示意 · 板片相连 · 构造与尺寸未核定',font=font(20),fill=ink);frames.append(out)
frames[0].save(P/'连续折叠_机构示意.gif',save_all=True,append_images=frames[1:],duration=[650]+[83]*47+[1000],loop=0,optimize=True)
swatches=[('plaster_int','抹灰／涂层'),('steel_frame','涂装钢窗'),('glass','玻璃'),('terrazzo_light','浅色水磨石'),('terrazzo_dark','深色水磨石'),('floor_stonewood','石木地坪'),('floor_triolin','Triolin'),('wood','家具木材：树种未知'),('nickel','镀镍金属'),('textile','棉织物示意'),('concrete_struct','混凝土基体'),('plinth','含云母灰色抹灰')]
out=Image.new('RGB',(1920,1480),paper);d=ImageDraw.Draw(out);d.text((45,30),'1926材质类型｜中性预览',font=font(42),fill=ink);d.text((45,90),'42个可调用材质资产 · 以下12类作对照 · 全部为「非核定色号」',font=font(27),fill=muted)
for k,(key,label) in enumerate(swatches):
 im=Image.open(P/'material_swatches'/f'{key}.png').convert('RGB');x=20+k%4*480;y=155+k//4*425;out.paste(im,(x,y));d.text((x+10,y+363),label,font=font(25),fill=ink);d.text((x+10,y+398),key,font=font(19),fill=muted)
out.save(P/'1926材质_对照.jpg',quality=94)
cards=[]
for name,(title,note) in titles.items():cards.append(f'<figure><img src="../previews/{name}_说明.jpg" alt="{html.escape(title)}"><figcaption>{html.escape(note)}</figcaption></figure>')
page='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>包豪斯第三轮补充</title><style>body{max-width:1320px;margin:auto;padding:36px;background:#f5f3ee;color:#26342e;font:17px/1.7 system-ui}h1{font-size:34px}img,video{width:100%;height:auto;border-radius:4px}figure{margin:28px 0}figcaption{color:#64706b}a{color:#285f55}.grid{display:grid;grid-template-columns:1fr 1fr;gap:22px}@media(max-width:800px){.grid{grid-template-columns:1fr}}.note{padding:18px;background:#e9e6df}</style><h1>包豪斯校舍｜第三轮补充</h1><p>实际三维模型预览 · 1926目标 · 免费资料与工具</p><p class="note">所有材质数值都是非核定色号。尺寸、排座和折叠机械细节的推定范围已写入文件。<br>这是离线图库；全楼、独立近景与剖切模型不能重复叠加。</p><p><a href="../README_先读.md">Claude交接说明</a> · <a href="../materials/1926材质证据表.md">42槽材质证据表</a> · <a href="../reports/验收与限制.md">验收记录</a></p>'''
page+='<div class="grid">'+''.join(cards)+'</div><h2>连续折叠</h2><video controls loop muted playsinline poster="../previews/fold_frames/024.png"><source src="../previews/连续折叠_机构示意.mp4" type="video/mp4"></video><p>相邻铰链连续；单侧12片、80°收拢、轨道及五金为示意。</p><h2>材质类型</h2><img src="../previews/1926材质_对照.jpg" alt="材质对照"><p>程序纹理仅区分表面感受，不是原材料扫描。Blender资产有类型证据与颜色状态元数据。</p></html>'
(ROOT/'viewer/index.html').write_text(page)
print('Preview gallery and captions ready')
