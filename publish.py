"""Publish approved Root posts to Instagram (and the Facebook Page) through the official Graph API.

posts/<id>/post.json : {"status": "approved", "caption": "...", "image": "image.jpg", "targets": ["instagram", "facebook"]}
"images": ["1.jpg", "2.jpg", ...] instead of "image" makes one post with 2 to 10 pictures (Instagram carousel, Facebook multi-photo post)
posts/<id>/image.jpg : JPEG, 1080x1440 (3:4) or 1080x1350 (4:5)
The targets "instagram_story" and "facebook_story" use story.jpg: the same ad, whole, on a 1080x1920 canvas (stories last 24 hours, no caption or link)
After publishing, posts/<id>/published.json is written with the post ids and links.
A push with no approved posts only checks that the token works and prints the connected accounts.
"""
import json, os, sys, time, urllib.parse, urllib.request, glob

TOKEN = os.environ.get("META_TOKEN", "")
V = os.environ.get("GRAPH_VERSION", "v23.0")
RAW = os.environ.get("RAW_BASE", "")
G = f"https://graph.facebook.com/{V}"


def call(method, path, **params):
    params["access_token"] = params.get("access_token", TOKEN)
    data = urllib.parse.urlencode(params).encode()
    url = f"{G}/{path}"
    if method == "GET":
        req = urllib.request.Request(url + "?" + data.decode())
    else:
        req = urllib.request.Request(url, data=data, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        try:
            msg = json.loads(body).get("error", {}).get("message", body)
        except Exception:
            msg = body
        raise SystemExit(f"Graph API error on {method} {path}: {msg}")


def accounts():
    pages = call("GET", "me/accounts", fields="id,name,access_token,instagram_business_account{id,username}").get("data", [])
    if not pages:
        raise SystemExit("The token sees no Facebook Page. Assign the RootComputers Page to the system user and add pages_show_list.")
    page = pages[0]
    ig = page.get("instagram_business_account") or {}
    if not ig.get("id"):
        raise SystemExit(f"Page {page['name']} has no linked Instagram business account visible to this token.")
    return page, ig


def ig_wait(cid):
    for _ in range(30):
        s = call("GET", cid, fields="status_code,status").get("status_code")
        if s == "FINISHED":
            break
        if s in ("ERROR", "EXPIRED"):
            raise SystemExit(f"Instagram could not process the image (status {s}).")
        time.sleep(4)


def ig_publish(ig_id, image_url, caption=None, story=False):
    """image_url: one address, or a list of 2 to 10 for a carousel"""
    if isinstance(image_url, list):
        kids = [call("POST", f"{ig_id}/media", image_url=u, is_carousel_item="true")["id"] for u in image_url]
        for k in kids:
            ig_wait(k)
        cid = call("POST", f"{ig_id}/media", media_type="CAROUSEL", children=",".join(kids), caption=caption)["id"]
    else:
        kind = {"media_type": "STORIES"} if story else {"caption": caption}
        cid = call("POST", f"{ig_id}/media", image_url=image_url, **kind)["id"]
    ig_wait(cid)
    p = call("POST", f"{ig_id}/media_publish", creation_id=cid)
    link = call("GET", p["id"], fields="permalink").get("permalink", "")
    return {"id": p["id"], "permalink": link}


def fb_publish(page, image_url, caption):
    if isinstance(image_url, list):
        tok = page["access_token"]
        ids = [call("POST", f"{page['id']}/photos", url=u, published="false", access_token=tok)["id"] for u in image_url]
        att = {f"attached_media[{i}]": json.dumps({"media_fbid": x}) for i, x in enumerate(ids)}
        pid = call("POST", f"{page['id']}/feed", message=caption, access_token=tok, **att)["id"]
        return {"id": pid, "permalink": f"https://www.facebook.com/{pid}"}
    r = call("POST", f"{page['id']}/photos", url=image_url, message=caption, access_token=page["access_token"])
    pid = r.get("post_id") or r.get("id")
    return {"id": pid, "permalink": f"https://www.facebook.com/{pid}"}


def fb_story(page, image_url):
    tok = page["access_token"]
    photo = call("POST", f"{page['id']}/photos", url=image_url, published="false", access_token=tok)["id"]
    r = call("POST", f"{page['id']}/photo_stories", photo_id=photo, access_token=tok)
    return {"id": r.get("post_id", photo), "permalink": f"https://www.facebook.com/stories/{page['id']}"}


def remove(page):
    """post.json "status": "delete" -> take down what published.json lists (only after the owner confirmed it). "must_contain" guards against a wrong id."""
    bad = []
    for f in sorted(glob.glob("posts/*/post.json")):
        d = os.path.dirname(f); post = json.load(open(f, encoding="utf-8")); pj = os.path.join(d, "published.json")
        want = ("instagram", "facebook", "instagram_story", "facebook_story") if post.get("status") == "delete" else post.get("remove", [])
        if not want or not os.path.exists(pj):
            continue
        out = json.load(open(pj, encoding="utf-8")); dj = os.path.join(d, "deleted.json")
        gone = json.load(open(dj, encoding="utf-8")) if os.path.exists(dj) else {}
        for t in want:
            if t not in out or t in gone:
                continue
            tok = {"access_token": page["access_token"]} if t.startswith("facebook") else {}
            try:
                if t in ("instagram", "facebook"):
                    k = "caption" if t == "instagram" else "message"
                    if post["must_contain"] not in call("GET", out[t]["id"], fields=k, **tok).get(k, ""):
                        raise SystemExit("the live post is not the expected one, left alone")
                ids = [out[t]["id"]]
                if t == "facebook_story":   # a Page story is deleted by its post or photo id, as the Page's own story list gives them
                    st = [x for x in call("GET", f"{page['id']}/stories", fields="post_id,media_id,status,url", **tok).get("data", []) if str(x.get("post_id", "")).split("_")[-1] == out[t]["id"]]
                    print("  story on the Page:", st)
                    ids = [i for x in st for i in (f"{page['id']}_{out[t]['id']}", x.get("media_id")) if i]
                    if not st:
                        raise SystemExit("the story is not in the Page's list (ended, or already deleted)")
                for n, i in enumerate(ids):
                    try:
                        r = call("DELETE", i, **tok); print(f"  {d} {t} {i}:", r)
                        if not r.get("success"):
                            raise SystemExit("the network answered success: false")
                        break
                    except SystemExit:
                        if n == len(ids) - 1:
                            raise
                if t != "facebook_story":
                    try:
                        call("GET", out[t]["id"], fields="id", **tok); still = True
                    except SystemExit:
                        still = False
                    print("  still there:", still)
                gone[t] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                json.dump(gone, open(dj, "w", encoding="utf-8"), indent=1)
            except SystemExit as e:
                bad.append(f"{d} on {t}: {e}"); print("  NOT DELETED", bad[-1])
    return bad


def main():
    if not TOKEN:
        raise SystemExit("META_TOKEN secret is missing. Add it in GitHub: Settings > Secrets and variables > Actions.")
    page, ig = accounts()
    print(f"Token OK. Facebook Page: {page['name']} ({page['id']}) | Instagram: @{ig.get('username')} ({ig['id']})")
    for n, path, f, tok in (("Instagram", ig["id"], "id,permalink,timestamp", TOKEN), ("Facebook", page["id"], "post_id,status,creation_time", page["access_token"])):
        try:
            print(f"Live stories on {n}:", call("GET", f"{path}/stories", fields=f, access_token=tok).get("data"))
        except SystemExit as e:
            print(f"Live stories on {n}: not readable, {e}")
    bad = remove(page)
    todo = []
    for f in sorted(glob.glob("posts/*/post.json")):
        d = os.path.dirname(f)
        post = json.load(open(f, encoding="utf-8"))
        if post.get("status") != "approved":
            continue
        pj = os.path.join(d, "published.json")
        done = json.load(open(pj, encoding="utf-8")) if os.path.exists(pj) else {}
        left = [t for t in post.get("targets", ["instagram", "facebook"]) if t not in done]
        if left:
            todo.append((d, post, left, done))
    if not todo:
        print("No approved posts waiting. Nothing published.")
        if bad:
            raise SystemExit("Not deleted: " + " | ".join(bad))
        return
    failed = []
    for d, post, left, out in todo:
        url = [f"{RAW}/{d}/{i}" for i in post["images"]] if post.get("images") else f"{RAW}/{d}/{post.get('image', 'image.jpg')}"
        story = f"{RAW}/{d}/{'story.jpg' if os.path.exists(os.path.join(d, 'story.jpg')) else post.get('image', 'image.jpg')}"
        print(f"Publishing {d} -> {left}")
        for t in left:
            try:
                if t == "instagram":
                    out[t] = ig_publish(ig["id"], url, post["caption"])
                elif t == "facebook":
                    out[t] = fb_publish(page, url, post["caption"])
                elif t == "instagram_story":
                    out[t] = ig_publish(ig["id"], story, story=True)
                elif t == "facebook_story":
                    out[t] = fb_story(page, story)
                else:
                    raise SystemExit(f"unknown target {t}")
            except SystemExit as e:
                failed.append(f"{d} on {t}: {e}")
                print("  FAILED", failed[-1])
                continue
            out["published_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            print(f"  {t}:", out[t]["permalink"])
            # saved after every network, so a retry never posts twice where it already worked
            json.dump(out, open(os.path.join(d, "published.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if failed:
        raise SystemExit("Not published: " + " | ".join(failed))


if __name__ == "__main__":
    main()
