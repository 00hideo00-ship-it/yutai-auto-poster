#!/usr/bin/env python3
"""Weekly digest video: digest of the newest monthly 5-pick edition
(yutai monthly 5th vs dividend monthly 15th, whichever is newer).
Design and BGM reuse the source series as-is (yutai blue pop /
YUTAI_THEME, or dividend deep green x gold / DIVIDEND_THEME);
all numbers come from the source edition's picks data unchanged.

Structure: digest title card (amount/conclusion hook in first 3s) ->
list card -> one detail card per pick (conclusion line at its head) ->
summary card starting at >=60s, total >=61s (SEGMENTS below).
Usage:
  python3 src/digest_main.py --date 2026-12-18   # newest edition, auto
  python3 src/digest_main.py --file data/dividend_2026-12.json --date 2026-12-18
  python3 src/digest_main.py --file data/picks_2027-01.json --check-only
  python3 src/digest_main.py --file data/dividend_2026-12.json --outdir output/digest-dividend-test
No posting here: Hide publishes manually.
"""
import argparse, glob, json, os, re, subprocess, sys
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import factcheck, cards, digest_cards, guide_common, main as yutai_main, music  # noqa: E402
import dividend_factcheck, dividend_cards  # noqa: E402
from yutai_long_main import detail_gate, LANDING_URL  # noqa: E402

# Hide 2026-12-05: summary starts >=60s. title6+list7+detail10x5=63, summary11, total74
SEGMENTS = [6, 7, 10, 10, 10, 10, 10, 11]
TOTAL = sum(SEGMENTS)
PROBE_TIMES = (3, 9, 18, 28, 38, 48, 58, 68)


def edition_kind(data, source=""):
    """'dividend' for dividend_*.json data, else 'yutai' (picks_*.json)."""
    if os.path.basename(source).startswith("dividend_"):
        return "dividend"
    if "yield_basis_label" in data or (data.get("picks") and "yield_pct" in data["picks"][0]):
        return "dividend"
    return "yutai"


def dividend_gate(data):
    """Extra digest gate for dividend data, on top of dividend_factcheck:
    per-card conclusion line and plain-language purpose are required
    (Hide's rules), the detail card's fixed wording must stay true
    (年2回の配当 / stability note fits its 3-line box), and a
    利回りX%以上 subtitle claim must match the picks' minimum yield."""
    errors = []
    for field in ("title_purpose",):
        v = data.get(field, "")
        if not v:
            errors.append(f"missing top-level field {field} (plain-language purpose line)")
        for b in dividend_factcheck.BANNED_PHRASES:
            if b in v or b in data.get("title_hook", ""):
                errors.append(f"banned phrase '{b}' in {field}/title_hook")
    from PIL import Image, ImageDraw
    probe_draw = ImageDraw.Draw(Image.new("RGB", (720, 1280)))
    for i, pick in enumerate(data.get("picks", []), 1):
        label = f"pick {i} ({pick.get('name')})"
        if not pick.get("conclusion"):
            errors.append(f"{label}: missing conclusion (one-line takeaway)")
        elif probe_draw.textlength(pick["conclusion"],
                                   font=dividend_cards.F(dividend_cards.BOLD, 31)) > 640:
            errors.append(f"{label}: conclusion too wide for card: {pick['conclusion']}")
        if str(pick.get("rights_label", "")).count("月") < 2:
            errors.append(f"{label}: rights_label '{pick.get('rights_label')}' is not "
                          "twice-yearly, but the detail card says 年2回の配当")
        note = pick.get("stability_note", "")
        if len(dividend_cards._wrap(probe_draw, note,
                                    dividend_cards.F(dividend_cards.BOLD, 30), 600)) > 3:
            errors.append(f"{label}: stability_note wraps past the detail card's 3 lines")
    m = re.search(r"利回り\s*([0-9.]+)%以上", data.get("list_subtitle", ""))
    if m and data.get("picks"):
        floor = float(m.group(1))
        lowest = min(pick["yield_pct"] for pick in data["picks"])
        if lowest < floor:
            errors.append(f"list_subtitle claims 利回り{floor:g}%以上 but lowest yield is {lowest:g}%")
    return errors


def newest_monthly():
    """Newest monthly 5-pick edition: yutai (picks_YYYY-MM, 5th) vs
    dividend (dividend_YYYY-MM, 15th) by checked_date."""
    cands = []
    for pat in ("picks_*.json", "dividend_*.json"):
        for path in glob.glob(os.path.join(ROOT, "data", pat)):
            with open(path, encoding="utf-8") as f:
                d = json.load(f)
            cands.append((d.get("checked_date", ""), path, d))
    if not cands:
        return None, None
    checked, path, data = max(cands, key=lambda c: c[0])
    return path, data


def build_video(data, outdir, kind=None):
    kind = kind or edition_kind(data)
    card_dir = os.path.join(outdir, "cards")
    os.makedirs(card_dir, exist_ok=True)
    if kind == "dividend":
        card_paths = [
            digest_cards.dividend_digest_title_card(
                data, os.path.join(card_dir, "card_title.png")),
            dividend_cards.list_card(data, os.path.join(card_dir, "card_list.png")),
        ]
        for i, p in enumerate(data["picks"]):
            card_paths.append(dividend_cards.detail_card(
                p, i, os.path.join(card_dir, f"card_detail_{i + 1}.png")))
        card_paths.append(dividend_cards.summary_card(
            data, os.path.join(card_dir, "card_summary.png")))
        theme = music.DIVIDEND_THEME
    else:
        card_paths = [
            digest_cards.digest_title_card(data, os.path.join(card_dir, "card_title.png")),
            cards.list_card(data, os.path.join(card_dir, "card_list.png")),
        ]
        for i, p in enumerate(data["picks"]):
            card_paths.append(cards.detail_card(
                data, p, i, os.path.join(card_dir, f"card_detail_{i + 1}.png")))
        card_paths.append(cards.summary_card(data, os.path.join(card_dir, "card_summary.png")))
        theme = music.YUTAI_THEME
    bgm = music.make_bgm(os.path.join(outdir, "bgm.wav"), dur=float(TOTAL), **theme)
    video = os.path.join(outdir, f"{os.path.basename(outdir)}_tiktok_{TOTAL}s_v1.mp4")
    inputs = "".join(f"[{i}:v]fps=30,format=yuv420p[v{i}];" for i in range(len(card_paths)))
    concat = "".join(f"[v{i}]" for i in range(len(card_paths)))
    fc = (f"{inputs}{concat}concat=n={len(card_paths)}:v=1:a=0[v];"
          f"[{len(card_paths)}:a]atrim=0:{TOTAL},afade=t=out:st={TOTAL - 2}:d=2,"
          "aformat=sample_rates=44100:channel_layouts=stereo[a]")
    cmd = ["ffmpeg", "-nostdin", "-y", "-v", "error"]
    for path, dur in zip(card_paths, SEGMENTS):
        cmd += ["-loop", "1", "-t", str(dur), "-i", path]
    cmd += ["-i", bgm, "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
            "-c:a", "aac", "-b:a", "160k", "-t", str(TOTAL), video]
    subprocess.run(cmd, check=True)
    dur = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", video]).decode().strip()
    if not (TOTAL - 0.5 <= float(dur) <= TOTAL + 0.5) or sum(SEGMENTS[:-1]) < 60:
        raise RuntimeError(f"video duration {dur}s is not {TOTAL}s")
    probe = os.path.join(outdir, "probe")
    os.makedirs(probe, exist_ok=True)
    for t in PROBE_TIMES:
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-ss", str(t),
                        "-i", video, "-frames:v", "1", "-q:v", "4",
                        os.path.join(probe, f"frame_{t}s.jpg")], check=True)
    return video


def caption_for(data, kind=None):
    if (kind or edition_kind(data)) == "dividend":
        return dividend_caption(data)
    names = "、".join(p["name"] for p in data["picks"])
    elig = [p["name"] for p in data["picks"] if p.get("eligible_this_year")]
    inelig = [p for p in data["picks"] if not p.get("eligible_this_year")]
    lines = [f"【{data['month_label']}株主優待】おすすめ5選 ダイジェスト",
             f"{data.get('title_hook','')}！買う期限（権利付き最終日）は{data['rights_last_day_label']}まで。",
             names,
             f"フル版は{data['month_label']}の5選動画でチェックしてね。"]
    if elig and inelig:
        lines.append(f"今回買って今回もらえるのは{'、'.join(elig)}の{len(elig)}銘柄。")
        for p in inelig:
            lines.append(f"{p['name']}は{p.get('note','継続保有が必要')}。")
    lines += [guide_common.PROFILE_CTA_LINE,
              "※本動画は銘柄紹介であり投資推奨ではありません。優待内容・条件は各社IRでご確認ください",
              f"#株主優待 #優待株 #{data['month_label']}優待 #日本株 #投資初心者"]
    return chr(10).join(lines)

def youtube_title(data, kind=None):
    if (kind or edition_kind(data)) == "dividend":
        return dividend_youtube_title(data)
    return (f"【{data['month_label']}株主優待】おすすめ5選 ダイジェスト｜"
            f"{data.get('title_hook','')}・買う期限は{data['rights_last_day_label']}まで")

def youtube_description(data, kind=None):
    if (kind or edition_kind(data)) == "dividend":
        return dividend_youtube_description(data)
    lines = [f"{data['month_label']}の株主優待から、個人投資家に人気の5銘柄の要点をまとめたダイジェストです。",
             f"買う期限（権利付き最終日）は{data['rights_last_day_label']}までです。", "",
             "【5銘柄】"]
    for i, p in enumerate(data["picks"], 1):
        lines.append(f"{i}. {p['name']}（{p['code']}）")
        if p.get("conclusion"):
            lines.append(f"結論：{p['conclusion']}")
        for ln in p["detail_lines"]:
            lines.append(f"・{ln}")
        lines.append("")
    for p in data["picks"]:
        if p.get("note"):
            lines.append(f"※{p['name']}：{p['note']}")
    lines += [f"※数値は各社IR・楽天証券トウシル等で確認（{data['checked_date']}時点）。優待は変更される場合があります",
              "※本動画は銘柄紹介であり投資推奨ではありません", "",
              *guide_common.youtube_link_lines(), "",
              f"#株主優待 #優待株 #{data['month_label']}優待 #日本株 #投資初心者 #資産形成 #Shorts"]
    return chr(10).join(lines)

def instagram_caption(data, kind=None):
    if (kind or edition_kind(data)) == "dividend":
        return dividend_instagram_caption(data)
    names = "、".join(p["name"] for p in data["picks"])
    elig = [p["name"] for p in data["picks"] if p.get("eligible_this_year")]
    inelig = [p for p in data["picks"] if not p.get("eligible_this_year")]
    lines = [f"【{data['month_label']}株主優待】おすすめ5選 ダイジェスト", "",
             f"{data.get('title_hook','')}！買う期限は{data['rights_last_day_label']}までだよ。",
             names, "",
             f"各銘柄の詳しい条件は、フル版の{data['month_label']}5選動画でチェックしてね。"]
    if elig and inelig:
        lines.append(f"今回買って今回もらえるのは、{'、'.join(elig)}の{len(elig)}銘柄。")
        for p in inelig:
            lines.append(f"{p['name']}は継続保有が必要だから、将来に向けた仕込み枠だよ。")
    lines += ["", guide_common.PROFILE_CTA_LINE, "",
              "※本動画は銘柄紹介であり投資推奨ではありません。優待は変更される場合があります", "",
              f"#株主優待 #優待株 #{data['month_label']}優待 #日本株 #投資初心者 #資産形成 #お金の勉強"]
    return chr(10).join(lines)

def publish_guide(data, caption, kind=None):
    if (kind or edition_kind(data)) == "dividend":
        return dividend_publish_guide(data, caption)
    base = yutai_main.publish_guide(data, caption)
    base = base.replace(f"【手動公開ガイド】{data['month_label']}株主優待 おすすめ5選",
                        f"【手動公開ガイド】{data['month_label']}株主優待 おすすめ5選 ダイジェスト")
    extra = (f"\n■ YouTube Shorts（同じファイルで投稿可）\n"
             f"タイトル\n{youtube_title(data)}\n\n"
             f"説明文\n{youtube_description(data)}\n\n"
             f"設定: 視聴者層は「子ども向けではない」を選択／改変されたコンテンツ（AI生成）の開示をオン／公開\n"
             f"\n■ Instagramリール（同じファイルで投稿可）\n"
             f"キャプション\n{instagram_caption(data)}\n\n"
             f"設定: カバーは先頭フレーム（タイトルカード）／AIラベルをオン／フィードにもシェアをオン\n")
    return base + extra + guide_common.pinned_comment_section("dividend")


def dividend_caption(data):
    names = "、".join(p["name"] for p in data["picks"])
    lines = ["【高配当株5選 ダイジェスト】",
             f"{digest_cards.dividend_hook(data)}！{data['list_subtitle']}（{data['yield_basis_label']}）",
             data.get("title_purpose", ""),
             names,
             "フル版は高配当株5選の動画でチェックしてね。",
             guide_common.PROFILE_CTA_LINE,
             "※配当利回りは株価により変動します",
             "※配当は会社予想を含み、変更・減配される場合があります",
             "※本動画は銘柄紹介であり投資推奨ではありません。配当内容・条件は各社IRでご確認ください",
             "#高配当株 #配当金 #日本株 #NISA #投資初心者"]
    return chr(10).join(lines)


def dividend_youtube_title(data):
    return (f"【高配当株5選 ダイジェスト】{digest_cards.dividend_hook(data)}"
            f"｜{data['list_subtitle']}")


def dividend_youtube_description(data):
    lines = [data.get("title_purpose", ""),
             f"{digest_cards.dividend_hook(data)}。{data['list_subtitle']}です。",
             f"配当利回りは{data['yield_basis_label']}で、株価により変動します。", "",
             "【5銘柄】"]
    for i, p in enumerate(data["picks"], 1):
        lines.append(f"{i}. {p['name']}（{p['code']}）利回り{p['yield_pct']:g}%"
                     f"・年間配当{p['annual_dividend_label']}・100株で{p['min_investment_label']}")
        if p.get("conclusion"):
            lines.append(f"結論：{p['conclusion']}")
        for ln in p["point_lines"]:
            lines.append(f"・{ln}")
        lines.append("")
    lines += ["※配当は会社予想を含み、変更・減配される場合があります",
              "※本動画は銘柄紹介であり投資推奨ではありません", "",
              *guide_common.youtube_link_lines(), "",
              "#高配当株 #配当金 #日本株 #NISA #資産形成 #Shorts"]
    return chr(10).join(lines)


def dividend_instagram_caption(data):
    names = "、".join(p["name"] for p in data["picks"])
    lines = ["【高配当株5選 ダイジェスト】", "",
             f"{digest_cards.dividend_hook(data)}！{data['list_subtitle']}だよ。",
             data.get("title_purpose", ""),
             names, "",
             "各銘柄の詳しい条件は、フル版の高配当株5選動画でチェックしてね。",
             f"配当利回りは{data['yield_basis_label']}で、株価により変動するよ。", "",
             guide_common.PROFILE_CTA_LINE, "",
             "※本動画は銘柄紹介であり投資推奨ではありません。配当は変更・減配される場合があります", "",
             "#高配当株 #配当金 #日本株 #NISA #資産形成 #お金の勉強"]
    return chr(10).join(lines)


def dividend_publish_guide(data, caption):
    lines = ["【手動公開ガイド】高配当株 おすすめ5選 ダイジェスト", "",
             "■ TikTok", "キャプション（そのままコピーして貼り付け）", caption, "",
             "投稿設定",
             "公開範囲: 全員に公開",
             "カバー: 動画の先頭フレーム（タイトルカード）を選択",
             "コメント: 許可する",
             "Duet / Stitch: 許可する（拡散用）",
             "AI生成コンテンツのラベル: オン（自動生成した動画のため）",
             "音楽: 動画内のオリジナルBGMのまま（TikTok側の曲は追加しない）", "",
             "■ YouTube Shorts（同じファイルで投稿可）", "タイトル",
             dividend_youtube_title(data), "", "説明文",
             dividend_youtube_description(data), "",
             "設定: 視聴者層は「子ども向けではない」を選択／改変されたコンテンツ（AI生成）の開示をオン／公開", "",
             "■ Instagramリール（同じファイルで投稿可）", "キャプション",
             dividend_instagram_caption(data), "",
             "設定: カバーは先頭フレーム（タイトルカード）／AIラベルをオン／フィードにもシェアをオン", "",
             "■ 投稿前チェック",
             f"ファクトチェック済み（{data['checked_date']}時点）",
             f"配当利回りの基準: {data['yield_basis_label']}",
             "probe/ の確認用フレームで全カードを目視確認すること"]
    return chr(10).join(lines) + chr(10) + guide_common.pinned_comment_section("dividend")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", help="data/picks_YYYY-MM.json or data/dividend_YYYY-MM.json; "
                                   "default: newest monthly edition")
    ap.add_argument("--date", default=date.today().isoformat(),
                    help="digest date YYYY-MM-DD (post date, default today)")
    ap.add_argument("--outdir", help="output directory (default: output/digest-<date>); "
                                     "use a test dir for trial builds")
    ap.add_argument("--check-only", action="store_true",
                    help="load data and run the fact-check gate only; build nothing")
    args = ap.parse_args()
    if args.file:
        data_path = os.path.join(ROOT, args.file)
        with open(data_path, encoding="utf-8") as f:
            data = json.load(f)
        source = os.path.basename(data_path)
    else:
        data_path, data = newest_monthly()
        if data is None:
            print("no monthly picks file in data/")
            return 1
        source = os.path.basename(data_path)

    kind = edition_kind(data, source)
    if kind == "dividend":
        errors = dividend_factcheck.check(data) + dividend_gate(data)
    else:
        errors = factcheck.check(data) + detail_gate(data)
    if errors:
        print("FACT-CHECK FAILED:")
        for e in errors:
            print(" -", e)
        return 1
    print(f"fact-check OK (digest source: {source}, kind: {kind}, "
          f"checked {data['checked_date']})")
    if args.check_only:
        print("check-only: data loading and fact-check gate passed; nothing built")
        return 0

    if args.outdir:
        outdir = args.outdir if os.path.isabs(args.outdir) else os.path.join(ROOT, args.outdir)
    else:
        outdir = os.path.join(ROOT, "output", f"digest-{args.date}")
    os.makedirs(outdir, exist_ok=True)
    video = build_video(data, outdir, kind)
    caption = caption_for(data, kind)
    package = {"series": "digest", "source_edition": source, "source_kind": kind,
               "month_label": data.get("month_label") or data.get("title_label"),
               "video": video,
               "caption": caption, "duration_sec": TOTAL,
               "summary_start_sec": sum(SEGMENTS[:-1]), "fact_check": "passed",
               "probe_frames": os.path.join(outdir, "probe")}
    print(f"video built: {video}")
    with open(os.path.join(outdir, "post_package.json"), "w", encoding="utf-8") as f:
        json.dump(package, f, ensure_ascii=False, indent=2)
    guide_path = os.path.join(outdir, "publish_guide.txt")
    with open(guide_path, "w", encoding="utf-8") as f:
        f.write(publish_guide(data, caption, kind))
    print(f"publish guide: {guide_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
