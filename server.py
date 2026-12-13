import os, json, base64, urllib.request, urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer

API_KEY = os.environ.get("MCP_API_KEY", "")
CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "")
CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "")
REFRESH_TOKEN = os.environ.get("GOOGLE_REFRESH_TOKEN", "")

def access_token():
    data = urllib.parse.urlencode({
        "client_id": CLIENT_ID, "client_secret": CLIENT_SECRET,
        "refresh_token": REFRESH_TOKEN, "grant_type": "refresh_token",
    }).encode()
    req = urllib.request.Request("https://oauth2.googleapis.com/token", data=data)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["access_token"]

def yt_get(path, token):
    req = urllib.request.Request("https://www.googleapis.com/youtube/v3/" + path,
                                 headers={"Authorization": "Bearer " + token})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def upload_video(token, video_bytes, title, description, privacy):
    meta = json.dumps({"snippet": {"title": title, "description": description},
                       "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False}}).encode()
    req = urllib.request.Request(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
        data=meta, method="POST",
        headers={"Authorization": "Bearer " + token, "Content-Type": "application/json",
                 "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(len(video_bytes))})
    with urllib.request.urlopen(req, timeout=30) as r:
        session = r.headers["Location"]
    put = urllib.request.Request(session, data=video_bytes, method="PUT",
                                 headers={"Content-Type": "video/mp4"})
    with urllib.request.urlopen(put, timeout=600) as r:
        return json.load(r)

class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass
    def send_json(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def authorized(self):
        return API_KEY and self.headers.get("Authorization") == "Bearer " + API_KEY
    def do_GET(self):
        if self.path == "/health":
            return self.send_json(200, {"ok": True, "service": "central-videos"})
        if not self.authorized():
            return self.send_json(401, {"error": "unauthorized"})
        if self.path == "/channel":
            try:
                return self.send_json(200, yt_get("channels?part=snippet,statistics&mine=true", access_token()))
            except Exception as e:
                return self.send_json(502, {"error": str(e)})
        return self.send_json(404, {"error": "not found"})
    def do_POST(self):
        if not self.authorized():
            return self.send_json(401, {"error": "unauthorized"})
        if self.path != "/upload":
            return self.send_json(404, {"error": "not found"})
        try:
            length = int(self.headers.get("Content-Length", 0))
            payload = json.loads(self.rfile.read(length))
            if payload.get("video_url"):
                with urllib.request.urlopen(payload["video_url"], timeout=120) as r:
                    video = r.read()
            else:
                video = base64.b64decode(payload["video_base64"])
            result = upload_video(access_token(), video, payload["title"],
                                  payload.get("description", ""), payload.get("privacy", "public"))
            return self.send_json(200, {"ok": True, "video_id": result.get("id"),
                                        "url": "https://youtube.com/shorts/" + str(result.get("id"))})
        except Exception as e:
            return self.send_json(502, {"error": str(e)})

if __name__ == "__main__":
    HTTPServer(("0.0.0.0", int(os.environ.get("PORT", "10000"))), H).serve_forever()
