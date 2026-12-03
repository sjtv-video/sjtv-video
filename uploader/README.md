# SJTV Uploader

Internal command-line tool used only by the Spurs Japan team (operator of spurs.sc and the YouTube channel "Spurs Japan TV", https://www.youtube.com/@SpursJP).

It uploads our own original short videos to our own channel through the YouTube Data API v3:

- `videos.insert` — upload the video (always with `status.containsSyntheticMedia = true`, and optionally `status.publishAt` for scheduled publishing)
- `thumbnails.set` — set the custom thumbnail
- `videos.update` / `videos.list` — fix metadata of our own videos

It does not access other users' data, does not collect or store YouTube data, and has no end-user-facing component.
Privacy policy: https://spurs.sc/policy/ (Section 3, Article 5)

## Usage
```
pip install google-auth-oauthlib google-api-python-client
python yt_upload.py auth
python yt_upload.py upload video.mp4 --title "..." --desc-file desc.txt --thumb thumb.png --publish-at 2026-12-06T07:00:00+09:00
```
Credentials (`youtube_client_secret.json`, `youtube_token.json`) are kept locally and are never committed.
