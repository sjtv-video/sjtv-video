"""SJTV YouTube アップローダー（YouTube Data API v3）

使い方（PCで実行する。Claudeのクラウド環境からはGoogleのAPIに接続できない）:
  初回認証:   python yt_upload.py auth   → ブラウザが開くので許可すると youtube_token.json が保存される
  （予備）    python3 yt_upload.py auth-url            → 表示されたURLをブラウザで開いて許可
              python3 yt_upload.py auth-code "<リダイレクト先URL>"   → youtube_token.json を保存
  アップロード: python3 yt_upload.py upload 動画.mp4 --title "..." --desc-file 説明.txt
                 [--tags "スパーズ,トッテナム"] [--publish-at 2026-12-06T07:00:00+09:00]
                 [--thumb サムネ.png] [--private]
  ※ 「改変または合成されたコンテンツ」は常に はい（containsSyntheticMedia=True）で上げる（クローン音声のため）
  ※ 審査（監査）に通るまでは、APIで上げた動画は非公開に固定される

鍵ファイル（sjtvフォルダ。中身は表示しない・コピーしない）:
  youtube_client_secret.json … OAuthクライアント
  youtube_token.json         … 初回認証で作られる更新トークン
"""
import sys, os, json, argparse
from google_auth_oauthlib.flow import Flow
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube"]
REDIRECT = "http://localhost:8765/"
KEYDIR = os.environ.get("SJTV_KEYDIR", os.path.expanduser(r"~/OneDrive/ドキュメント/サウンド レコーディング/sjtv"))
SECRET = os.path.join(KEYDIR, "youtube_client_secret.json")
TOKEN = os.environ.get("SJTV_YT_TOKEN", os.path.join(KEYDIR, "youtube_token.json"))
STATE = "/tmp/yt_oauth_state.json"

def flow():
    f = Flow.from_client_secrets_file(SECRET, scopes=SCOPES); f.redirect_uri = REDIRECT; return f

def creds():
    c = Credentials.from_authorized_user_file(TOKEN, SCOPES)
    if not c.valid: c.refresh(Request())
    return c

def main():
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd")
    sp.add_parser("auth")
    sp.add_parser("auth-url")
    a = sp.add_parser("auth-code"); a.add_argument("url")
    u = sp.add_parser("upload"); u.add_argument("video"); u.add_argument("--title", required=True)
    u.add_argument("--desc-file"); u.add_argument("--tags", default=""); u.add_argument("--publish-at")
    u.add_argument("--thumb"); u.add_argument("--private", action="store_true")
    o = ap.parse_args()
    if o.cmd == "auth":
        from google_auth_oauthlib.flow import InstalledAppFlow
        f = InstalledAppFlow.from_client_secrets_file(SECRET, SCOPES)
        c = f.run_local_server(port=8765, access_type="offline", prompt="consent", login_hint="amazonstadium@gmail.com")
        open(TOKEN, "w").write(c.to_json()); print("token saved:", TOKEN)
    elif o.cmd == "auth-url":
        f = flow(); url, state = f.authorization_url(access_type="offline", prompt="consent", include_granted_scopes="true")
        json.dump({"state": state, "cv": f.code_verifier}, open(STATE, "w")); print(url)
    elif o.cmd == "auth-code":
        st = json.load(open(STATE)); f = flow(); f.code_verifier = st["cv"]
        f.fetch_token(authorization_response=o.url.replace("http://", "https://", 1) if False else o.url)
        open(TOKEN, "w").write(f.credentials.to_json()); print("token saved:", TOKEN)
    elif o.cmd == "upload":
        yt = build("youtube", "v3", credentials=creds())
        desc = open(o.desc_file, encoding="utf-8").read() if o.desc_file else ""
        status = {"privacyStatus": "private", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True}
        if o.publish_at and not o.private: status["publishAt"] = o.publish_at
        body = {"snippet": {"title": o.title, "description": desc, "tags": [t for t in o.tags.split(",") if t], "categoryId": "17", "defaultLanguage": "ja"}, "status": status}
        req = yt.videos().insert(part="snippet,status", body=body, media_body=MediaFileUpload(o.video, chunksize=-1, resumable=True), notifySubscribers=True)
        resp = None
        while resp is None: _, resp = req.next_chunk()
        vid = resp["id"]; print("uploaded:", vid, resp["status"])
        if o.thumb:
            yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(o.thumb)).execute(); print("thumbnail set")
    else: ap.print_help()

if __name__ == "__main__":
    os.environ.setdefault("OAUTHLIB_INSECURE_TRANSPORT", "1")
    main()
