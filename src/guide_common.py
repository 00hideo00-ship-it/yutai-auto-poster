#!/usr/bin/env python3
"""Shared publish-guide CTA blocks (affiliate funnel to the landing page).

Standard wording for every series' publish guide (Hide approved 2026-12-16,
after A8.net showed 27 impressions / 0 clicks for December): give viewers a
concrete reason to open the landing page -- the three free calculators --
instead of a bare link list. Keep the disclaimer/hashtag structure of each
series untouched; these blocks only replace or precede the link block.
"""

LANDING_URL = ("https://muse.ai/s/tou-zi-da-hao-ki-shou-kemin-pezi-xop6xzxuxsng8w8/"
               "k3ru9cej7TKfxuaIdLAMDCxtN-lr54HyOVmqpbWFP2s")
TIKTOK_URL = "https://www.tiktok.com/@toushi_daisuki"
INSTAGRAM_URL = "https://www.instagram.com/toushi_daisuki_"

# One-line invitation used in TikTok / Instagram captions, where URLs in the
# caption are not tappable: send viewers to the profile link instead.
PROFILE_CTA_LINE = ("iDeCoの節税額を自分の年収で計算できる無料ツールは、"
                    "プロフィールのリンクから試せます")


def youtube_link_block():
    """YouTube description link block with the calculator invitation first."""
    return ("▼無料の計算ツール（リンク集）\n"
            "・iDeCoの節税額を、自分の年収・掛金で計算できます\n"
            "・積立でいくら増えるか、配当で月いくらもらえるかも計算できます\n"
            f"{LANDING_URL}\n"
            f"▼TikTok\n{TIKTOK_URL}\n"
            f"▼Instagram\n{INSTAGRAM_URL}")


def youtube_link_lines():
    """Same block as a list of lines, for guides built line by line."""
    return youtube_link_block().split("\n")


_PINNED = {
    "standard": (
        "iDeCoの節税額、自分の年収だと年いくらになるか計算できます👇\n"
        "積立でいくら増えるか、配当で月いくらもらえるかも無料で試せます\n"
        + LANDING_URL,
        "iDeCoの節税額を自分の年収で計算できる無料ツールを、プロフィールのリンクに置いてます\n"
        "積立の増え方や、配当で月いくらもらえるかの逆算もできます"),
    "dividend": (
        "配当で月1万円もらうには、いくら投資すればいい？\n"
        "目標金額から必要な投資額を逆算できる無料ツールはこちら👇\n"
        + LANDING_URL,
        "配当で月1万円もらうにはいくら必要？\n"
        "プロフィールのリンクの無料ツールで逆算できます"),
}


def pinned_comment_section(kind="standard"):
    """Pinned-comment copy for the publish guide (post, then pin).

    kind: "standard" for calendar/deepdive/bargain, "dividend" for
    dividend/yutai/digest editions. Wording matches
    ~/workspace/yutai-shorts/pinned-comment-templates.md (2026-12-16).
    """
    yt, ig = _PINNED[kind]
    return ("\n■ 固定コメント（投稿後すぐにコメントして固定）\n"
            "YouTube Shorts用\n" + yt + "\n\n"
            "Instagramリール用\n" + ig + "\n")
