#!/usr/bin/env python3
"""블로그 이미지 제작 도구 (무료, Pillow만 사용).

독자는 글보다 이미지를 먼저 본다. 그래서 한 장에 정보 하나, 핵심 숫자 크게,
모바일(약 390px)에서 읽히는 크기를 기준으로 만든다.

사용법:
  python3 scripts/make-image.py spec.json [--b64 image-sources/posts/<이름>.webp.b64]

spec.json 예시:
  {
    "blog": "ganeungilnote",          // ganeungilnote | lifesecondnote | flowerhomenote
    "kind": "hero",                    // hero(1200x675) | card(1200x820)
    "kicker": "축제·행사 · 서울 광진구",
    "title": "12월 24일~27일\\n매일 14시~21시",
    "subtitle": "뚝섬한강공원 · 입장 무료",
    "rows": [["주차 3시간", "4,000원"], ["자양역", "도보"]],
    "out": "public/images/posts/xxx-summary.webp"
  }

규칙:
- 제목은 최대 2줄, 한 줄 14자 안팎. 길면 글자를 줄이지 말고 문구를 줄인다.
- rows는 최대 4개. 값(숫자)이 라벨보다 크게 나온다.
- 글자는 안전 여백(좌우 72px, 상하 48px) 안에만 둔다.
- 결과는 WebP 1200px 이하, 200KB 이하로 맞춘다. 넘으면 품질을 낮춰 다시 저장한다.
- AI 인물 사진·사진 같은 AI 이미지·가짜 캡처는 만들지 않는다. 도식·숫자 카드만 만든다.
- 폰트는 Pretendard, 없으면 Noto Sans CJK KR을 찾는다. 둘 다 없으면 중단한다.
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

THEMES = {
    "ganeungilnote": {"bg": "#fdf6e3", "ink": "#1d2b3a", "accent": "#123a5f", "sub": "#5a6b7a", "card": "#ffffff"},
    "lifesecondnote": {"bg": "#f2f5ee", "ink": "#1e2b1e", "accent": "#1f5c38", "sub": "#5c6b5c", "card": "#ffffff"},
    "flowerhomenote": {"bg": "#f4f7ec", "ink": "#26331f", "accent": "#3d6b35", "sub": "#66755c", "card": "#ffffff"},
}
SIZES = {"hero": (1200, 675), "card": (1200, 820)}
FONT_CANDIDATES = [
    "assets/fonts/Pretendard-ExtraBold.otf",
    "assets/fonts/Pretendard-Bold.otf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
]
SAFE_X, SAFE_Y = 72, 48


def font(size):
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    raise SystemExit("한글 폰트(Pretendard 또는 Noto Sans CJK KR)를 찾지 못했습니다.")


def fit(draw, text, max_width, start, floor=44):
    size = start
    while size > floor and draw.textlength(text, font=font(size)) > max_width:
        size -= 4
    return font(size), size


def render(spec):
    theme = THEMES[spec["blog"]]
    width, height = SIZES[spec.get("kind", "hero")]
    img = Image.new("RGB", (width, height), theme["bg"])
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, width, 14], fill=theme["accent"])
    x, y = SAFE_X, SAFE_Y + 14
    max_w = width - SAFE_X * 2

    if spec.get("kicker"):
        f, _ = fit(draw, spec["kicker"], max_w, 40, 34)
        draw.text((x, y), spec["kicker"], font=f, fill=theme["accent"])
        y += 64

    for line in spec["title"].split("\n")[:2]:
        f, size = fit(draw, line, max_w, 92)
        draw.text((x, y), line, font=f, fill=theme["ink"])
        y += int(size * 1.22)
    y += 10

    if spec.get("subtitle"):
        f, size = fit(draw, spec["subtitle"], max_w, 48, 40)
        draw.text((x, y), spec["subtitle"], font=f, fill=theme["sub"])
        y += int(size * 1.5)

    rows = spec.get("rows", [])[:4]
    if rows:
        y += 16
        avail = height - SAFE_Y - y
        row_h = min(150, avail // len(rows))
        for label, value in rows:
            draw.rounded_rectangle([x, y, width - SAFE_X, y + row_h - 16], radius=24,
                                   fill=theme["card"], outline=theme["accent"], width=3)
            lf, _ = fit(draw, label, max_w // 2, 44, 36)
            draw.text((x + 32, y + (row_h - 16) // 2), label, font=lf, fill=theme["sub"], anchor="lm")
            vf, vsize = fit(draw, value, max_w // 2, 68, 44)
            vw = draw.textlength(value, font=vf)
            draw.text((width - SAFE_X - 32 - vw, y + (row_h - 16) // 2),
                      value, font=vf, fill=theme["accent"], anchor="lm")
            y += row_h
    return img


def save(img, out):
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    for quality in (82, 72, 62, 52):
        img.save(out, "WEBP", quality=quality, method=5)
        if os.path.getsize(out) <= 200_000:
            return quality
    raise SystemExit(f"{out}가 200KB를 넘습니다. 문구를 줄이세요.")


def main():
    spec = json.load(open(sys.argv[1], encoding="utf-8"))
    img = render(spec)
    quality = save(img, spec["out"])
    print(f"{spec['out']} {img.width}x{img.height} {os.path.getsize(spec['out']) // 1024}KB q{quality}")
    if "--b64" in sys.argv:
        import base64
        target = sys.argv[sys.argv.index("--b64") + 1]
        os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
        with open(target, "w", encoding="utf-8") as fh:
            fh.write(base64.b64encode(open(spec["out"], "rb").read()).decode())
        print(f".b64 -> {target}")


if __name__ == "__main__":
    main()
