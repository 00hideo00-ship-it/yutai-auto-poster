#!/usr/bin/env python3
"""Weekly rights-date calendar video (71s, orange x cream, badge「今週」).

Structure: title (8s) -> notice / stock cards -> preview -> summary (11s)
= 71s. The summary card starts at 60s (Hide's rule, 2026-12-05): the
title, notice/stock and preview cards total 60s before it, so the total
grows past 61s instead of pulling the summary earlier.
BGM: G major, ~112 BPM (music.CALENDAR_THEME).
No posting here: Hide publishes manually, same as the other series.
Usage:
  python3 src/calendar_main.py                        # newest data/calendar_*.json
  python3 src/calendar_main.py --file data/calendar_2026-11-16.json
"""
import argparse, glob, json, os, subprocess, sys
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import calendar_factcheck, calendar_cards, guide_common, music  # noqa: E402

SEGMENTS = [8, 14, 13, 13, 12, 11]  # title 8, card2 14, card3 13, card4 13, preview 12, summary 11 = 71s; summary starts at 60s
TOTAL = sum(SEGMENTS)


def build_video(data, outdir):
    card_paths = calendar_cards.build_all(data, os.path.join(outdir, "cards"))
    if len(card_paths) != len(SEGMENTS):
        raise RuntimeError(
            f"expected {len(SEGMENTS)} cards for {TOTAL}s, got {len(card_paths)}")
    theme = music.CALENDAR_THEME
    bgm = music.make_bgm(os.path.join(outdir, "bgm.wav"), dur=float(TOTAL),
                         bpm=theme["bpm"], chords=theme["chords"], melody=theme["melody"])
    video = os.path.join(outdir, "video.mp4")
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
    if not (61.0 <= float(dur) <= 75.0):
        raise RuntimeError(f"video duration {dur}s is not in 61-75s")
    probe = os.path.join(outdir, "probe")
    os.makedirs(probe, exist_ok=True)
    # title 4s, notice 15s, stocks 28/41s, preview 54s, summary 65s
    for t in (4, 15, 28, 41, 54, 65):
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-ss", str(t),
                        "-i", video, "-frames:v", "1", "-q:v", "4",
                        os.path.join(probe, f"frame_{t}s.jpg")], check=True)
    return video


def caption_for(data):
    names = "・".join(f"{p['name']}({p['code']})" for p in data["picks"])
    lines = [f"【今週の権利確定日カレンダー】{data['week_label']}"]
    if data.get("caption_intro"):
        lines += data["caption_intro"]
    elif data.get("no_rights_this_week"):
        lines.append("今週は準備の週です！"
                     f"本番の買う期限は{data['picks'][0]['rights_label']}です")
    else:
        lines.append(f"買う期限は{data['picks'][0]['rights_label']}！")
    if data.get("holiday_note"):
        lines.append(data["holiday_note"])
    lines.append(names)
    lines.append(data["next_week"].get(
        "caption_line", f"次回の予告：{data['next_week']['rights_label']}は月末組が本番"))
    lines.append(guide_common.PROFILE_CTA_LINE)
    lines.append("※本動画は銘柄紹介であり投資推奨ではありません。優待内容・条件は各社IRでご確認ください")
    lines.append("#株主優待 #権利確定日 #日本株 #投資初心者 #優待株")
    return "\n".join(lines)


def _short_label(pick):
    d = date.fromisoformat(pick["rights_date"])
    return f"{d.month}/{d.day}({'月火水木金土日'[d.weekday()]})"


def shorts_title(data):
    if data.get("shorts_title"):
        return data["shorts_title"]
    if data.get("no_rights_this_week"):
        hook = data.get("shorts_hook", "優待・配当の期限をチェック")
        return ("【株主優待カレンダー】今週は準備の週！"
                f"本番は{_short_label(data['picks'][0])}｜{hook}")
    hook = data.get("shorts_hook", "優待・配当の期限をチェック")
    return (f"【今週の権利確定日カレンダー】{data['picks'][0]['rights_label']}までに買えば優待ゲット！"
            f"{hook}")


def shorts_description(data, caption):
    lines = []
    purpose = data.get("purpose_line")
    if purpose:
        lines.append("".join(purpose) if isinstance(purpose, list) else purpose)
        lines.append("")
    if data.get("description_intro"):
        lines += data["description_intro"]
        lines.append("")
    elif data.get("no_rights_this_week"):
        lines.append(f"今週（{data['week_label']}）は準備の週です。")
        lines.append(f"本番の買う期限は{data['picks'][0]['rights_label']}15:30まで（12月末組）です。")
        lines.append("")
    else:
        lines.append(f"今週（{data['week_label']}）の買う期限は{data['picks'][0]['rights_label']}15:30までです。")
        lines.append("")
    for p in data["picks"]:
        lines.append(f"■ {p['name']}（{p['code']}・東証）　買う期限 {p['rights_label']}")
        lines.append(f"・優待：{'／'.join(p['benefit_lines'])}")
        lines.append(f"・配当：{p['dividend_line']}")
        lines.append(f"・最低投資：{p['min_investment_label']}（{p['price_date_label']} {p['price_yen']:,}円）")
        lines.append("")
    if data.get("holiday_note"):
        lines.append(data["holiday_note"])
        lines.append("")
    nw = data["next_week"]
    lines.append(f"■ {nw['header']}：{nw['rights_label']} 買う期限")
    for item in nw["items"]:
        lines.append(f"・{item['name']}（{item['code']}）：{item['line']}")
    for note in nw.get("notes", []):
        lines.append(note)
    lines.append("")
    lines.append(f"※株価は{p['price_date_label']}で確認。優待内容・配当は変更される場合があります")
    lines.append("※本動画は銘柄紹介であり投資推奨ではありません")
    lines.append("")
    lines += guide_common.youtube_link_lines()
    lines.append("")
    lines.append("#株主優待 #権利確定日 #日本株 #投資初心者 #資産形成 #Shorts")
    return "\n".join(lines)


def reels_caption(data, caption):
    names = "・".join(f"{p['name']}({p['code']})" for p in data["picks"])
    lines = ["【今週の権利確定日カレンダー】",
             ""]
    purpose = data.get("purpose_line")
    if purpose:
        lines.append("".join(purpose) if isinstance(purpose, list) else purpose)
        lines.append("")
    if data.get("caption_intro"):
        lines += data["caption_intro"]
    elif data.get("no_rights_this_week"):
        lines.append("今週は準備の週です！"
                     f"本番の買う期限は{data['picks'][0]['rights_label']}です")
    else:
        lines.append(f"買う期限は{data['picks'][0]['rights_label']}！")
    if data.get("holiday_note"):
        lines.append(data["holiday_note"])
    lines.append("")
    lines.append(names)
    lines.append("")
    for p in data["picks"]:
        lines.append(f"{p['name']}：{p['benefit_lines'][0]}／{p['dividend_line']}／{p['min_investment_label']}")
    lines.append("")
    lines.append(data["next_week"].get("caption_line", ""))
    lines.append("")
    lines.append(guide_common.PROFILE_CTA_LINE)
    lines.append("")
    lines.append("※本動画は銘柄紹介であり投資推奨ではありません。優待内容・条件は各社IRでご確認ください")
    lines.append("")
    lines.append("#株主優待 #権利確定日 #日本株 #投資初心者 #資産形成 #お金の勉強")
    return "\n".join(lines)


def publish_guide(data, caption):
    lines = []
    for p in data["picks"]:
        lines.append(f"{p['rights_label']} {p['name']}({p['code']})："
                     f"{p['benefit_lines'][0]}／{p['dividend_line']}／{p['min_investment_label']}")
    nw_lines = []
    for item in data["next_week"]["items"]:
        nw_lines.append(f"{item['name']}({item['code']})：{item['line']}")
    also_lines = []
    for item in data.get("also_this_week", []):
        also_lines.append(f"{item['name']}({item['code']})：{item['line']} — {item.get('note', '')}")
    guide = (f"【手動公開ガイド】今週の権利確定日カレンダー（{data['week_label']}）\n"
             f"投稿予定：TikTok 月曜20:00（{data['week_start']}）\n")
    if data.get("guide_intro"):
        guide += ("\n■ 今週について\n" + "\n".join(data["guide_intro"]) +
                  "\n\n■ 対象銘柄（次の買う期限）\n" + "\n".join(lines))
    elif data.get("no_rights_this_week"):
        guide += (f"\n■ 今週について\n"
                  f"今週（{data['week_label']}）は準備の週です。\n"
                  f"本番の買う期限は{data['picks'][0]['rights_label']}15:30まで（12月末組）です。\n"
                  f"\n■ 対象銘柄（本番の買う期限 {data['picks'][0]['rights_label']}）\n" + "\n".join(lines))
    else:
        guide += ("\n■ 対象銘柄（今週）\n" + "\n".join(lines))
    if also_lines:
        guide += ("\n\n■ 今週のその他（動画では紹介しきれなかった銘柄）\n" + "\n".join(also_lines))
    guide += (f"\n\n■ {data['next_week']['header']}（{data['next_week']['rights_label']} 買う期限）\n"
              + "\n".join(nw_lines) +
              f"\n\n■ TikTok\nキャプション（そのままコピーして貼り付け）\n{caption}\n"
              f"\n投稿設定\n"
              f"公開範囲: 全員に公開\n"
              f"カバー: 動画の先頭フレーム（タイトルカード）を選択\n"
              f"コメント: 許可する\n"
              f"Duet / Stitch: 許可する（拡散用）\n"
              f"AI生成コンテンツのラベル: オン（自動生成した動画のため）\n"
              f"音楽: 動画内のオリジナルBGMのまま（TikTok側の曲は追加しない）\n"
              f"\n■ YouTube Shorts（同じファイルで投稿可）\n"
              f"タイトル\n{shorts_title(data)}\n"
              f"\n説明文\n{shorts_description(data, caption)}\n"
              f"\n設定: 視聴者層は「子ども向けではない」を選択／改変されたコンテンツ（AI生成）の開示をオン／公開\n"
              f"\n■ Instagramリール（同じファイルで投稿可）\n"
              f"キャプション\n{reels_caption(data, caption)}\n"
              f"\n設定: カバーは先頭フレーム（タイトルカード）／AIラベルをオン／フィードにもシェアをオン\n"
              f"\n■ 投稿前チェック\n"
              f"ファクトチェック済み（{data['checked_date']}時点）\n")
    if data.get("guide_intro"):
        guide += ("今週：年末年始（12月末組の期限は12/28で終了）\n"
                  f"買う期限（次）: {data['picks'][0]['rights_label']}と{data['next_week']['rights_label']}\n")
    elif data.get("no_rights_this_week"):
        guide += (f"今週：準備の週\n"
                  f"買う期限（本番）: {data['picks'][0]['rights_label']}\n"
                  f"買う期限（{data['next_week']['header']}）: {data['next_week']['rights_label']}\n")
    else:
        guide += (f"買う期限（今週）: {data['picks'][0]['rights_label']}\n"
                  f"買う期限（{data['next_week']['header']}）: {data['next_week']['rights_label']}\n")
    if data.get("holiday_note"):
        guide += f"注意: {data['holiday_note']}\n"
    guide += guide_common.pinned_comment_section("standard")
    return guide


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", help="data/calendar_YYYY-MM-DD.json; default: newest")
    args = ap.parse_args()

    if args.file:
        data_path = os.path.join(ROOT, args.file)
    else:
        files = sorted(glob.glob(os.path.join(ROOT, "data", "calendar_*.json")))
        if not files:
            print("no calendar file in data/; add a fact-checked calendar_YYYY-MM-DD.json first")
            return 1
        data_path = files[-1]
    with open(data_path, encoding="utf-8") as f:
        data = json.load(f)
    tag = os.path.basename(data_path)[len("calendar_"):-len(".json")]  # e.g. 2026-11-16

    errors = calendar_factcheck.check(data)
    if errors:
        print("FACT-CHECK FAILED:")
        for e in errors:
            print(" -", e)
        return 1
    print(f"fact-check OK (calendar {tag}, checked {data['checked_date']})")

    outdir = os.path.join(ROOT, "output", f"calendar-{tag}")
    os.makedirs(outdir, exist_ok=True)
    video = build_video(data, outdir)
    caption = caption_for(data)
    package = {"series": "calendar", "tag": tag, "video": video,
               "caption": caption, "duration_sec": TOTAL, "fact_check": "passed",
               "probe_frames": os.path.join(outdir, "probe")}
    print(f"video built: {video}")
    with open(os.path.join(outdir, "post_package.json"), "w", encoding="utf-8") as f:
        json.dump(package, f, ensure_ascii=False, indent=2)
    print(f"package: {os.path.join(outdir, 'post_package.json')}")
    guide_path = os.path.join(outdir, "publish_guide.txt")
    with open(guide_path, "w", encoding="utf-8") as f:
        f.write(publish_guide(data, caption))
    print(f"publish guide: {guide_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
