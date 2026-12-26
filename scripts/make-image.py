#!/usr/bin/env python3
"""블로그 이미지 제작 도구 (무료, Pillow만 사용).

2026-12-26 새 기준: 이미지 안 글자는 적게, 남은 글자는 크게.
한 장에 제목 1줄 + 핵심 숫자 1개 + 짧은 보조 1줄까지만 넣는다.
표 형태(rows)는 최대 3행. 자세한 설명은 이미지가 아니라 본문 글에 쓴다.

사용법:
  python3 scripts/make-image.py spec.json [--b64 image-sources/posts/<이름>.webp.b64]

spec.json 예시:
  {
    "blog": "ganeungilnote",          // ganeungilnote | lifesecondnote | flowerhomenote
    "kind": "hero",                    // hero(1200x675) | card(1200x820)
    "title": "평창송어축제",            // 1줄만, 12자 안팎
    "number": "1월 8일 개막",          // 핵심 숫자 1개, 가장 크게
    "subtitle": "얼음낚시 25,000원",    // 짧은 보조 1줄만
    "out": "public/images/posts/xxx-summary.webp"
  }
  표가 필요하면 number 대신 "rows": [["주차 3시간", "4,000원"]] (최대 3행)

규칙:
- 제목·보조는 각 1줄. 줄바꿈이 들어오면 첫 줄만 쓰고 경고를 출력한다.
- rows는 최대 3행. 넘으면 잘라내고 경고를 출력한다. 나머지는 본문 표로 옮긴다.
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
    "ganeungilnote": {"bg": "#fdf6e3", "ink": "#1d2b3a", "accent": "#123a5f", "sub": "#3d4f61", "card": "#ffffff"},
    "lifesecondnote": {"bg": "#f2f5ee", "ink": "#1e2b1e", "accent": "#1f5c38", "sub": "#3f5240", "card": "#ffffff"},
    "flowerhomenote": {"bg": "#f4f7ec", "ink": "#26331f", "accent": "#3d6b35", "sub": "#47563e", "card": "#ffffff"},
}
SIZES = {"hero": (1200, 675), "card": (1200, 820)}
FONT_CANDIDATES = [
    "assets/fonts/Pretendard-ExtraBold.otf",
    "assets/fonts/Pretendard-Bold.otf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
]
SAFE_X, SAFE_Y = 72, 48
MAX_ROWS = 3


def font(size):
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    raise SystemExit("한글 폰트(Pretendard 또는 Noto Sans CJK KR)를 찾지 못했습니다.")


def fit(draw, text, max_width, start, floor=48):
    size = start
    while size > floor and draw.textlength(text, font=font(size)) > max_width:
        size -= 4
    return font(size), size


def one_line(text, field):
    lines = [line.strip() for line in str(text).split("\n") if line.strip()]
    if len(lines) > 1:
        print(f"경고: {field}는 1줄만 넣습니다. 첫 줄만 사용: {lines[0]!r}", file=sys.stderr)
    return lines[0] if lines else ""


def render(spec):
    theme = THEMES[spec["blog"]]
    width, height = SIZES[spec.get("kind", "hero")]
    img = Image.new("RGB", (width, height), theme["bg"])
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, width, 14], fill=theme["accent"])
    x = SAFE_X
    max_w = width - SAFE_X * 2

    title = one_line(spec["title"], "title")
    number = one_line(spec["number"], "number") if spec.get("number") else ""
    subtitle = one_line(spec["subtitle"], "subtitle") if spec.get("subtitle") else ""
    rows = spec.get("rows", [])
    if len(rows) > MAX_ROWS:
        print(f"경고: rows는 최대 {MAX_ROWS}행입니다. {len(rows) - MAX_ROWS}행을 잘랐습니다. 나머지는 본문 표로 옮기세요.", file=sys.stderr)
        rows = rows[:MAX_ROWS]

    # 요소 높이를 먼저 재서 전체 블록을 세로 가운데에 둔다.
    blocks = []  # (그리기 함수, 높이)
    tf, tsize = fit(draw, title, max_w, 104, 64)
    blocks.append((lambda y: draw.text((x, y), title, font=tf, fill=theme["ink"]), int(tsize * 1.25)))
    if number:
        nf, nsize = fit(draw, number, max_w, 168, 80)
        blocks.append((lambda y: draw.text((x, y), number, font=nf, fill=theme["accent"]), int(nsize * 1.25)))
    if rows:
        row_h = 168 if len(rows) <= 2 else 148
        for label, value in rows:
            def draw_row(y, label=label, value=value, row_h=row_h):
                draw.rounded_rectangle([x, y, width - SAFE_X, y + row_h - 20], radius=28,
                                       fill=theme["card"], outline=theme["accent"], width=4)
                lf, _ = fit(draw, label, max_w // 2, 56, 44)
                draw.text((x + 36, y + (row_h - 20) // 2), label, font=lf, fill=theme["sub"], anchor="lm")
                vf, _ = fit(draw, value, max_w // 2, 88, 52)
                vw = draw.textlength(value, font=vf)
                draw.text((width - SAFE_X - 36 - vw, y + (row_h - 20) // 2),
                          value, font=vf, fill=theme["accent"], anchor="lm")
            blocks.append((draw_row, row_h))
    if subtitle:
        sf, ssize = fit(draw, subtitle, max_w, 58, 44)
        blocks.append((lambda y: draw.text((x, y), subtitle, font=sf, fill=theme["sub"]), int(ssize * 1.4)))

    gap = 28
    total = sum(h for _, h in blocks) + gap * (len(blocks) - 1)
    y = max(SAFE_Y + 14, (height - total) // 2)
    for draw_fn, h in blocks:
        draw_fn(y)
        y += h + gap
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
