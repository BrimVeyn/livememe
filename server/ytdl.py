# Keeps yt-dlp loaded for the server's lifetime. Launching the yt-dlp command costs
# ~0.8 s of Python imports per meme on the home server; this pays it once.
#
# Protocol (index.ts): one JSON request per line on stdin {"id", "url", "out"},
# one JSON reply per line on stdout {"id", "error"?}. Logs go to stderr.
import json
import os
import shutil
import sys
import threading

sys.path.insert(0, os.environ.get("YTDLP_ZIP", "/usr/local/bin/yt-dlp"))  # the zipapp is importable
import yt_dlp  # noqa: E402
from yt_dlp.utils import match_filter_func  # noqa: E402

out_lock = threading.Lock()
# YouTube needs a JS runtime to solve its challenges, or downloads fail with 403. Bun runs the server already.
JS = next(({name: {"path": path}} for name in ("bun", "deno", "node") if (path := shutil.which(name))), {})
# Persisted cache (player JS, solved challenges): saves seconds per YouTube link. Off when DATA_DIR is unset (local dev).
CACHE = os.path.join(os.environ["DATA_DIR"], "ytdlp-cache") if os.environ.get("DATA_DIR") else False


class StderrLogger:
    def debug(self, msg):
        pass

    def info(self, msg):
        pass

    def warning(self, msg):
        print(msg, file=sys.stderr)

    def error(self, msg):
        print(msg, file=sys.stderr)


def reply(msg):
    with out_lock:
        sys.stdout.write(json.dumps(msg) + "\n")
        sys.stdout.flush()


def download(req):
    opts = {
        "outtmpl": req["out"],
        "noplaylist": True,
        "cachedir": CACHE,
        "js_runtimes": JS,
        "quiet": True,
        "noprogress": True,
        "logger": StderrLogger(),
        "max_filesize": 80 * 1024 * 1024,
        "match_filter": match_filter_func("duration <=? 300"),  # <=?: Instagram gives no duration; the app still cuts at 5 min
        "format_sort": ["res:720", "ext:mp4:m4a"],
        "merge_output_format": "mp4",
    }
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([req["url"]])
        reply({"id": req["id"]})
    except Exception as e:  # report every failure to the caller, never crash the loop
        lines = str(e).strip().splitlines()
        reply({"id": req["id"], "error": lines[-1] if lines else type(e).__name__})


print(f"ytdl ready (yt-dlp {yt_dlp.version.__version__}, js: {', '.join(JS) or 'none'})", file=sys.stderr, flush=True)
for line in sys.stdin:
    threading.Thread(target=download, args=(json.loads(line),), daemon=True).start()
