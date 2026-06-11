"""
Stage 2 deep diagnostic — times per-video fetches, checks success rate,
then compares DB counts vs API counts.
"""
import sys, time, sqlite3, json, urllib.request
sys.stdout.reconfigure(encoding="utf-8")

DB = r"C:\Users\Akash Kumar\ai-video-os\data\database\ai_video_os.db"
API_BASE = "http://localhost:8001"

try:
    import yt_dlp
except ImportError:
    print("ERROR: yt-dlp not installed"); sys.exit(1)

# ── Step 1: Stage 1 flat fetch ────────────────────────────────────────────────
print("="*60)
print("STEP 1: Flat fetch — PewDiePie /videos (max 10)")
print("="*60)

TEST_URL = "https://www.youtube.com/@PewDiePie/videos"

flat_opts = {
    "quiet": True, "no_warnings": True,
    "extract_flat": True, "playlistend": 10,
    "ignoreerrors": True, "skip_download": True,
}
t0 = time.time()
with yt_dlp.YoutubeDL(flat_opts) as ydl:
    flat_info = ydl.extract_info(TEST_URL, download=False)
print(f"Flat fetch took: {time.time()-t0:.1f}s")

entries_flat = flat_info.get("entries") or []
video_ids = [e.get("id") for e in entries_flat if e and e.get("id")]
print(f"Flat entries: {len(entries_flat)}")
print(f"Valid video IDs: {len(video_ids)}")
print(f"IDs: {video_ids}")

# ── Step 2: Per-video Stage 2 fetches (first 3 only to be fast) ───────────────
print("\n" + "="*60)
print("STEP 2: Per-video full fetch (first 3 IDs)")
print("="*60)

full_opts = {
    "quiet": True, "no_warnings": True,
    "skip_download": True, "ignoreerrors": True,
}

successes = []
failures = []

with yt_dlp.YoutubeDL(full_opts) as ydl:
    for vid_id in video_ids[:3]:
        url = f"https://www.youtube.com/watch?v={vid_id}"
        t0 = time.time()
        try:
            info = ydl.extract_info(url, download=False)
            elapsed = time.time() - t0
            if info:
                print(f"  OK   {vid_id}  {elapsed:.1f}s  "
                      f"views={info.get('view_count','N/A')}  "
                      f"likes={info.get('like_count','N/A')}  "
                      f"duration={info.get('duration','N/A')}s  "
                      f"title={str(info.get('title',''))[:40]!r}")
                successes.append(vid_id)
            else:
                print(f"  NULL {vid_id}  {elapsed:.1f}s  info is None")
                failures.append(vid_id)
        except Exception as exc:
            elapsed = time.time() - t0
            print(f"  ERR  {vid_id}  {elapsed:.1f}s  {exc}")
            failures.append(vid_id)

print(f"\nStage 2: {len(successes)} success, {len(failures)} failed out of {len(video_ids[:3])} tried")

# ── Step 3: Test NON-FLAT direct (skip Stage 2 entirely) ─────────────────────
print("\n" + "="*60)
print("STEP 3: Non-flat fetch of /videos directly (max 5) — alternative approach")
print("="*60)

nf_opts = {
    "quiet": True, "no_warnings": True,
    "extract_flat": False,
    "playlistend": 5,
    "ignoreerrors": True, "skip_download": True,
}
t0 = time.time()
with yt_dlp.YoutubeDL(nf_opts) as ydl:
    nf_info = ydl.extract_info(TEST_URL, download=False)
elapsed = time.time() - t0
print(f"Non-flat fetch took: {elapsed:.1f}s")
nf_entries = nf_info.get("entries") or []
print(f"Non-flat entries: {len(nf_entries)}")
for e in nf_entries[:3]:
    if e:
        print(f"  id={e.get('id','N/A')!r}  "
              f"views={e.get('view_count','N/A')}  "
              f"likes={e.get('like_count','N/A')}  "
              f"duration={e.get('duration','N/A')}s  "
              f"title={str(e.get('title',''))[:40]!r}")

# ── Step 4: DB counts ─────────────────────────────────────────────────────────
print("\n" + "="*60)
print("STEP 4: Database counts")
print("="*60)

con = sqlite3.connect(DB)
channels = con.execute(
    "SELECT id, name, url, status FROM channels ORDER BY created_at DESC LIMIT 8"
).fetchall()

print(f"\nChannels ({len(channels)} recent):")
for ch in channels:
    vid_count = con.execute(
        "SELECT COUNT(*) FROM channel_videos WHERE channel_id=?", (ch[0],)
    ).fetchone()[0]
    analysis_count = con.execute(
        "SELECT COUNT(*) FROM channel_analyses WHERE channel_id=?", (ch[0],)
    ).fetchone()[0]
    print(f"  {ch[3]:10}  videos={vid_count:4d}  analyses={analysis_count}  "
          f"name={str(ch[1] or '')[:25]!r}  url={str(ch[2] or '')[:45]!r}")
con.close()

# ── Step 5: API counts ────────────────────────────────────────────────────────
print("\n" + "="*60)
print("STEP 5: API counts")
print("="*60)

con = sqlite3.connect(DB)
channels = con.execute(
    "SELECT id, name FROM channels ORDER BY created_at DESC LIMIT 5"
).fetchall()
con.close()

for ch_id, ch_name in channels:
    try:
        req = urllib.request.urlopen(
            f"{API_BASE}/v1/channels/{ch_id}/videos?limit=100", timeout=5
        )
        data = json.loads(req.read())
        api_total = data.get("total", "N/A")
        items = len(data.get("items", []))
        print(f"  {str(ch_name or 'unknown')[:25]!r}: total={api_total}  items_in_page={items}")
    except Exception as exc:
        print(f"  {ch_id}: API error — {exc}")

print("\n\nDiagnosis complete.")
