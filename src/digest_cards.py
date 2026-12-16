#!/usr/bin/env python3
"""Digest title card for the weekly 5-pick digest video.

Reuses the yutai blue-pop design and the list / detail / summary cards
from cards.py unchanged; only the opening title card is digest-specific:
it says "ダイジェスト" and carries a concrete hook in the first 3 seconds
(Hide's rule, 2026-11-18/19): an amount / deadline, not just the theme.
"""
import os, random
from PIL import Image, ImageDraw

from cards import W, H, F, BOLD, REG, _footer
import dividend_cards as _dc


def digest_title_card(data, out):
    """Opening title card: theme + ダイジェスト badge + concrete hook.

    Hook lines are derived from the source edition's own verified data
    (title_hook + rights last day). No new numbers are introduced.
    """
    img = Image.new("RGB", (W, H), (29, 140, 248))
    d = ImageDraw.Draw(img, "RGBA")
    random.seed(3)
    for _ in range(28):
        x, y = random.randint(-40, W), random.randint(-40, H)
        r = random.randint(8, 42)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, 26))
    d.rounded_rectangle([36, 300, 684, 880], radius=36, fill=(255, 255, 255))
    d.text((W // 2, 430), f"{data['month_label']}の株主優待",
           font=F(BOLD, 66), fill=(239, 68, 68), anchor="mm")
    d.text((W // 2, 540), "5選", font=F(BOLD, 84),
           fill=(239, 68, 68), anchor="mm")
    d.rounded_rectangle([230, 620, 490, 690], radius=35, fill=(30, 64, 175))
    d.text((W // 2, 655), "ダイジェスト", font=F(BOLD, 34),
           fill=(255, 255, 255), anchor="mm")
    purpose = data.get("title_purpose", "5銘柄の要点だけ、1分でおさらい")
    size = 30
    while size > 18 and d.textlength(purpose, font=F(BOLD, size)) > 600:
        size -= 2
    d.text((W // 2, 760), purpose, font=F(BOLD, size), fill=(17, 24, 39), anchor="mm")
    d.text((W // 2, 820), "5銘柄の要点だけ、1分でおさらい",
           font=F(BOLD, 26), fill=(75, 85, 99), anchor="mm")
    # Hook pills: concrete benefit amount + deadline (viewer-first).
    d.rounded_rectangle([60, 930, 660, 1000], radius=35, fill=(220, 38, 38))
    hook = data.get("title_hook", "")
    size = 30
    while size > 18 and d.textlength(hook, font=F(BOLD, size)) > 560:
        size -= 2
    d.text((W // 2, 965), hook, font=F(BOLD, size), fill=(255, 255, 255), anchor="mm")
    d.rounded_rectangle([140, 1020, 580, 1090], radius=35, fill=(30, 64, 175))
    d.text((W // 2, 1055), f"買う期限 {data['rights_last_day_label']}まで",
           font=F(BOLD, 28), fill=(255, 255, 255), anchor="mm")
    _footer(d)
    img.save(out)
    return out


def dividend_hook(data):
    """Amount/conclusion hook derived only from verified dividend data:
    cheapest 100-share price + highest yield. A title_hook in the data
    (fact-checked upstream) takes precedence."""
    if data.get("title_hook"):
        return data["title_hook"]
    cheapest = min(data["picks"], key=lambda p: p["min_investment_yen"])
    top_yield = max(p["yield_pct"] for p in data["picks"])
    return f"{cheapest['name']}は{cheapest['min_investment_label']}から・利回り最大{top_yield:g}%"


def dividend_digest_title_card(data, out):
    """Dividend-edition digest title: deep green x gold design reused from
    dividend_cards, ダイジェスト badge, amount hook visible from frame 0
    (first 3 seconds). No video-length wording on screen."""
    img = Image.new("RGB", (W, H), _dc.CREAM)
    d = ImageDraw.Draw(img, "RGBA")
    random.seed(3)
    for _ in range(28):
        x, y = random.randint(-40, W), random.randint(-40, H)
        r = random.randint(8, 42)
        c = random.choice([(232, 168, 18, 26), (14, 122, 61, 20), (255, 201, 60, 34)])
        d.ellipse([x - r, y - r, x + r, y + r], fill=c)
    for _ in range(8):
        x, y = random.randint(20, W - 20), random.randint(220, H - 60)
        r = random.randint(9, 17)
        d.ellipse([x - r, y - r, x + r, y + r], outline=(232, 168, 18, 110), width=3)
    d.rounded_rectangle([36, 280, 684, 940], radius=36, fill=_dc.GREEN + (255,))
    _dc._coin(d, 646, 76, 37)
    d.text((W // 2, 420), data["title_label"], font=F(BOLD, 88),
           fill=_dc.GOLD_LIGHT, anchor="mm", stroke_width=6, stroke_fill=_dc.GREEN_DARK)
    d.text((W // 2, 535), "5選", font=F(BOLD, 84),
           fill=_dc.GOLD_LIGHT, anchor="mm", stroke_width=6, stroke_fill=_dc.GREEN_DARK)
    d.rounded_rectangle([230, 610, 490, 680], radius=35, fill=_dc.GOLD + (255,))
    d.text((W // 2, 645), "ダイジェスト", font=F(BOLD, 34),
           fill=_dc.GREEN_DARK, anchor="mm")
    purpose = data.get("title_purpose", "配当の要点を5銘柄で紹介します")
    purpose_lines = _dc._wrap(d, purpose, F(BOLD, 30), 560)
    if len(purpose_lines) == 2:
        # Re-split near the middle (prefer after a particle) so a word
        # is not broken across lines, e.g. 紹/介します.
        best = None
        for cut in range(4, len(purpose) - 3):
            a, b = purpose[:cut], purpose[cut:]
            if d.textlength(a, font=F(BOLD, 30)) > 560:
                continue
            if d.textlength(b, font=F(BOLD, 30)) > 560:
                continue
            score = abs(len(a) - len(b)) - (3 if a[-1] in "をはがにでと、" else 0)
            if best is None or score < best[0]:
                best = (score, [a, b])
        if best:
            purpose_lines = best[1]
    for j, ln in enumerate(purpose_lines):
        d.text((W // 2, 745 + j * 42), ln, font=F(BOLD, 30),
               fill=(255, 255, 255), anchor="mm")
    d.text((W // 2, 875), "5銘柄の要点だけおさらい", font=F(BOLD, 26),
           fill=_dc.GOLD_LIGHT, anchor="mm")
    # Hook pill: concrete amount + top yield (viewer-first, first 3s).
    d.rounded_rectangle([40, 980, 680, 1052], radius=36, fill=_dc.GREEN_DARK + (255,))
    hook = dividend_hook(data)
    size = 30
    while size > 18 and d.textlength(hook, font=F(BOLD, size)) > 600:
        size -= 2
    d.text((W // 2, 1016), hook, font=F(BOLD, size), fill=(255, 255, 255), anchor="mm")
    d.rounded_rectangle([120, 1072, 600, 1142], radius=35, fill=_dc.GOLD + (255,))
    d.text((W // 2, 1107), data["list_subtitle"], font=F(BOLD, 28),
           fill=_dc.GREEN_DARK, anchor="mm")
    _dc._footer(d)
    img.save(out)
    return out
