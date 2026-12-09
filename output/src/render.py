# -*- coding: utf-8 -*-
"""@apt_call 인스타 릴스 36초 — 전월세전환율 (1080x1920, 30fps)"""
import math, random, sys, subprocess
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

W, H, FPS = 1080, 1920, 30
FONT_DIR = '/usr/share/fonts/opentype/noto/'
EMOJI = '/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf'

# 컷 경계(프레임). 컷 길이 3·3·4·5·4·5·4·3·5초 (원안 5~8번 4초 연속 → 6번 5초, 8번 3초로 조정)
CUTS = [0, 90, 180, 300, 450, 570, 720, 840, 930, 1080]
TOTAL = CUTS[-1]

NAVY = (14, 26, 43)
NAVY2 = (24, 42, 68)
YEL = (255, 201, 60)
WHITE = (255, 255, 255)
RED = (255, 90, 95)
GREEN = (52, 199, 123)
INK = (10, 15, 25)

ZONE_TOP, ZONE_BOT = int(H * 0.55), int(H * 0.75)  # 자막 구간 1056~1440
ZONE_C = (ZONE_TOP + ZONE_BOT) // 2


# ---------- 공통 유틸 ----------
@lru_cache(None)
def font(size, weight='Black'):
    return ImageFont.truetype(FONT_DIR + f'NotoSansCJK-{weight}.ttc', size, index=1)


def ease_out(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def back_out(t):
    t = min(max(t, 0.0), 1.0)
    c = 1.9
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2


@lru_cache(None)
def text_img(text, size, weight='Black', fill=WHITE, stroke=6, stroke_fill=INK, shadow=True):
    f = font(size, weight)
    pad = stroke + 30
    l, t, r, b = f.getbbox(text, stroke_width=stroke)
    w, h = r - l + pad * 2, b - t + pad * 2
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.text((pad - l, pad - t), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
    if shadow:
        a = img.split()[3]
        sh = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        sh.putalpha(a.filter(ImageFilter.GaussianBlur(9)).point(lambda v: int(v * 0.65)))
        base = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        base.alpha_composite(sh, (0, 7))
        base.alpha_composite(img)
        img = base
    return img


def paste(canvas, img, cx, cy, scale=1.0, alpha=1.0):
    if alpha <= 0.01 or scale <= 0.01:
        return
    if abs(scale - 1) > 1e-3:
        img = img.resize((max(1, int(img.width * scale)), max(1, int(img.height * scale))), Image.BICUBIC)
    if alpha < 0.999:
        img = img.copy()
        img.putalpha(img.split()[3].point(lambda v: int(v * alpha)))
    canvas.alpha_composite(img, (int(cx - img.width / 2), int(cy - img.height / 2)))


def text_w(text, size, weight='Black'):
    l, t, r, b = font(size, weight).getbbox(text)
    return r - l


@lru_cache(None)
def _gradient_bg(c1=NAVY, c2=NAVY2):
    y = np.linspace(0, 1, H)[:, None]
    arr = (np.array(c2)[None, None, :] * (1 - y[..., None]) + np.array(c1)[None, None, :] * y[..., None])
    arr = np.broadcast_to(arr, (H, W, 3)).astype(np.uint8)
    img = Image.fromarray(arr, 'RGB').convert('RGBA')
    # 은은한 대각선 패턴
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for x in range(-H, W, 90):
        d.line([(x, H), (x + H, 0)], fill=(255, 255, 255, 9), width=2)
    img.alpha_composite(ov)
    return img


def gradient_bg():
    return _gradient_bg().copy()


def vignette_mask():
    y, x = np.mgrid[0:H, 0:W]
    nx, ny = (x - W / 2) / (W / 2), (y - H / 2) / (H / 2)
    r = np.sqrt(nx ** 2 * 1.0 + ny ** 2 * 0.85)
    return np.clip((r - 0.45) / 0.85, 0, 1) ** 1.6


VIG = vignette_mask()


def apply_vignette(arr, strength):
    return (arr.astype(np.float32) * (1 - strength * VIG[..., None])).clip(0, 255).astype(np.uint8)


def glitch(arr, seed, k):
    """4프레임 글리치: RGB 분리 + 가로 슬라이스 밀림 + 노이즈 라인"""
    rng = np.random.default_rng(seed)
    out = arr.copy()
    sh = int(14 + 22 * k)
    out[..., 0] = np.roll(arr[..., 0], sh, axis=1)
    out[..., 2] = np.roll(arr[..., 2], -sh, axis=1)
    for _ in range(9):
        y0 = int(rng.integers(0, H - 40)); hh = int(rng.integers(12, 110))
        out[y0:y0 + hh] = np.roll(out[y0:y0 + hh], int(rng.integers(-120, 120)), axis=1)
    for _ in range(5):
        y0 = int(rng.integers(0, H - 4))
        out[y0:y0 + 3] = rng.integers(120, 255)
    return out


# ---------- 계약서 B롤 (2배 해상도로 그려 줌인해도 선명하게) ----------
S2 = 2


def build_contract():
    CW, CH = W * S2, H * S2
    # 책상(나무결 느낌 어두운 갈색)
    y = np.linspace(0, 1, CH)[:, None]
    base = np.array([62, 44, 32]) * (1 - y[..., None] * 0.35)
    arr = np.broadcast_to(base, (CH, CW, 3)).copy()
    rng = np.random.default_rng(3)
    grain = rng.normal(0, 1, (CH // 8, CW)).repeat(8, axis=0)[:CH]
    grain = ImageFilter.GaussianBlur
    arr = arr.astype(np.uint8)
    desk = Image.fromarray(arr, 'RGB').convert('RGBA')
    d = ImageDraw.Draw(desk)
    for i in range(70):
        yy = int(rng.integers(0, CH)); c = int(rng.integers(-10, 10))
        d.line([(0, yy), (CW, yy + int(rng.integers(-60, 60)))], fill=(70 + c, 50 + c, 36 + c, 90), width=int(rng.integers(2, 7)))

    # 종이
    PW, PH = int(CW * 0.80), int(CH * 0.80)
    paper = Image.new('RGBA', (PW, PH), (250, 247, 240, 255))
    p = ImageDraw.Draw(paper)
    m = 120
    tf = font(96, 'Bold'); bf = font(54, 'Medium'); sf = font(46, 'Regular')
    title = '부동산(주택) 임대차 계약서'
    p.text(((PW - text_w(title, 96, 'Bold')) / 2, 150), title, font=tf, fill=(30, 30, 35))
    p.line([(m, 300), (PW - m, 300)], fill=(40, 40, 40), width=6)
    p.text((m, 340), '임대인과 임차인 쌍방은 아래 표시 부동산에 관하여 다음 계약 내용과 같이', font=sf, fill=(70, 70, 70))
    p.text((m, 405), '임대차계약을 체결한다.', font=sf, fill=(70, 70, 70))
    rows = [('소 재 지', ''), ('보 증 금', '금'), ('차     임', '월'),
            ('계약기간', '20    년    월    일부터  20    년    월    일까지'),
            ('특약사항', '')]
    y0 = 500; rh = 175
    for i, (k, v) in enumerate(rows):
        yy = y0 + i * rh
        p.rectangle([m, yy, PW - m, yy + rh], outline=(60, 60, 60), width=4)
        p.rectangle([m, yy, m + 330, yy + rh], fill=(236, 232, 222), outline=(60, 60, 60), width=4)
        p.text((m + 50, yy + 55), k, font=bf, fill=(30, 30, 30))
        p.text((m + 380, yy + 58), v, font=sf, fill=(55, 55, 55))
    # 손글씨 금액
    hf = font(66, 'Bold')
    for r_ in (1, 2):
        p.text((PW - m - 190, y0 + rh * r_ + 58), '원정', font=sf, fill=(55, 55, 55))
    p.text((m + 470, y0 + rh + 44), '일억 이천만', font=hf, fill=(25, 45, 120))
    p.text((m + 470, y0 + rh * 2 + 44), '?', font=hf, fill=(200, 40, 40))
    # 조항 줄글
    yy = y0 + len(rows) * rh + 60
    for i in range(9):
        lw = PW - 2 * m - (int(rng.integers(0, 380)) if i % 3 == 2 else 0)
        p.text((m, yy), f'제{i + 1}조', font=bf, fill=(40, 40, 40))
        p.rectangle([m + 190, yy + 22, m + 190 + lw - 200, yy + 34], fill=(185, 180, 172))
        p.rectangle([m + 190, yy + 70, m + 190 + int((lw - 200) * 0.7), yy + 82], fill=(200, 195, 188))
        yy += 140
    # 서명란 + 도장
    yy = PH - 420
    p.text((m, yy), '임 대 인                         (인)', font=bf, fill=(30, 30, 30))
    p.text((m, yy + 130), '임 차 인                         (인)', font=bf, fill=(30, 30, 30))
    p.ellipse([m + 700, yy - 30, m + 860, yy + 130], outline=(205, 40, 45), width=10)
    p.text((m + 735, yy + 8), '印', font=font(80, 'Bold'), fill=(205, 40, 45))
    paper = paper.rotate(-3, resample=Image.BICUBIC, expand=True)
    # 그림자
    sh = Image.new('RGBA', paper.size, (0, 0, 0, 0))
    sh.putalpha(paper.split()[3].filter(ImageFilter.GaussianBlur(40)).point(lambda v: int(v * 0.6)))
    px, py = (CW - paper.width) // 2 - 40, int(CH * 0.08)
    desk.alpha_composite(sh, (px + 30, py + 50))
    desk.alpha_composite(paper, (px, py))
    # 볼펜
    pen = Image.new('RGBA', (1500, 70), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pen)
    pd.rounded_rectangle([0, 8, 1350, 62], 26, fill=(28, 32, 40))
    pd.rectangle([200, 8, 230, 62], fill=(190, 160, 90))
    pd.polygon([(1350, 10), (1500, 35), (1350, 60)], fill=(200, 200, 205))
    pen = pen.rotate(28, resample=Image.BICUBIC, expand=True)
    desk.alpha_composite(pen, (int(CW * 0.42), int(CH * 0.62)))
    return desk.convert('RGB')


def build_calc():
    cw, chh = 620, 900
    img = Image.new('RGBA', (cw + 60, chh + 60), (0, 0, 0, 0))
    sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([30, 40, cw + 30, chh + 40], 50, fill=(0, 0, 0, 150))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(18)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([20, 20, cw + 20, chh + 20], 50, fill=(36, 40, 50))
    d.rounded_rectangle([60, 60, cw - 20, 250], 24, fill=(196, 214, 186))
    keys = ['7', '8', '9', '÷', '4', '5', '6', '×', '1', '2', '3', '−', '0', '.', '%', '=']
    kf = font(60, 'Bold')
    for i, k in enumerate(keys):
        r, c = divmod(i, 4)
        x0, y0 = 60 + c * 135, 290 + r * 150
        col = (255, 160, 40) if k in '÷×−=%' else (70, 76, 90)
        d.rounded_rectangle([x0, y0, x0 + 115, y0 + 125], 22, fill=col)
        tw = text_w(k, 60, 'Bold')
        d.text((x0 + (115 - tw) / 2, y0 + 18), k, font=kf, fill=WHITE)
    return img


CONTRACT = build_contract()
CALC = build_calc()
FOCUS = (W * 0.47, H * 0.40)  # 보증금·차임 줄 근처


def contract_frame(scale, focus=FOCUS, exposure=1.0):
    cw, ch = W / scale, H / scale
    fx = min(max(focus[0], cw / 2), W - cw / 2)
    fy = min(max(focus[1], ch / 2), H - ch / 2)
    box = tuple(int(v * S2) for v in (fx - cw / 2, fy - ch / 2, fx + cw / 2, fy + ch / 2))
    img = CONTRACT.crop(box).resize((W, H), Image.BILINEAR)
    if exposure != 1.0:
        img = ImageEnhance.Brightness(img).enhance(exposure)
    return img.convert('RGBA')


@lru_cache(None)
def bottom_band():
    """자막 가독성: 하단 어두운 그라데이션(노출↓)"""
    a = np.zeros((H, W), np.float32)
    y = np.arange(H)
    v = np.clip((y - ZONE_TOP + 260) / 420, 0, 1) * 0.72
    a[:] = v[:, None]
    band = Image.new('RGBA', (W, H), INK + (0,))
    band.putalpha(Image.fromarray((a * 255).astype(np.uint8)))
    return band


def subtitle(canvas, lines, size=82, color=WHITE, alpha=1.0, gap=1.25):
    n = len(lines)
    lh = size * gap
    y = ZONE_C - lh * (n - 1) / 2
    for i, ln in enumerate(lines):
        paste(canvas, text_img(ln, size, fill=color), W / 2, y + i * lh, alpha=alpha)


def wordpop(canvas, lines, start, t, per=1, size=82, hl=()):
    """프레임당 1단어 워드팝"""
    lh = size * 1.25
    y = ZONE_C - lh * (len(lines) - 1) / 2
    k = 0
    sp = int(size * 0.28)
    for i, ln in enumerate(lines):
        words = ln.split(' ')
        widths = [text_w(w, size) for w in words]
        total = sum(widths) + sp * (len(words) - 1)
        x = W / 2 - total / 2
        for w, ww in zip(words, widths):
            lt = (t - start - k * per) / 6.0
            if lt > 0:
                s = 1.35 - 0.35 * ease_out(lt)
                col = YEL if w in hl else WHITE
                paste(canvas, text_img(w, size, fill=col), x + ww / 2, y + i * lh, scale=s, alpha=min(1, lt * 2))
            x += ww + sp
            k += 1


# ---------- 컷별 렌더 ----------
def cut1(t):  # 0~3s 계약서 클로즈업 155→122 큐빅아웃
    s = 1.55 - 0.33 * ease_out(t / 90)
    c = contract_frame(s, exposure=0.82)
    c.alpha_composite(bottom_band())
    subtitle(c, ['집주인이 월세로', '돌리자고 하면'])
    return c, 0.30


def cut2(t):  # 3~6s 계약서+계산기 100→112 자동곡선, 워드팝
    s = 1.00 + 0.12 * smooth(t / 90)
    c = contract_frame(s, focus=(W * 0.5, H * 0.45), exposure=0.82)
    # 계산기
    calc = CALC.copy()
    d = ImageDraw.Draw(calc)
    disp = '5.25'[:max(0, min(4, (t - 20) // 6 + 1))] if t >= 20 else '0'
    tw = text_w(disp, 110, 'Bold')
    d.text((620 - 40 - tw, 80), disp, font=font(110, 'Bold'), fill=(30, 40, 30))
    rise = ease_out(t / 18)
    paste(c, calc.rotate(6, resample=Image.BICUBIC, expand=True), W * 0.70, H * 0.36 + (1 - rise) * 500)
    c.alpha_composite(bottom_band())
    wordpop(c, ['월세를 정하는 비율이', '따로 있습니다'], 2, t, per=1, hl=('비율이',))
    return c, 0.0


def blurred_contract():
    if not hasattr(blurred_contract, 'img'):
        im = contract_frame(1.12, focus=(W * 0.5, H * 0.45)).filter(ImageFilter.GaussianBlur(18))
        im = ImageEnhance.Brightness(im).enhance(0.38)  # 배경 노출 −8
        blurred_contract.img = im
    return blurred_contract.img.copy()


@lru_cache(None)
def swap_icon():
    img = Image.new('RGBA', (900, 420), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, (lab, col) in enumerate([('전세', (90, 160, 255)), ('월세', YEL)]):
        x0 = 30 + i * 520
        d.rounded_rectangle([x0, 110, x0 + 320, 310], 40, fill=col + (255,))
        tw = text_w(lab, 92)
        d.text((x0 + (320 - tw) / 2, 140), lab, font=font(92), fill=INK)
    d.arc([330, 40, 570, 260], 200, 340, fill=WHITE, width=14)
    d.polygon([(560, 120), (590, 70), (520, 80)], fill=WHITE)
    d.arc([330, 160, 570, 380], 20, 160, fill=WHITE, width=14)
    d.polygon([(340, 300), (310, 350), (380, 340)], fill=WHITE)
    return img


def cut3(t):  # 6~10s 텍스트 강조 카드, 타이핑 + 밑줄 와이프 0.4초
    c = blurred_contract()
    paste(c, swap_icon(), W / 2, 720, scale=0.95 + 0.05 * ease_out(t / 20), alpha=min(1, t / 8))
    word = '전월세전환율'
    n = min(len(word), max(0, (t - 6) // 5 + 1)) if t >= 6 else 0
    size = 136
    full_w = text_w(word, size)
    x0 = W / 2 - full_w / 2
    if n:
        part = word[:n]
        im = text_img(part, size, fill=WHITE, stroke=7)
        pw = text_w(part, size)
        paste(c, im, x0 + pw / 2, ZONE_C)
    # 커서
    end_type = 6 + 5 * (len(word) - 1)
    if t < end_type + 12 and (t // 8) % 2 == 0:
        cx = x0 + (text_w(word[:n], size) if n else 0) + 14
        ImageDraw.Draw(c, 'RGBA').rectangle([cx, ZONE_C - 70, cx + 10, ZONE_C + 70], fill=YEL)
    # 밑줄 와이프 0.4초(12프레임)
    u0 = end_type + 8
    if t >= u0:
        k = ease_out((t - u0) / 12)
        ImageDraw.Draw(c, 'RGBA').rounded_rectangle([x0, ZONE_C + 92, x0 + full_w * k, ZONE_C + 112], 8, fill=YEL)
    return c, 0.0


def cut4(t):  # 10~15s 수식 순차 등장(0.3초 간격) + 마스크 스포트라이트 '전환할'
    c = gradient_bg()
    paste(c, text_img('월세 =', 70, fill=YEL), W / 2, ZONE_TOP - 60, alpha=min(1, t / 8))
    size = 92
    lines = [['전환할', '보증금'], ['×', '전환율', '÷', '12']]
    lh = size * 1.35
    ys = [ZONE_C - lh / 2 + 10, ZONE_C + lh / 2 + 10]
    sp = 30
    k = 0
    target = None
    for li, items in enumerate(lines):
        ws = [text_w(w, size) for w in items]
        tot = sum(ws) + sp * (len(items) - 1)
        x = W / 2 - tot / 2
        for it, ww in zip(items, ws):
            lt = (t - 6 - k * 9) / 7
            cx = x + ww / 2
            if it == '전환할':
                target = (cx, ys[li], ww)
            if lt > 0:
                col = YEL if it in ('×', '÷') else WHITE
                paste(c, text_img(it, size, fill=col), cx, ys[li] + (1 - ease_out(lt)) * 40,
                      scale=1.25 - 0.25 * ease_out(lt), alpha=min(1, lt * 1.5))
            x += ww + sp
            k += 1
    # 스포트라이트
    s0 = 6 + 9 * 6 + 10
    if t >= s0 and target:
        k2 = ease_out((t - s0) / 10)
        cx, cy, ww = target
        mask = Image.new('L', (W, H), int(170 * k2))
        md = ImageDraw.Draw(mask)
        rx, ry = ww / 2 + 50, 95
        md.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=0)
        mask = mask.filter(ImageFilter.GaussianBlur(22))
        dark = Image.new('RGBA', (W, H), INK + (255,))
        dark.putalpha(mask)
        c.alpha_composite(dark)
        paste(c, text_img('전환할', size, fill=YEL), cx, cy, scale=1 + 0.08 * k2)
        ImageDraw.Draw(c, 'RGBA').ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline=YEL + (int(200 * k2),), width=5)
    return c, 0.0


@lru_cache(None)
def cap_chart():
    img = Image.new('RGBA', (820, 560), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    hs = [180, 290, 400, 470]
    for i, h in enumerate(hs):
        x0 = 90 + i * 175
        d.rounded_rectangle([x0, 520 - h, x0 + 120, 520], 18, fill=(90, 160, 255) if i < 3 else RED)
    for x in range(40, 800, 46):
        d.line([(x, 110), (x + 26, 110)], fill=YEL, width=10)
    d.text((40, 20), '상한선', font=font(56), fill=YEL)
    d.line([(30, 522), (800, 522)], fill=(200, 210, 230), width=6)
    return img


def cut5(t):  # 15~19s 118→100 큐빅아웃, 숫자 외곽선 3px + 그림자
    c = gradient_bg()
    paste(c, cap_chart(), W / 2, 700)
    paste(c, text_img('법정 상한', 78), W / 2, ZONE_TOP + 30)
    paste(c, text_img('5.25%', 230, fill=YEL, stroke=3, stroke_fill=INK), W / 2, ZONE_C + 75)
    s = 1.18 - 0.18 * ease_out(t / 18)
    if s > 1.001:
        cw, ch = W / s, H / s
        c = c.crop((int((W - cw) / 2), int((H - ch) / 2), int((W + cw) / 2), int((H + ch) / 2))).resize((W, H), Image.BICUBIC)
    return c, 0.0


@lru_cache(None)
def mark(kind, col):
    img = Image.new('RGBA', (300, 300), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([10, 10, 290, 290], fill=col + (255,))
    if kind == 'o':
        d.line([(80, 155), (130, 210), (225, 95)], fill=WHITE, width=30, joint='curve')
    else:
        d.line([(95, 95), (205, 205)], fill=WHITE, width=30)
        d.line([(205, 95), (95, 205)], fill=WHITE, width=30)
    return img


def cut6(t):  # 19~24s 좌우 분할, 오른쪽 0.4초 늦게 슬라이드 인, 채도 −6
    c = gradient_bg()
    half = W // 2

    def panel(col, kind, mcol, l1, l2, l2col):
        p = Image.new('RGBA', (half, H), col + (255,))
        paste(p, mark(kind, mcol), half / 2, 760, scale=0.8)
        paste(p, text_img(l1, 64), half / 2, ZONE_C - 50)
        paste(p, text_img(l2, 72, fill=l2col), half / 2, ZONE_C + 60)
        return p

    lk = ease_out(t / 10)
    rk = ease_out((t - 12) / 10)
    left = panel((20, 52, 50), 'o', GREEN, '기존 계약 전환', '→ 적용', GREEN)
    right = panel((60, 26, 34), 'x', RED, '신규 계약', '→ 적용 안 됨', RED)
    c.alpha_composite(left, (int(-half + half * lk), 0))
    if t >= 12:
        c.alpha_composite(right, (int(half + half * (1 - rk)), 0))
    ImageDraw.Draw(c, 'RGBA').rectangle([half - 3, 0, half + 3, H], fill=(255, 255, 255, int(200 * rk)))
    c = ImageEnhance.Color(c.convert('RGB')).enhance(0.94).convert('RGBA')
    return c, 0.0


@lru_cache(None)
def clipboard():
    img = Image.new('RGBA', (360, 440), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([20, 40, 340, 430], 30, fill=(235, 238, 245))
    d.rounded_rectangle([110, 10, 250, 80], 18, fill=(150, 160, 180))
    for i in range(3):
        y = 140 + i * 95
        d.rounded_rectangle([60, y, 110, y + 50], 10, outline=(90, 100, 120), width=7)
        d.rounded_rectangle([140, y + 15, 300, y + 35], 8, fill=(180, 188, 205))
    return img


def cut7(t):  # 23~27s(조정 후 24~28s) 체크리스트, 체크 팝 0.25초 간격
    c = gradient_bg()
    paste(c, clipboard(), W / 2, 680, alpha=min(1, t / 6))
    items = ['갱신인가', '신규인가', '먼저 확정']
    size = 78
    gap = 118
    y0 = ZONE_C - gap
    for i, it in enumerate(items):
        y = y0 + i * gap
        bx = W / 2 - 230
        d = ImageDraw.Draw(c, 'RGBA')
        d.rounded_rectangle([bx - 40, y - 40, bx + 40, y + 40], 14, outline=WHITE, width=7, fill=(0, 0, 0, 90))
        col = YEL if i == 2 else WHITE
        paste(c, text_img(it, size, fill=col), W / 2 + 60, y)
        pt = (t - (12 + i * 7.5)) / 6
        if pt > 0:
            s = back_out(pt)
            paste(c, mark('o', GREEN), bx, y, scale=0.30 * s)
    return c, 0.25


# 지도: 남한 윤곽 대략(경도, 위도)
COAST = [(126.15, 37.72), (126.55, 37.25), (126.75, 36.98), (126.35, 36.85), (126.12, 36.62), (126.42, 36.40),
         (126.52, 35.98), (126.45, 35.55), (126.28, 35.18), (126.30, 34.78), (126.10, 34.50), (126.48, 34.30),
         (126.95, 34.42), (127.45, 34.55), (127.80, 34.70), (128.15, 34.82), (128.62, 34.88), (129.05, 35.08),
         (129.38, 35.45), (129.45, 35.85), (129.55, 36.05), (129.42, 36.55), (129.40, 36.95), (129.20, 37.42),
         (128.90, 37.75), (128.55, 38.25), (128.37, 38.60), (127.85, 38.32), (127.20, 38.30), (126.70, 37.90)]
PINS = {'서울': (126.98, 37.57), '충남': (126.80, 36.55), '충북': (127.70, 36.80)}


def geo(lon, lat):
    x = 170 + (lon - 125.9) / (129.8 - 125.9) * 740
    y = 230 + (38.75 - lat) / (38.75 - 33.9) * 920 * 1.0
    return x, y


@lru_cache(None)
def map_img():
    img = Image.new('RGBA', (W, 1100), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pts = [geo(*p) for p in COAST]
    d.polygon(pts, fill=(42, 64, 98), outline=(110, 140, 185))
    d.line(pts + [pts[0]], fill=(110, 140, 185), width=5)
    jx, jy = geo(126.55, 33.38)
    d.ellipse([jx - 55, jy - 22, jx + 55, jy + 22], fill=(42, 64, 98), outline=(110, 140, 185), width=4)
    return img


def cut8(t):  # 27~31s(조정 후 28~31s) 지도, 108→100, 지역명 워드팝
    c = gradient_bg()
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    layer.alpha_composite(map_img(), (0, -60))
    for i, name in enumerate(['충북', '충남', '서울']):
        x, y = geo(*PINS[name]); y -= 60
        pt = (t - (4 + i * 4)) / 7
        if pt <= 0:
            continue
        s = back_out(pt)
        col = YEL if name != '서울' else (170, 180, 200)
        d = ImageDraw.Draw(layer)
        r = 22 * s
        d.ellipse([x - r, y - r, x + r, y + r], fill=col + (255,), outline=INK, width=4)
        dx = -95 if name == '충남' else 105
        if name == '서울':
            dx = -110
        paste(layer, text_img(name, 66, fill=col), x + dx, y - 6, scale=1.3 - 0.3 * ease_out(pt), alpha=min(1, pt * 2))
    s = 1.08 - 0.08 * ease_out(t / 90)
    cw, ch = W / s, H / s
    box = (int((W - cw) / 2), int((H - ch) / 2) - 120, int((W + cw) / 2), int((H + ch) / 2) - 120)
    layer = layer.crop(box).resize((W, H), Image.BICUBIC) if s > 1.001 else layer
    c.alpha_composite(layer)
    wordpop(c, ['충북·충남은', '서울보다 높습니다'], 3, t, per=1, hl=('충북·충남은',))
    return c, 0.0


@lru_cache(None)
def emoji(ch, size=96):
    f = ImageFont.truetype(EMOJI, 109)
    img = Image.new('RGBA', (160, 160), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((10, 10), ch, font=f, embedded_color=True)
    img = img.crop(img.getbbox())
    return img.resize((size, int(size * img.height / img.width)), Image.LANCZOS)


@lru_cache(None)
def icon_row():
    img = Image.new('RGBA', (W, 260), (0, 0, 0, 0))
    items = [('💾', '저장'), ('➕', '팔로우'), ('📝', '블로그에 전문')]
    xs = [W * 0.20, W * 0.50, W * 0.80]
    for (e, lab), x in zip(items, xs):
        ImageDraw.Draw(img).ellipse([x - 80, 0, x + 80, 160], fill=(255, 255, 255, 235), outline=YEL, width=6)
        paste(img, emoji(e, 92), x, 80)
        paste(img, text_img(lab, 44, stroke=5), x, 215)
    return img


def cut9(t):  # 31~36s 엔딩(컷1 구도·색감 매칭 → 루프), 아이콘 3개 페이드인 0.5초
    s = 1.30 + 0.25 * smooth(t / 150)  # 마지막 프레임이 컷1 첫 프레임(155%)과 같은 구도
    c = contract_frame(s, exposure=0.82)
    c.alpha_composite(bottom_band())
    subtitle(c, ['저장해두고', '계약 전에 확인하세요'], size=80, alpha=min(1, (t + 1) / 4))
    ia = (t - 24) / 15
    if ia > 0:
        paste(c, icon_row(), W / 2, ZONE_BOT + 170, alpha=min(1, ia))
    return c, 0.30


CUT_FUNCS = [cut1, cut2, cut3, cut4, cut5, cut6, cut7, cut8, cut9]
GLITCH_END = {0, 6}  # 컷 1·7 끝 4프레임


def render(f):
    ci = max(i for i in range(9) if CUTS[i] <= f)
    t = f - CUTS[ci]
    img, vig = CUT_FUNCS[ci](t)
    arr = np.asarray(img.convert('RGB'))
    if vig:
        arr = apply_vignette(arr, vig)
    # 디졸브 0.3초: 컷3 → 컷4 (컷3 마지막 9프레임)
    if ci == 2 and f >= CUTS[3] - 9:
        a = (f - (CUTS[3] - 9) + 1) / 10
        nxt = np.asarray(cut4(0)[0].convert('RGB')).astype(np.float32)
        arr = (arr.astype(np.float32) * (1 - a) + nxt * a).astype(np.uint8)
    if ci in GLITCH_END and f >= CUTS[ci + 1] - 4:
        k = (f - (CUTS[ci + 1] - 4)) / 3
        arr = glitch(arr, f, k)
    return np.ascontiguousarray(arr)


if __name__ == '__main__':
    out = sys.argv[1]
    mode = sys.argv[2] if len(sys.argv) > 2 else 'video'
    if mode == 'stills':
        for f in [int(x) for x in sys.argv[3].split(',')]:
            Image.fromarray(render(f)).save(f'{out}/f{f:04d}.png')
        sys.exit()
    from multiprocessing import Pool
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                           '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium',
                           '-crf', '18', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for i, fr in enumerate(pool.imap(render, range(TOTAL), chunksize=6)):
            ff.stdin.write(fr.tobytes())
            if i % 120 == 0:
                print('frame', i, flush=True)
    ff.stdin.close(); ff.wait()
    print('done')
