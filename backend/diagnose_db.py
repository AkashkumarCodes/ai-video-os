import sqlite3, json, sys
sys.stdout.reconfigure(encoding="utf-8")
DB = r"C:\Users\Akash Kumar\ai-video-os\data\database\ai_video_os.db"
con = sqlite3.connect(DB)

print("=== All channels: video count vs analysis raw_result ===")
channels = con.execute("SELECT id, name, url FROM channels ORDER BY created_at DESC LIMIT 15").fetchall()

for ch_id, ch_name, ch_url in channels:
    vid_count = con.execute("SELECT COUNT(*) FROM channel_videos WHERE channel_id=?", (ch_id,)).fetchone()[0]
    row = con.execute(
        "SELECT raw_result, status, collection_report FROM channel_analyses WHERE channel_id=? ORDER BY created_at DESC LIMIT 1",
        (ch_id,)
    ).fetchone()
    if row:
        rr = json.loads(row[0]) if row[0] else {}
        cr = json.loads(row[2]) if row[2] else {}
        found = rr.get("videos_found", "N/A")
        stored_rr = rr.get("videos_collected", "N/A")
        requested = rr.get("max_videos", cr.get("requested", "N/A"))
        status = row[1]
    else:
        found = stored_rr = requested = status = "N/A"
    print(f"  DB_videos={vid_count:4}  rr_found={found!r:6}  rr_stored={stored_rr!r:6}  "
          f"requested={requested!r:5}  status={status!r:12}  name={str(ch_name or '')[:25]!r}")

print("\n=== Sample video fields for first channel with videos ===")
ch_row = con.execute(
    "SELECT c.id, c.name FROM channels c JOIN channel_videos v ON v.channel_id=c.id GROUP BY c.id LIMIT 1"
).fetchone()
if ch_row:
    videos = con.execute(
        "SELECT title, view_count, like_count, comment_count, duration_seconds, thumbnail_url FROM channel_videos WHERE channel_id=? LIMIT 5",
        (ch_row[0],)
    ).fetchall()
    print(f"Channel: {ch_row[1]}")
    for v in videos:
        missing = [n for n, val in zip(["title","views","likes","comments","dur","thumb"], v) if not val]
        print(f"  title={str(v[0])[:35]!r}  views={v[1]}  missing={missing or 'none'}")
con.close()
