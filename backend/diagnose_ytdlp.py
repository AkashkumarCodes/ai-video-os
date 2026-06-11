"""
Diagnose why large channels return only 1-2 videos.
Runs yt-dlp directly and prints the raw entry structure.
Usage: py -3 -X utf8 diagnose_ytdlp.py
"""
import sys
sys.stdout.reconfigure(encoding="utf-8")

TEST_URL = "https://www.youtube.com/@PewDiePie"
MAX_VIDEOS = 10  # small first to see structure fast

try:
    import yt_dlp
except ImportError:
    print("ERROR: yt-dlp not installed"); sys.exit(1)

def probe(url: str, max_videos: int = MAX_VIDEOS, label: str = "") -> None:
    print(f"\n{'='*60}")
    print(f"PROBE: {label or url}")
    print(f"URL: {url}")
    print(f"max_videos: {max_videos}")
    print('='*60)

    flat_opts = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": True,
        "playlistend": max_videos,
        "ignoreerrors": True,
        "skip_download": True,
    }

    try:
        with yt_dlp.YoutubeDL(flat_opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except Exception as exc:
        print(f"ERROR: {exc}")
        return

    if info is None:
        print("ERROR: yt-dlp returned None")
        return

    print(f"\nTop-level keys: {list(info.keys())[:15]}")
    print(f"_type: {info.get('_type', 'N/A')}")
    print(f"extractor: {info.get('extractor', 'N/A')}")
    print(f"title: {info.get('title', 'N/A')}")
    print(f"playlist_count: {info.get('playlist_count', 'N/A')}")

    entries = info.get("entries") or []
    print(f"\n--- entries count: {len(entries)} ---")

    for i, e in enumerate(entries[:5]):
        if e is None:
            print(f"  [{i}] None")
            continue
        sub_entries = e.get("entries")
        sub_count = len(sub_entries) if sub_entries else "N/A"
        print(f"  [{i}] id={e.get('id', 'N/A')!r:30}  "
              f"_type={e.get('_type', 'N/A')!r:15}  "
              f"title={str(e.get('title', 'N/A'))[:40]!r}  "
              f"url={str(e.get('url', 'N/A'))[:50]!r}  "
              f"sub_entries={sub_count}")

    # If entries look like tabs/playlists (nested), check first entry's sub-entries
    if entries and entries[0]:
        first = entries[0]
        sub = first.get("entries")
        if sub:
            print(f"\n  *** NESTED structure detected! entries[0] has {len(sub)} sub-entries ***")
            print("  First 3 sub-entries:")
            for j, se in enumerate(sub[:3]):
                if se:
                    print(f"    [{j}] id={se.get('id', 'N/A')!r}  "
                          f"title={str(se.get('title', 'N/A'))[:40]!r}  "
                          f"view_count={se.get('view_count', 'N/A')}")
        elif first.get("_type") == "url" and "/watch?" not in str(first.get("url", "")):
            print(f"\n  *** entries[0] is a URL-type but NOT a watch URL — likely a tab/playlist ***")
            print(f"  url = {first.get('url')}")
            print(f"  Needs: probe the sub-URL to get real videos")

    # Check whether IDs look like video IDs (11 chars) or channel/playlist IDs
    ids = [e.get("id") for e in entries if e and e.get("id")]
    if ids:
        print(f"\n  IDs (first 5): {ids[:5]}")
        looks_like_video = all(len(str(i)) == 11 for i in ids[:5])
        print(f"  IDs look like YouTube video IDs (11 chars): {looks_like_video}")


def probe_with_no_flat(url: str, max_videos: int = 3, label: str = "") -> None:
    """Non-flat probe — fetch full info for channel to see entry structure."""
    print(f"\n{'='*60}")
    print(f"NON-FLAT PROBE: {label or url}")
    print('='*60)

    opts = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": False,
        "playlistend": max_videos,
        "ignoreerrors": True,
        "skip_download": True,
    }

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except Exception as exc:
        print(f"ERROR: {exc}")
        return

    if info is None:
        print("ERROR: None")
        return

    entries = info.get("entries") or []
    print(f"entries count: {len(entries)}")
    for i, e in enumerate(entries[:3]):
        if e:
            sub = e.get("entries")
            sub_count = len(sub) if sub else 0
            print(f"  [{i}] id={e.get('id','N/A')!r}  "
                  f"title={str(e.get('title','N/A'))[:40]!r}  "
                  f"view_count={e.get('view_count','N/A')}  "
                  f"sub_entries={sub_count}")
            if sub:
                for j, se in enumerate(sub[:2]):
                    if se:
                        print(f"    [{j}] id={se.get('id','N/A')!r}  "
                              f"title={str(se.get('title','N/A'))[:40]!r}  "
                              f"view_count={se.get('view_count','N/A')}")


# ── Probes ────────────────────────────────────────────────────────────────────

# 1) Channel root (no suffix)
probe(TEST_URL, label="PewDiePie - channel root (no suffix)")

# 2) /videos tab
probe(TEST_URL.rstrip("/") + "/videos", label="PewDiePie - /videos tab")

# 3) Non-flat on /videos to see the real entry shape
probe_with_no_flat(TEST_URL.rstrip("/") + "/videos", label="PewDiePie - /videos NON-FLAT (max 3)")

# 4) xnehaha
probe("https://www.youtube.com/@xnehaha", label="xnehaha - channel root")
probe("https://www.youtube.com/@xnehaha/videos", label="xnehaha - /videos tab")

print("\n\nDiagnosis complete.")
