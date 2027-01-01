"""Send the pages changed by the last commit to IndexNow. DRY_RUN=1 prints them without sending.

A problem shows as a warning on the run and not as a failed run, so it never fills the owner's mail.
"""
import glob, json, os, re, subprocess, sys, time, urllib.error, urllib.request

HOST = open("CNAME").read().strip()
KEY = next((f[:-4] for f in glob.glob("*.txt") if re.fullmatch(r"[0-9a-f]{32}\.txt", f)), None)
if not KEY:
    sys.exit("no key file")


def page_url(path):
    if not path.endswith(".html") or path in ("404.html", "index.preview.html"):
        return None
    p = path[:-5]
    return f"https://{HOST}/" + ("" if p == "index" else p)


changed = subprocess.run(["git", "diff", "--name-only", "HEAD~1", "HEAD"], capture_output=True, text=True, check=True).stdout.split("\n")
urls = sorted({u for u in map(page_url, changed) if u})
print(len(urls), "changed pages"); print("\n".join(urls))
if not urls or os.environ.get("DRY_RUN"):
    sys.exit()


def get(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "rootjo-indexnow", "Cache-Control": "no-cache"}), timeout=20) as r:
            return r.read().decode("utf-8", "replace")
    except (urllib.error.URLError, TimeoutError):
        return ""


# wait until GitHub Pages serves this commit, so the engines read the new pages and not the old ones
want = open("sitemap.xml", encoding="utf-8").read().strip()
for _ in range(20):
    if get(f"https://{HOST}/{KEY}.txt").strip() == KEY and get(f"https://{HOST}/sitemap.xml?t={time.time():.0f}").strip() == want:
        break
    time.sleep(30)
else:
    print("::warning::the live site does not show this commit yet; nothing sent")
    sys.exit()
body = json.dumps({"host": HOST, "key": KEY, "keyLocation": f"https://{HOST}/{KEY}.txt", "urlList": urls}).encode()
req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body, headers={"Content-Type": "application/json; charset=utf-8"})
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        print("IndexNow answered", r.status)
except urllib.error.HTTPError as e:
    print(f"::warning::IndexNow answered {e.code}: {e.read()[:300]}")
