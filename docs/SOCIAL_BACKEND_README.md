# Backend for: Feed, Videos, Music, Storage, Friends, Groups

Extracted from `Personal-Life-AI-Agent-FINAL-20261208-REV6.zip` (the `app/` folder).
All code here is YOUR real project code, unmodified.

## What is in this zip

| Folder | Contents |
|---|---|
| `by_feature/` | One readable file per feature (excerpts of the real code) + `schema_social.sql` |
| `full_source/` | The complete real files these features live in: `server.py`, `db.py`, `modules/_common.py`, `modules/__init__.py`, `modules/mod_music.py`, `modules/mod_storage.py`, `captcha.py`, `scheduler.py` |
| `docs/API_CONTRACT.md` | Your project's own API contract |

NOTE: `full_source/server.py` imports `ai_engine.py` (900 KB, the AI part, not included here
because it is not one of these six features). To RUN the app, use your original full zip.
This package is for reading, studying and reusing the code.

## Architecture in one paragraph

Pure Python standard library: `http.server.ThreadingHTTPServer` + `sqlite3`, no pip packages.
Feed, friends, groups and videos are methods of the `Handler` class in `server.py`
(routed in `Handler._route`). Music and Storage are separate plug-in modules
(`modules/mod_music.py`, `modules/mod_storage.py`); each declares `META`, `TABLES` (SQL) and
`ROUTES` (method, path, function name) and is auto-registered by `modules/__init__.py`
under `/api/v2/<slug>/...`.

Every request: session cookie (HttpOnly, 24h, token stored hashed) -> user lookup ->
for POST/PUT/PATCH/DELETE a per-session CSRF token in the `X-CSRF-Token` header
(otherwise 403). All SQL is parameterized and every query is scoped to the logged-in user.

## 1. Friends  (`by_feature/02_friends.py`, helpers in `db_friend_helpers.py`)

Table `friends(user_id, friend_id, status 'pending'|'accepted', UNIQUE(user_id, friend_id))`.
One row per relationship; the sender is `user_id`.

- `POST /api/friends/request {user_id}`: cannot friend yourself, target must exist, blocked users get 403.
  If a request already exists: accepted -> 409, you already sent it -> 409, THEY already sent you one -> it
  is auto-accepted. Otherwise inserts a `pending` row (201).
- `POST /api/friends/accept {user_id}` / `/reject {user_id}`: only works on a pending request sent TO you
  (accept sets `accepted`; reject deletes the row).
- `GET /api/friends`: accepted friends (id, name, photo).
- `GET /api/friends/requests`: `{incoming, outgoing}` pending lists.

`db.are_friends()` and `db.friend_ids()` (either direction, status accepted) are reused by feed, videos and storage sharing.

## 2. Feed / posts / reactions  (`by_feature/01_feed_posts_reactions.py`)

Tables: `posts` (body, optional image_url, audience public|friends|only_me, optional group_id),
`comments`, `likes` (legacy), `reactions` (6 types: like, love, care, haha, salam, dhonnobad;
one per user per item; works on post, video, photo), `saves`.

- `POST /api/posts` (JSON, or multipart with an image <= 5 MB, checked by magic bytes): creates a post (201).
  If `group_id` is given you must be a member (403 otherwise).
- `GET /api/feed?limit=` (default 50, max 100): the query returns MY posts + posts from my friends
  (public or friends audience) + posts in groups I belong to, newest first, each with like count,
  comment count, `liked_by_me` and a reaction summary. Posts from strangers do not appear.
- `PUT/DELETE /api/posts/<id>`: owner only (others get 403).
- `POST/DELETE /api/posts/<id>/like`, `/api/reactions`, `/api/posts/<id>/comments`, `/api/posts/<id>/save`, `GET /api/saved`.
- Visibility rule (`_post_visible`): owner always; group post -> members only; public -> everyone;
  friends -> friends only; only_me -> nobody else. Invisible items are reported as "not found" so their existence never leaks.
- The `likes` table is kept in sync with the "like" reaction so old counts never disagree.

## 3. Groups  (`by_feature/03_groups.py`)

Tables `groups(owner_id, name, description, ai_allowed)` and `group_members(group_id, user_id)`.

- `POST /api/groups {name, description, ai_allowed}`: creates the group and adds the creator as a member.
- `GET /api/groups`: all groups with `member_count` and `joined` flag.
- `POST /api/groups/<id>/join` and `/leave`: insert-or-ignore / delete a membership row.
- `GET/POST /api/groups/<id>/posts`: members only (403 otherwise). Group posts are normal `posts` rows with `group_id` set,
  so they also show up in each member's feed.

## 4. Videos  (`by_feature/04_videos.py`)

Table `videos(user_id, title, filename, url)`; files stored in `uploads/` under a random 32-hex name.

- `POST /api/videos` (multipart `file` + `title`): max 100 MB; only mp4/webm/mov and the file's magic bytes
  must match (`ftyp` box for mp4/mov, EBML header for webm). Returns 201.
- `GET /api/videos`: my videos + my friends' videos, with reaction summaries.
- `GET /api/videos/<id>/file`: streams the video; allowed for the owner and friends only (403 otherwise).
  Supports HTTP Range: `bytes=0-99` -> 206 with exactly those bytes, suffix ranges (`bytes=-N`) work,
  a start beyond the file -> 416 with `Content-Range: bytes */size`. This is what makes seeking work in the player.
- `DELETE /api/videos/<id>`: owner only; also removes its reactions and the file on disk.

## 5. Music  (`by_feature/05_music_mod_music.py`, route prefix `/api/v2/music`)

Personal, offline music library (no streaming service). Tables `music_tracks`, `music_playlists`, `music_playlist_tracks`.

- `POST /upload` (multipart): mp3/wav/ogg/m4a, max 50 MB, type verified by file contents; title defaults to the file name;
  WAV duration is read with the `wave` module. Saved under `uploads/music/` with a random name.
- `GET /tracks`, `GET /tracks/{id}`, `POST /tracks/{id}/meta` (edit title/artist/album), `/favorite` (toggle),
  `/played` (play_count + last_played), `DELETE /tracks/{id}`.
- `GET /stream/{id}`: raw audio with the same Range (206/416) logic as video. Owner only.
- Playlists: `GET/POST /playlists`, `GET/PUT/DELETE /playlists/{id}`, `POST /playlists/{id}/tracks`,
  `DELETE /playlists/{id}/tracks/{tid}`. Ownership is checked on every track and playlist access.

## 6. Storage  (`by_feature/06_storage_mod_storage.py`, route prefix `/api/v2/storage`)

A Google-Drive-like personal drive. Tables `storage_folders` (nested via `parent_id`), `storage_files`
(name, folder, mime, size, `stored_name`, starred, `deleted_at` for trash), `storage_shares`.

- `POST /upload` (multipart `file`, optional `folder_id`): max 100 MB; executables (exe, bat, sh, apk, jar ...) are rejected;
  display name is sanitised (no slashes or control characters); stored on disk under a random hex name.
- Files: list, get, rename (PUT), move, star, `trash` / `restore` (soft delete), permanent DELETE.
- Folders: create, rename, move, delete.
- `GET /files/{id}/download` always downloads. `GET /files/{id}/preview` is inline ONLY for an allowlist
  (png/jpeg/gif/webp/bmp, text, csv, pdf); HTML and SVG are never rendered, to stop uploaded scripts running.
- Sharing: `POST /files/{id}/share {user_id}` works for FRIENDS only (uses `db.are_friends`); `DELETE .../share/{uid}` removes it;
  `GET /shared` lists files shared with me.
- `GET /usage`: used bytes against a 5 GB display quota (soft, not enforced). `GET /all-files` also lists Music tracks read-only.

## Security measures you can reuse

Parameterized SQL everywhere; PBKDF2 passwords; hashed session tokens; per-session CSRF; login rate limiting;
magic-byte checks on uploads; random upload filenames; path built from `os.path.basename` of the DB value only;
ownership or friendship check on every file-serving route.

## Behaviour worth knowing (read from the code)

- Whole files are read into memory before sending (video <= 100 MB), which is simple but memory-heavy for large videos.
- Group lists show every group to every user (anyone can join; there is no invite or approval step).
- Video visibility is owner + friends; videos have no per-video audience setting, unlike posts.
