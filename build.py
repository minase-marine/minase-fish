"""data/ の内容から、個別ページ・一覧・sitemap.xml を作り直す"""

import re
import glob
import json
import os
import sys
import html

from PIL import Image, ImageDraw, ImageFont, ImageOps


BASE = 'https://minase-marine.github.io/minase-fish/'
SEASONS = '春夏秋冬'


def read(path):
    with open(path, encoding='utf-8-sig') as file:
        content = file.read().replace('\r', '')

    head, rest = content.split('[解説]')
    text, data = rest.split('[データ]')

    f = {}

    for line in head.split('\n'):
        if not line.strip():
            continue

        k, v = line.split(':', 1) if ':' in line else line.replace('：', ':', 1).split(':', 1)
        f[k.strip()] = v.strip()

    f['text'] = [
        line.strip()
        for line in text.split('\n')
        if line.strip()
    ]

    f['data'] = [
        re.split(r'[:：]\s*', line.strip(), maxsplit=1)
        for line in data.split('\n')
        if line.strip()
    ]

    f['slug'] = os.path.basename(path)[:-4]

    return f


def find_font():

    candidates = [
        '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
        '/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc',
        '/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc',
        '/System/Library/Fonts/ヒラギノ角ゴ ProN W3.ttc',
    ]

    for path in candidates:
        if os.path.exists(path):
            return path

    patterns = [
        '/usr/share/fonts/**/*CJK*.ttc',
        '/usr/share/fonts/**/*CJK*.otf',
        '/System/Library/Fonts/**/*.ttc',
        '/Library/Fonts/**/*.ttf',
    ]

    for pattern in patterns:
        fonts = glob.glob(pattern, recursive=True)
        if fonts:
            return fonts[0]

    sys.exit(
        '日本語フォントが見つかりません。'
        'GitHub Actionsでは日本語フォントのインストールが必要です。'
    )


def check_gps(path):

    with Image.open(path) as image:
        exif = image.getexif()

        # GPS情報を持つ画像は登録しない
        if 34853 in exif:
            sys.exit(
                f'{path} にGPS情報が含まれています。'
                '位置情報を削除してから再度お試しください。'
            )


def add_photos():

    os.makedirs('images', exist_ok=True)

    font_path = find_font()

    for src in sorted(glob.glob('photos-new/*')):

        if not os.path.isfile(src):
            continue

        check_gps(src)

        m = re.fullmatch(
            r'([a-z0-9-]+)-(\d+)\.(jpe?g|png)',
            os.path.basename(src),
            re.I
        )

        if not m:
            sys.exit(
                f'写真ファイル名の形式が正しくありません: '
                f'{os.path.basename(src)}'
                '（例: scomber-1.jpg）'
            )

        with Image.open(src) as original:

            im = ImageOps.exif_transpose(original).convert('RGB')

        im.thumbnail((640, 640))

        draw = ImageDraw.Draw(im)

        font = ImageFont.truetype(font_path, 18)

        draw.text(
            (im.width - 8, im.height - 8),
            '© 水無瀬',
            font=font,
            fill='white',
            anchor='rd',
            stroke_width=1,
            stroke_fill='black'
        )

        out = f'images/{m[1]}-{m[2]}'

        if os.path.exists(out + '.jpg'):
            sys.exit(
                f'{out}.jpg はもうあります。番号を変えてください'
            )

        im.save(out + '.jpg', quality=85)

        if m[2] == '1':
            im.thumbnail((320, 320))
            im.save(out + '-t.jpg', quality=82)

        os.remove(src)


def photos(f, up, lazy):

    out = ''
    n = 1

    while os.path.exists(
        p := f"images/{f['slug']}-{n}.jpg"
    ):

        with Image.open(p) as image:
            w, h = image.size

        out += (
            f'<img class="photo" '
            f'src="{up}{p}" '
            f'width="{w}" height="{h}" '
            f'alt="{f["名前"]}'
            f'{"（" + f["sci"] + "）" if f["sci"] else ""}'
            f'の写真 {n}枚目｜撮影：水無瀬"'
            f'{lazy} decoding="async">'
        )

        n += 1

    if not out:
        sys.exit(
            f"{f['名前']}: "
            f"写真 {f['slug']}-1.jpg がありません"
        )

    return out


def body(f):

    out = ''

    for line in f['text']:

        if line.startswith('感想:'):

            out += (
                f'<div class="memo">'
                f'<b>水無瀬の感想</b>'
                f'{line[3:].strip()}'
                f'</div>'
            )

        else:

            out += (
                '<p>'
                + re.sub(r'^【(.*?)】', r'<b>\1</b>', line)
                + '</p>'
            )

    return out


def dl(f):

    return (
        '<dl>'
        + ''.join(
            f'<dt>{k}</dt><dd>'
            + re.sub(r'\*(.+?)\*', r'<i class="sci">\1</i>', v)
            + '</dd>'
            for k, v in f['data']
        )
        + '</dl>'
    )



def make_description(f):
    """解説から重複や不要な項目を除いて検索用説明文を生成する"""

    from difflib import SequenceMatcher

    sentences = []

    for line in f['text']:
        line = line.strip()

        if line.startswith(('【', '感想:')):
            break

        for part in re.split(r'(?<=[。！？])', line):
            part = part.strip()

            if not part:
                continue

            duplicate = any(
                SequenceMatcher(None, part, old).ratio() >= 0.55
                for old in sentences
            )

            if not duplicate:
                sentences.append(part)

    result = ""

    for sentence in sentences:
        if len(result + sentence) > 155:
            break
        result += sentence

    return html.escape(result)




def main():

    fish = {}

    # 生き物データを読み込む
    for p in sorted(glob.glob('data/*.txt')):

        if os.path.basename(p).startswith('_'):
            continue

        try:

            f = read(p)

            assert f['名前']
            assert f['季節'] in SEASONS
            assert f['text']

            f['sci'] = re.search(
                r'\*(.+?)\*',
                dict(f['data'])['学名']
            )[1]

            if f['sci'] != f['sci'].strip():
                f['sci'] = ''

        except Exception:

            sys.exit(
                f'{p} の書き方を確認してください'
                '（名前・季節・[解説]・[データ]の学名）'
            )

        f.setdefault('ラベル', '旬は' + f['季節'])

        f.setdefault(
            'タイトル',
            f"{f['名前']}（{f['sci']}）とは？"
            '特徴・食べ方・旬｜水無瀬の魚豆知識'
        )

        f.setdefault(
            '検索用説明',
            html.escape(''.join(f['text'][:2])[:110])
        )

        fish[f['slug']] = f

    # 写真を処理
    add_photos()

    # 表示順を読み込む
    with open('data/_order.txt', encoding='utf-8') as file:
        order = [
            s for s in file.read().split()
            if s in fish
        ]

    order += [
        s for s in fish
        if s not in order
    ]

    # 個別ページのテンプレート
    with open('templates/page.html', encoding='utf-8') as file:
        tpl = file.read()

    secs = {
        s: [
            fish[k]
            for k in order
            if fish[k]['季節'] == s
        ]
        for s in SEASONS
    }

    pages = {}
    lst = ''

    # 季節別に一覧を作成
    for s, group in secs.items():

        if not group:
            continue

        lst += (
            f'<section data-s="{s}">'
            f'<h2 class="season"><span>{s}の魚</span></h2>'
        )

        for f in group:

            n = f['名前']
            slug = f['slug']
            date = f.get('撮影', '')

            lst += (
                f'<details id="fish-{n}">'
                f'<summary>'
                f'<img class="thumb" '
                f'src="images/{slug}-1-t.jpg" '
                f'width="76" height="76" '
                f'alt="{n}" loading="lazy" decoding="async">'
                f'<div>'
                f'<h3>{n}</h3>'
                f'<span class="chip">{f["ラベル"]}</span>'
                +
                (f'<small class=date>撮影 {date}</small>' if date else '')
                +
                f'</div></summary>'
                f'<div class="body">'
                f'{photos(f, "", " loading=lazy")}'
                f'{body(f)}'
                f'{dl(f)}'
                f'<a class="more" href="fish/{slug}.html">'
                f'{n}の詳しいページを見る →'
                f'</a></div></details>'
            )

            if slug == "tanakius-kitaharae":
                photo_texts = [
                    (
                        "魚の表側",
                        "目のある側は褐色で、細長く薄い体が特徴です。"
                    ),
                    (
                        "魚の裏側",
                        "裏側は白色をしています。表側と見比べてみましょう。"
                    ),
                    (
                        "たくさんの柳がれい",
                        "複数のヤナギムシガレイが並んだ様子です。"
                    ),
                    (
                        "頭と内臓を取り除いた状態",
                        "キッチンバサミを使い、頭と一緒に内臓を取り除きます。"
                    ),
                    (
                        "ヤナギムシガレイの唐揚げ",
                        "片栗粉をまぶして3〜4分ほど揚げ、一度取り出して冷まします。その後、きつね色になるまで二度揚げします。魚の大きさや油の温度に合わせ、中心まで十分に火を通してください。"
                    ),
                ]

                raw_photos = ""
                cooking_html = ""

                for i, (heading, description) in enumerate(photo_texts, 1):
                    image_path = f"images/{slug}-{i}.jpg"

                    if not os.path.exists(image_path):
                        continue

                    if i <= 3:
                        raw_photos += (
                            f'<img class="photo" src="../{image_path}" '
                            f'alt="{heading}" loading="lazy" decoding="async">'
                        )
                    else:
                        cooking_html += (
                            f'<h3>{heading}</h3>'
                            f'<img class="photo" src="../{image_path}" '
                            f'alt="{heading}" loading="lazy" decoding="async">'
                            f'<p>{description}</p>'
                        )

                main_ = (
                    f'<p><span class="chip">{f["ラベル"]}</span>'
                    f' <small>{("撮影 " + date) if date else ""}</small></p>'
                    f'<h2>生のヤナギムシガレイ</h2>'
                    f'{raw_photos}'
                    f'<h2>特徴・豆知識</h2>'
                    f'{body(f)}'
                    f'<h2>調理工程</h2>'
                    f'{cooking_html}'
                    f'<h2>基本データ</h2>'
                    f'{dl(f)}'
                )
            else:
                main_ = (
                    f'<p><span class="chip">{f["ラベル"]}</span>'
                    f' <small>'
                    f'{("撮影 " + date) if date else ""}'
                    f'</small></p>\n'
                    f'{photos(f, "../", "")}\n'
                    f'{body(f)}\n'
                    f'{dl(f)}'
                )

            rel = ''.join(
                f'<a href="{o["slug"]}.html">'
                f'{o["名前"]}</a>'
                for o in [
                    x for x in group
                    if x is not f
                ][:12]
            )

            v = dict(
                title=f['タイトル'],
                desc=make_description(f),
                image=BASE + f'images/{slug}-1.jpg',
                slug=slug,
                name=n,
                sci=f['sci'],
                season=s,
                main=main_,
                related=rel
            )

            t = tpl

            if not f['sci']:
                t = tpl.replace(
                    ', "alternateName": "{{sci}}"',
                    ''
                )

            pages[slug] = re.sub(
                r'\{\{(\w+)\}\}',
                lambda m: v[m[1]],
                t
            )

        lst += '</section>'

    # トップページを更新
    with open('index.html', encoding='utf-8') as file:
        idx = file.read()

    a = idx.index('<div id="list">') + len('<div id="list">')
    b = idx.index('</div>\n</main>')

    idx = idx[:a] + lst + idx[b:]

    # 構造化データを更新
    def ld(m):

        j = json.loads(m[1])

        old = [
            x['name']
            for x in j['mainEntity']['itemListElement']
        ]

        by = {
            f['名前']: f
            for f in fish.values()
        }

        names = [x for x in old if x in by]
        names += [x for x in by if x not in old]

        j['mainEntity'].update(
            numberOfItems=len(names),
            itemListElement=[
                {
                    "@type": "ListItem",
                    "position": i + 1,
                    "name": x,
                    "description": by[x]['text'][0]
                }
                for i, x in enumerate(names)
            ]
        )

        return (
            '<script type="application/ld+json">'
            + json.dumps(j, ensure_ascii=False)
            + '</script>'
        )

    idx = re.sub(
        r'<script type="application/ld\+json">(.*?)</script>',
        ld,
        idx,
        flags=re.S
    )

    idx = re.sub(
        r'生き物\d+種',
        f'生き物{len(fish)}種',
        idx
    )

    os.makedirs('fish', exist_ok=True)

    # 個別ページを書き出す
    for slug, page in pages.items():

        with open(
            f'fish/{slug}.html',
            'w',
            encoding='utf-8',
            newline=''
        ) as file:

            file.write(page)

    # トップページを書き出す
    with open(
        'index.html',
        'w',
        encoding='utf-8',
        newline=''
    ) as file:

        file.write(idx)

    # sitemap.xmlを更新
    with open('sitemap.xml', encoding='utf-8') as file:
        sm = file.read()

    urls = re.findall(r'<loc>(.*?)</loc>', sm)

    want = [
        BASE
    ] + [
        f'{BASE}fish/{s}.html'
        for s in order
    ]

    for u in urls:

        if u not in want:

            sm = re.sub(
                rf'<url><loc>{re.escape(u)}</loc>.*?</url>\n?',
                '',
                sm
            )

    sm = sm.replace(
        '</urlset>',
        ''.join(
            f'<url><loc>{u}</loc></url>\n'
            for u in want
            if u not in urls
        )
        + '</urlset>'
    )

    with open(
        'sitemap.xml',
        'w',
        encoding='utf-8',
        newline=''
    ) as file:

        file.write(sm)

    print(f'{len(fish)}種を生成しました')


if __name__ == '__main__':
    main()