"""
Cleanup bogus video records and re-queue all channels for fresh analysis.
Bogus records = platform_video_id that is NOT an 11-char YouTube video ID.
"""
import sys, sqlite3, json, urllib.request, urllib.error
sys.stdout.reconfigure(encoding="utf-8")

DB = r"C:\Users\Akash Kumar\ai-video-os\data\database\ai_video_os.db"
API_BASE = "http://localhost:8001"

con = sqlite3.connect(DB)
con.execute("PRAGMA journal_mode=WAL")
con.execute("PRAGMA busy_timeout=10000")

# ── Step 1: Find and delete bogus video records ───────────────────────────────
print("="*60)
print("STEP 1: Identifying bogus video records")
print("="*60)

all_videos = con.execute(
    "SELECT id, channel_id, platform_video_id, title FROM channel_videos"
).fetchall()

bogus = [
    r for r in all_videos
    if r[2] is None or len(r[2]) != 11
]

print(f"Total video records:  {len(all_videos)}")
print(f"Bogus records (id != 11 chars): {len(bogus)}")
for r in bogus:
    print(f"  id={r[0]!r}  platform_video_id={r[2]!r}  title={str(r[3])[:50]!r}")

if bogus:
    ids = [r[0] for r in bogus]
    placeholders = ",".join("?" * len(ids))
    con.execute(f"DELETE FROM channel_videos WHERE id IN ({placeholders})", ids)
    con.commit()
    print(f"\nDeleted {len(bogus)} bogus records.")
else:
    print("No bogus records found.")

# ── Step 2: Show clean state ──────────────────────────────────────────────────
print("\n" + "="*60)
print("STEP 2: Clean DB state")
print("="*60)

channels = con.execute(
    "SELECT id, name, url, status FROM channels ORDER BY created_at DESC"
).fetchall()

for ch in channels:
    vid_count = con.execute(
        "SELECT COUNT(*) FROM channel_videos WHERE channel_id=?", (ch[0],)
    ).fetchone()[0]
    print(f"  videos={vid_count:3}  status={ch[3]:10}  name={str(ch[1] or '')[:30]!r}")

con.close()

# ── Step 3: Re-queue all channels via API ─────────────────────────────────────
print("\n" + "="*60)
print("STEP 3: Re-queuing all channels for fresh analysis (max_videos=25)")
print("="*60)

requeued = 0
failed = 0
for ch_id, ch_name, ch_url, ch_status in channels:
    try:
        payload = json.dumps({
            "channel_id": ch_id,
            "url": ch_url,
            "max_videos": 25,
            "video_selection": "latest",
            "content_type": "videos",
        }).encode()
        req = urllib.request.Request(
            f"{API_BASE}/v1/channels/{ch_id}/reanalyze",
            data=b"",
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        resp = urllib.request.urlopen(req, timeout=10)
        requeued += 1
        print(f"  OK   {str(ch_name or ch_url)[:40]!r}")
    except urllib.error.HTTPError as e:
        failed += 1
        body = e.read().decode("utf-8", errors="replace")[:100]
        print(f"  ERR  {str(ch_name or '')[:30]!r}: HTTP {e.code} — {body}")
    except Exception as exc:
        failed += 1
        print(f"  ERR  {str(ch_name or '')[:30]!r}: {exc}")

print(f"\nRe-queued: {requeued}  Failed: {failed}")
print("\nChannels are now queued. Wait for the worker to process them.")
print("Run diagnose_db.py again after a few minutes to verify counts.")
