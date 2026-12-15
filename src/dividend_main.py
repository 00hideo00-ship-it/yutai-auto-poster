#!/usr/bin/env python3
"""High-dividend stock short-video pipeline (sister series to main.py).
dividend JSON -> fact-check gate -> pop cards -> BGM -> 30s TikTok video ->
review frames -> post_package.json + publish_guide.txt. No posting here:
Hide publishes manually, same as the yutai series' current operation.
Usage:
  python3 src/dividend_main.py                      # newest data/dividend_*.json
  python3 src/dividend_main.py --file data/dividend_2026-11.json
"""
import argparse, glob, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import dividend_factcheck, dividend_cards, music  # noqa: E402

SEGMENTS = [3, 9, 9, 9]  # title, list, points, summary = 30s total


def build_video(data, outdir):
    card_paths = dividend_cards.build_all(data, os.path.join(outdir, "cards"))
    bgm = music.make_bgm(os.path.join(outdir, "bgm.wav"), dur=30.0, **music.DIVIDEND_THEME)
    video = os.path.join(outdir, "video.mp4")
    inputs = "".join(f"[{i}:v]fps=30,format=yuv420p[v{i}];" for i in range(len(card_paths)))
    concat = "".join(f"[v{i}]" for i in range(len(card_paths)))
    fc = (f"{inputs}{concat}concat=n={len(card_paths)}:v=1:a=0[v];"
          f"[{len(card_paths)}:a]atrim=0:30,afade=t=out:st=28:d=2,"
          "aformat=sample_rates=44100:channel_layouts=stereo[a]")
    cmd = ["ffmpeg", "-nostdin", "-y", "-v", "error"]
    for path, dur in zip(card_paths, SEGMENTS):
        cmd += ["-loop", "1", "-t", str(dur), "-i", path]
    cmd += ["-i", bgm, "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
            "-c:a", "aac", "-b:a", "160k", "-t", "30", video]
    subprocess.run(cmd, check=True)
    dur = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", video]).decode().strip()
    if not (29.5 <= float(dur) <= 30.5):
        raise RuntimeError(f"video duration {dur}s is not 30s")
    probe = os.path.join(outdir, "probe")
    os.makedirs(probe, exist_ok=True)
    for t in (1, 7, 16, 25):
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-ss", str(t),
                        "-i", video, "-frames:v", "1", "-q:v", "4",
                        os.path.join(probe, f"frame_{t}s.jpg")], check=True)
    return video


def caption_for(data):
    names = "、".join(p["name"] for p in data["picks"])
    cheapest = min(data["picks"], key=lambda p: p["min_investment_yen"])
    return (f"【高配当株5選】{data['list_subtitle']}！{cheapest['name']}は{cheapest['min_investment_label']}から\n"
            f"{data.get('title_purpose', '')}\n"
            f"{names}\n"
            f"※配当利回りは株価により変動します（{data['yield_basis_label']}）\n"
            f"※配当は会社予想を含み、変更・減配される場合があります\n"
            f"※本動画は銘柄紹介であり投資推奨ではありません。配当内容・条件は各社IRでご確認ください\n"
            f"#高配当株 #配当金 #日本株 #NISA #投資初心者")


def publish_guide(data, caption):
    checked = max(p["checked_date"] for p in data["picks"])
    cheapest = min(data["picks"], key=lambda p: p["min_investment_yen"])
    yt_title = (f"高配当株5選｜{data['list_subtitle']}・{cheapest['min_investment_label']}から買える"
                f"{cheapest['name']}も")
    detail = "\n".join(
        f"■ {p['name']}（{p['code']}）利回り{p['yield_pct']}%・年間配当{p['annual_dividend_label']}"
        f"・100株で{p['min_investment_label']}\n　{p.get('conclusion', '')}"
        for p in data["picks"])
    yt_desc = (f"{data.get('title_purpose', '')}\n\n{detail}\n\n"
               f"※配当利回りは{data['yield_basis_label']}で、株価により変動します\n"
               f"※配当は会社予想を含み、変更・減配される場合があります\n"
               f"※本動画は銘柄紹介であり投資推奨ではありません\n\n"
               f"▼お役立ちリンク集（SNSまとめ）\n"
               f"https://muse.ai/s/tou-zi-da-hao-ki-shou-kemin-pezi-xop6xzxuxsng8w8/k3ru9cej7TKfxuaIdLAMDCxtN-lr54HyOVmqpbWFP2s\n"
               f"▼TikTok\nhttps://www.tiktok.com/@toushi_daisuki\n"
               f"▼Instagram\nhttps://www.instagram.com/toushi_daisuki_\n\n"
               f"#高配当株 #配当金 #日本株 #NISA #資産形成 #Shorts")
    ig_caption = caption.replace("#高配当株 #配当金 #日本株 #NISA #投資初心者",
                                 "#高配当株 #配当金 #日本株 #NISA #資産形成 #お金の勉強")
    return (f"【手動公開ガイド】高配当株 おすすめ5選\n"
            f"\n■ TikTok\nキャプション（そのままコピーして貼り付け）\n{caption}\n"
            f"\n投稿設定\n"
            f"公開範囲: 全員に公開\n"
            f"カバー: 動画の先頭フレーム（タイトルカード）を選択\n"
            f"コメント: 許可する\n"
            f"Duet / Stitch: 許可する（拡散用）\n"
            f"AI生成コンテンツのラベル: オン（自動生成した動画のため）\n"
            f"音楽: 動画内のオリジナルBGMのまま（TikTok側の曲は追加しない）\n"
            f"\n■ YouTube Shorts（同じファイルで投稿可）\nタイトル\n{yt_title}\n"
            f"\n説明文\n{yt_desc}\n"
            f"\n設定: 視聴者層は「子ども向けではない」を選択／改変されたコンテンツ（AI生成）の開示をオン／公開\n"
            f"\n■ Instagramリール（同じファイルで投稿可）\nキャプション\n{ig_caption}\n"
            f"\n設定: カバーは先頭フレーム（タイトルカード）／AIラベルをオン／フィードにもシェアをオン\n"
            f"\n■ 投稿前チェック\n"
            f"ファクトチェック済み（{checked}時点）\n"
            f"配当利回りの基準: {data['yield_basis_label']}\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", help="data/dividend_YYYY-MM.json; default: newest")
    args = ap.parse_args()

    if args.file:
        data_path = os.path.join(ROOT, args.file)
    else:
        files = sorted(glob.glob(os.path.join(ROOT, "data", "dividend_*.json")))
        if not files:
            print("no dividend file in data/; add a fact-checked dividend_YYYY-MM.json first")
            return 1
        data_path = files[-1]
    with open(data_path, encoding="utf-8") as f:
        data = json.load(f)
    tag = os.path.basename(data_path)[len("dividend_"):-len(".json")]  # e.g. 2026-11

    errors = dividend_factcheck.check(data)
    if errors:
        print("FACT-CHECK FAILED:")
        for e in errors:
            print(" -", e)
        return 1
    print(f"fact-check OK (dividend {tag}, checked {data['checked_date']})")

    outdir = os.path.join(ROOT, "output", f"dividend-{tag}")
    os.makedirs(outdir, exist_ok=True)
    video = build_video(data, outdir)
    caption = caption_for(data)
    package = {"series": "dividend", "tag": tag, "video": video, "caption": caption,
               "duration_sec": 30, "fact_check": "passed",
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
