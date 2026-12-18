#!/usr/bin/env python3
"""61-second video for the weekly bargain series (stocks that fell sharply
this week, Fri 20:00 post).

First edition: week of 2026-11-16 to 2026-11-20. The Nikkei fell 7.7% in
the week as US AI stocks sold off after the Anthropic IPO. The v1 picks
were AI/semiconductor names; Hide then ordered AI-related stocks excluded
(2026-11-20, outlook too uncertain), so v2 re-selected 5 non-AI names
(3 megabanks, Fanuc, Mitsubishi Heavy) whose latest earnings all raised
forecasts, so the drop is a market adjustment, not a company problem.
Display text that depends on the selection (title-card line 3, caption /
description / Instagram intros, hashtags, excluded-names note) is read
from the data file, with the v1 wording as defaults.
Structure (61s): title 6s, list 7s, stock cards 5 x 7s, summary 13s.
Crimson x charcoal cards, badge, driving A-minor BGM at 132 BPM
(BARGAIN_THEME). No posting; Hide publishes manually.
Usage:
  python3 src/bargain_main.py --file data/bargain_2026-11-20.json
"""
import argparse
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import bargain_factcheck
import bargain_cards
import guide_common
import music

def segments_for(data):
    """Title 6s + list 7s + detail cards + summary 11s.

    Hide's rule (2026-12-05): the summary card must start at 60s or later,
    so detail cards are lengthened (10s each for 5 picks -> summary starts
    at 63s, total 74s) instead of pulling the summary before 60s.
    """
    n = len(data["picks"])
    detail = max(10, -(-47 // n))  # 13 + detail*n >= 60
    return [6, 7] + [detail] * n + [11]
LANDING_URL = ("https://muse.ai/s/tou-zi-da-hao-ki-shou-kemin-pezi-xop6xzxuxsng8w8/"
               "k3ru9cej7TKfxuaIdLAMDCxtN-lr54HyOVmqpbWFP2s")
VIDEO_NAME = "bargain-2026-11-20_tiktok_61s_v1.mp4"


def _fmt_yen(v):
    if float(v) == int(v):
        return "{:,}円".format(int(v))
    return "{:,}円".format(v)


def build_video(data, outdir, video_name=None):
    card_paths = bargain_cards.build_all_long(data, os.path.join(outdir, "cards"))
    segments = segments_for(data)
    total = sum(segments)
    bgm = music.make_bgm(os.path.join(outdir, "bgm.wav"), dur=float(total), **music.BARGAIN_THEME)
    video = os.path.join(outdir, video_name or VIDEO_NAME)
    inputs = "".join("[{0}:v]fps=30,format=yuv420p[v{0}];".format(i) for i in range(len(card_paths)))
    concat = "".join("[v{0}]".format(i) for i in range(len(card_paths)))
    fc = (inputs + concat + "concat=n={0}:v=1:a=0[v];".format(len(card_paths))
          + "[{0}:a]atrim=0:{1},afade=t=out:st={2}:d=2,".format(len(card_paths), total, total - 2)
          + "aformat=sample_rates=44100:channel_layouts=stereo[a]")
    cmd = ["ffmpeg", "-nostdin", "-y", "-v", "error"]
    for path, dur in zip(card_paths, segments):
        cmd += ["-loop", "1", "-t", str(dur), "-i", path]
    cmd += ["-i", bgm, "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
            "-c:a", "aac", "-b:a", "160k", "-t", str(total), video]
    subprocess.run(cmd, check=True)
    dur = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", video]).decode().strip()
    if not (total - 0.5 <= float(dur) <= total + 0.5) or sum(segments[:-1]) < 60:
        raise RuntimeError("video duration {0}s / summary start {1}s violates rules".format(dur, sum(segments[:-1])))
    probe = os.path.join(outdir, "probe")
    os.makedirs(probe, exist_ok=True)
    starts = [sum(segments[:i]) for i in range(len(segments))]
    probe_times = [starts[i] + segments[i] // 2 for i in range(len(segments))]
    for t in probe_times:
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-ss", str(t),
                        "-i", video, "-frames:v", "1", "-q:v", "4",
                        os.path.join(probe, "frame_{0}s.jpg".format(t))], check=True)
    return video


def _market_direction(m):
    """(sign-formatted pct, yen direction, arrow) for a rising or falling week."""
    direction = "円高" if m["weekly_change_yen"] >= 0 else "円安"
    arrow = "📈" if m["weekly_change_pct"] >= 0 else "📉"
    return direction, arrow


def _fmt_date_jp(iso):
    y, mo, d = iso.split("-")
    return "{0}年{1}月{2}日".format(int(y), int(mo), int(d))


def caption_for(data):
    m = data["market"]
    direction, arrow = _market_direction(m)
    lines = []
    # Hide's rule (2026-12-17): lead with an amount / fall-rate / stock-name
    # hook; never put the Nikkei move first.
    if data.get("hook_title"):
        lines.append(data["hook_title"])
        lines.append("日経平均は1週間で{0:+}%・{1:,.0f}{2}{3}".format(
            m["weekly_change_pct"], abs(m["weekly_change_yen"]), direction, arrow))
    else:
        lines.append("【{0}】日経平均が1週間で{1:+}%・{2:,.0f}{3}{4}".format(
            data["title_label"], m["weekly_change_pct"], abs(m["weekly_change_yen"]),
            direction, arrow))
    lines.append(data.get("caption_intro",
                          "米AI株安の波及でAI・半導体株が軒並み急落。でも紹介する5銘柄は、"
                          "10月末〜11月の決算でそろって好業績を示した銘柄ばかりです"))
    for p in data["picks"]:
        lines.append("{0}位 {1} {2}%（{3}→{4}）".format(
            p["rank"], p["name"], p["weekly_change_pct"],
            _fmt_yen(p["prev_close"]), _fmt_yen(p["close"])))
    lines.append(guide_common.PROFILE_CTA_LINE)
    lines.append("※本動画は銘柄紹介であり投資推奨ではありません。"
                 "株価はさらに下落する場合があります")
    lines.append(data.get("hashtags",
                          "#日本株 #半導体株 #AI株 #株 #投資初心者 #資産形成 #お金の勉強"))
    return "\n".join(lines)


def youtube_title(data):
    if data.get("hook_title"):
        return data["hook_title"]
    m = data["market"]
    direction, _ = _market_direction(m)
    tail = data.get("youtube_title_tail",
                    "AI株急落でも決算は好調な{0}銘柄").format(len(data["picks"]))
    return "【{0}】日経平均が週間{1:+}%・{2:,.0f}{3}｜{4}".format(
        data["title_label"], m["weekly_change_pct"],
        abs(m["weekly_change_yen"]), direction, tail)


def youtube_description(data):
    m = data["market"]
    parts = []
    lead = data.get("youtube_lead",
                    "紹介する{0}銘柄は、いずれも10月末〜11月の決算で上方修正や好調な見通しを発表した銘柄で、"
                    "今週の下げは市場全体の調整によるものです。".format(len(data["picks"])))
    parts.append("{0}、{1}は{2}から{3}へ、1週間で{4}%{5}しました。{6}。"
                 "{7}\n".format(
                     data["week_label"], m["index"], m["prev_close_label"],
                     m["close_label"], abs(m["weekly_change_pct"]),
                     "上昇" if m["weekly_change_pct"] >= 0 else "下落",
                     m["context"], lead))
    prev_d = m["prev_close_label"].split("終値")[0] + "終値"
    close_d = m["close_label"].split("終値")[0] + "終値"
    for p in data["picks"]:
        parts.append(
            "■ {0}位 {1}（{2}・{3}）　週間 {4}%\n".format(
                p["rank"], p["name"], p["code"], p["market"], p["weekly_change_pct"])
            + "・株価：{0}（{1}）→ {2}（{3}）、100株で{4}\n".format(
                _fmt_yen(p["prev_close"]), prev_d,
                _fmt_yen(p["close"]), close_d, p["min_investment_label"])
            + "・事業：{0}\n".format(p["business_line"])
            + "・下落の理由：{0}\n".format("／".join(p["reason_lines"]))
            + "・注意点：{0}\n".format("／".join(p["caution_lines"])))
    parts.append(
        "※株価は{0}で確認。"
        "決算内容は各社の決算短信・開示資料で確認（{1}時点）。"
        "株価・業績は変わる場合があります\n".format(
            data.get("price_source_label", "Yahoo Finance（終値）"),
            data["checked_date"])
        + "※本動画は銘柄紹介であり投資推奨ではありません\n\n"
        + guide_common.youtube_link_block() + "\n\n"
        + data.get("hashtags",
                   "#日本株 #半導体株 #AI株 #株 #投資初心者 #資産形成 #お金の勉強") + " #Shorts")
    return "\n".join(parts)


def instagram_caption(data):
    m = data["market"]
    direction, arrow = _market_direction(m)
    lines = []
    if data.get("hook_title"):
        lines.append(data["hook_title"] + "\n")
    else:
        lines.append("【{0}】\n".format(data["title_label"]))
    lines.append("日経平均が1週間で{0:+}%・{1:,.0f}{2}になった今週{3}\n".format(
        m["weekly_change_pct"], abs(m["weekly_change_yen"]), direction, arrow))
    lines.append(data.get("ig_intro",
                          "米AI株安の波及で、AI・半導体株が軒並み下がりました。\n"
                          "でも紹介する5銘柄は、10月末〜11月の決算でそろって好業績を示した銘柄ばかり。\n"
                          "下げた理由と注意点をまとめました。\n"))
    for p in data["picks"]:
        lines.append("{0}位 {1} {2}%".format(p["rank"], p["name"], p["weekly_change_pct"]))
    lines.append("\n" + guide_common.PROFILE_CTA_LINE)
    lines.append("※本動画は銘柄紹介であり投資推奨ではありません。"
                 "株価はさらに下落する場合があります\n")
    lines.append(data.get("hashtags",
                          "#日本株 #半導体株 #AI株 #株 #投資初心者 #資産形成 #お金の勉強"))
    return "\n".join(lines)


def publish_guide(data, caption):
    date_jp = _fmt_date_jp(data["checked_date"])
    return (
        "【手動公開ガイド】{0}（{1}秒版・{2}作成{3}）\n".format(
            data["title_label"], sum(segments_for(data)), date_jp, data.get("guide_suffix", ""))
        + "投稿予定：TikTok 金曜20:00（{0}）／投稿は夕方〜夜（20時前後）がおすすめです\n".format(date_jp)
        + "\n■ TikTok\nキャプション（そのままコピーして貼り付け）\n" + caption + "\n"
        + "\n投稿設定\n"
        + "公開範囲: 全員に公開\n"
        + "カバー: 動画の先頭フレーム（タイトルカード）を選択\n"
        + "コメント: 許可する\n"
        + "Duet / Stitch: 許可する（拡散用）\n"
        + "AI生成コンテンツのラベル: オン（自動生成した動画のため）\n"
        + "音楽: 動画内のオリジナルBGMのまま（TikTok側の曲は追加しない）\n"
        + "\n■ YouTube Shorts（同じファイルで投稿可）\n"
        + "タイトル\n" + youtube_title(data) + "\n"
        + "\n説明文\n" + youtube_description(data) + "\n"
        + "\n設定: 視聴者層は「子ども向けではない」を選択／改変されたコンテンツ（AI生成）の開示をオン／公開\n"
        + "\n■ Instagramリール（同じファイルで投稿可）\n"
        + "キャプション\n" + instagram_caption(data) + "\n"
        + "\n設定: カバーは先頭フレーム（タイトルカード）／AIラベルをオン／フィードにもシェアをオン\n"
        + "\n■ 投稿前チェック\n"
        + "ファクトチェック済み（{0}時点）\n".format(data["checked_date"])
        + "出典: 各銘柄の決算短信・開示資料、{0}、日本経済新聞（日経平均終値）、ロイター（市場全体の動き）\n".format(
            data.get("price_source_label", "Yahoo Finance（株価）"))
        + "注意: 本動画は銘柄紹介であり投資推奨ではありません。株価はさらに下落する場合があります。\n"
        + data.get("excluded_note",
                   "ソフトバンクグループ（9984）は11月10日の中間期決算で7,680億円の純損失を発表しており、"
                   "今週の下げに決算要因が含まれるため選定から外しました") + "\n"
        + guide_common.pinned_comment_section("standard")
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default="data/bargain_2026-11-20.json")
    ap.add_argument("--video-name", default=None,
                    help="output video filename (default: VIDEO_NAME constant)")
    ap.add_argument("--guide-name", default="publish_guide.txt",
                    help="publish guide filename in the output dir")
    args = ap.parse_args()

    data_path = os.path.join(ROOT, args.file)
    with open(data_path, encoding="utf-8") as f:
        data = json.load(f)
    tag = os.path.basename(data_path)[len("bargain_"):-len(".json")]

    errors = bargain_factcheck.check(data)
    if errors:
        print("FACT-CHECK FAILED:")
        for e in errors:
            print(" -", e)
        return 1
    print("fact-check OK (bargain {0} picks, checked {1})".format(
        len(data["picks"]), data["checked_date"]))

    outdir = os.path.join(ROOT, "output", "bargain-{0}".format(tag))
    os.makedirs(outdir, exist_ok=True)
    video = build_video(data, outdir, video_name=args.video_name)
    caption = caption_for(data)
    package = {"series": "bargain", "tag": tag, "video": video,
               "caption": caption, "duration_sec": sum(segments_for(data)), "fact_check": "passed",
               "probe_frames": os.path.join(outdir, "probe")}
    print("video built: {0}".format(video))
    with open(os.path.join(outdir, "post_package.json"), "w", encoding="utf-8") as f:
        json.dump(package, f, ensure_ascii=False, indent=2)
    guide_path = os.path.join(outdir, args.guide_name)
    with open(guide_path, "w", encoding="utf-8") as f:
        f.write(publish_guide(data, caption))
    print("publish guide: {0}".format(guide_path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
