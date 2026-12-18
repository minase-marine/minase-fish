"""data/ の内容から、個別ページ・一覧・sitemap.xml を作り直す"""
import re,glob,json,os,sys,html,subprocess
from PIL import Image,ImageDraw,ImageFont,ImageOps
BASE='https://minase-marine.github.io/minase-fish/'
SEASONS='春夏秋冬'

def read(path):
    head,rest=open(path,encoding='utf-8-sig').read().replace('\r','').split('[解説]')
    text,data=rest.split('[データ]')
    f=dict((k.strip(),v.strip()) for k,v in (l.replace('：',':',1).split(':',1) if ':' not in l else l.split(':',1) for l in head.split('\n') if l.strip()))
    f['text']=[l.strip() for l in text.split('\n') if l.strip()]
    f['data']=[re.split(r'[:：]\s*',l.strip(),maxsplit=1) for l in data.split('\n') if l.strip()]
    f['slug']=os.path.basename(path)[:-4]
    return f

def add_photos():
    for src in sorted(glob.glob('photos-new/*')):
        md=subprocess.run(['mdls',src],capture_output=True,text=True).stdout
        if 'GPS' in md: sys.exit(f'{src} にGPS情報が含まれています。位置情報を削除してから再度お試しください。')
        m=re.fullmatch(r'([a-z0-9-]+)-(\d+)\.(jpe?g|png)',os.path.basename(src),re.I)
        if not m: sys.exit(f'写真ファイル名の形式が正しくありません: {os.path.basename(src)}（例: scomber-1.jpg のように「英数字-番号.jpg」にしてください）')
        im=ImageOps.exif_transpose(Image.open(src)).convert('RGB'); im.thumbnail((640,640))
        fonts=glob.glob('/usr/share/fonts/**/*CJK*.ttc',recursive=True)+glob.glob('/System/Library/Fonts/Hiragino*.ttc')+glob.glob('/System/Library/Fonts/Supplemental/*Gothic*')
        if not fonts: sys.exit('日本語フォントがありません（GitHub Actionsで実行してください）')
        d=ImageDraw.Draw(im); d.text((im.width-8,im.height-8),'© 水無瀬',font=ImageFont.truetype(fonts[0],18),fill='white',anchor='rd',stroke_width=1,stroke_fill='black')
        out=f'images/{m[1]}-{m[2]}'
        if os.path.exists(out+'.jpg'): sys.exit(f'{out}.jpg はもうあります。番号を変えてください')
        im.save(out+'.jpg',quality=85)
        if m[2]=='1': im.thumbnail((320,320)); im.save(out+'-t.jpg',quality=82)
        os.remove(src)

def photos(f,up,lazy):
    out=''
    n=1
    while os.path.exists(p:=f"images/{f['slug']}-{n}.jpg"):
        w,h=Image.open(p).size
        out+=f'<img class="photo" src="{up}{p}" width="{w}" height="{h}" alt="{f["名前"]}{"（"+f["sci"]+"）" if f["sci"] else ""}の写真 {n}枚目｜撮影：水無瀬"{lazy} decoding="async">'
        n+=1
    if not out: sys.exit(f"{f['名前']}: 写真 {f['slug']}-1.jpg がありません")
    return out

def body(f):
    out=''
    for l in f['text']:
        if l.startswith('感想:'): out+=f'<div class="memo"><b>水無瀬の感想</b>{l[3:].strip()}</div>'
        else: out+='<p>'+re.sub(r'^【(.*?)】',r'<b>\1</b>',l)+'</p>'
    return out

def dl(f):
    return '<dl>'+''.join(f'<dt>{k}</dt><dd>'+re.sub(r'\*(.+?)\*',r'<i class="sci">\1</i>',v)+'</dd>' for k,v in f['data'])+'</dl>'

def main():
    fish={}
    for p in sorted(glob.glob('data/*.txt')):
        if os.path.basename(p).startswith('_'): continue
        try:
            f=read(p)
            assert f['名前'] and f['季節'] in SEASONS and f['text']
            f['sci']=re.search(r'\*(.+?)\*',dict(f['data'])['学名'])[1]
            if f['sci']!=f['sci'].strip(): f['sci']=''  # 属名だけ（種が未同定）
        except Exception: sys.exit(f'{p} の書き方を確認してください（名前・季節・[解説]・[データ]の学名）')
        f.setdefault('ラベル','旬は'+f['季節'])
        f.setdefault('タイトル',f"{f['名前']}（{f['sci']}）とは？特徴・食べ方・旬｜水無瀬の魚豆知識")
        f.setdefault('検索用説明',html.escape(''.join(f['text'][:2])[:110]))
        fish[f['slug']]=f
    add_photos()
    order=[s for s in open('data/_order.txt').read().split() if s in fish]
    order+=[s for s in fish if s not in order]
    tpl=open('templates/page.html',encoding='utf-8').read()
    secs={s:[fish[k] for k in order if fish[k]['季節']==s] for s in SEASONS}
    pages={}; lst=''
    for s,group in secs.items():
        if not group: continue
        lst+=f'<section data-s="{s}"><h2 class="season"><span>{s}の魚</span></h2>'
        for f in group:
            n,slug,date=f['名前'],f['slug'],f.get('撮影','')
            lst+=(f'<details id="fish-{n}"><summary><img class="thumb" src="images/{slug}-1-t.jpg" width="76" height="76" alt="{n}" loading="lazy" decoding="async"><div><h3>{n}</h3><span class="chip">{f["ラベル"]}</span>'
              +(f'<small class=date>撮影 {date}</small>' if date else '')+f'</div></summary><div class="body">{photos(f,""," loading=lazy")}{body(f)}{dl(f)}<a class="more" href="fish/{slug}.html">{n}の詳しいページを見る →</a></div></details>')
            main_=(f'<p><span class="chip">{f["ラベル"]}</span>'+' <small>'+(f'撮影 {date}' if date else '')+f'</small></p>\n{photos(f,"../","")}\n{body(f)}\n{dl(f)}')
            rel="".join(f'<a href="{o["slug"]}.html">{o["名前"]}</a>' for o in [x for x in group if x is not f][:12])
            v=dict(title=f['タイトル'],desc=f['検索用説明'],slug=slug,name=n,sci=f['sci'],season=s,main=main_,related=rel)
            t=tpl if f['sci'] else tpl.replace(', "alternateName": "{{sci}}"','')
            pages[slug]=re.sub(r'\{\{(\w+)\}\}',lambda m:v[m[1]],t)
        lst+='</section>'
    idx=open('index.html',encoding='utf-8').read()
    a=idx.index('<div id="list">')+len('<div id="list">'); b=idx.index('</div>\n</main>')
    idx=idx[:a]+lst+idx[b:]
    def ld(m):
        j=json.loads(m[1]); old=[x['name'] for x in j['mainEntity']['itemListElement']]
        by={f['名前']:f for f in fish.values()}
        names=[x for x in old if x in by]+[x for x in by if x not in old]
        j['mainEntity'].update(numberOfItems=len(names),itemListElement=[{"@type":"ListItem","position":i+1,"name":x,"description":by[x]['text'][0]} for i,x in enumerate(names)])
        return '<script type="application/ld+json">'+json.dumps(j,ensure_ascii=False)+'</script>'
    idx=re.sub(r'<script type="application/ld\+json">(.*?)</script>',ld,idx,flags=re.S)
    idx=re.sub(r'生き物\d+種',f'生き物{len(fish)}種',idx)
    for slug,p in pages.items(): open(f'fish/{slug}.html','w',encoding='utf-8',newline='').write(p)
    open('index.html','w',encoding='utf-8',newline='').write(idx)
    sm=open('sitemap.xml').read()
    urls=re.findall(r'<loc>(.*?)</loc>',sm)
    want=[BASE]+[f'{BASE}fish/{s}.html' for s in order]
    for u in urls:
        if u not in want: sm=re.sub(rf'<url><loc>{re.escape(u)}</loc>.*?</url>\n?','',sm)
    sm=sm.replace('</urlset>',''.join(f'<url><loc>{u}</loc></url>\n' for u in want if u not in urls)+'</urlset>')
    open('sitemap.xml','w',newline='').write(sm)
    print(len(fish),'種を生成しました')
main()
