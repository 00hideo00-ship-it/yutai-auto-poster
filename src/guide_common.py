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
