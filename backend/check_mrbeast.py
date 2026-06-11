import sqlite3

db = r"C:\Users\Akash Kumar\ai-video-os\data\database\ai_video_os.db"
con = sqlite3.connect(db)
ch_id = "6e7b3749-ed9a-4eca-904d-57d78b293667"

print("=== MrBeast videos ===")
rows = con.execute(
    "SELECT title, view_count, like_count, comment_count, duration_seconds, thumbnail_url "
    "FROM channel_videos WHERE channel_id=? ORDER BY COALESCE(view_count,0) DESC",
    (ch_id,)
).fetchall()

for r in rows:
    print(f"  title:    {(r[0] or '')[:55]}")
    print(f"  views:    {r[1]}   likes: {r[2]}   comments: {r[3]}   duration: {r[4]}s")
    print(f"  thumb:    {(r[5] or '')[:70]}")
    print()

print(f"Total: {len(rows)} videos")
con.close()
