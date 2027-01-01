"""Buying guides: the pages that answer what people ask before they buy (student laptops, programming and
engineering laptops, checking a used laptop, buying from Root).

Devices, prices and stock always come from products.json at build time, so a guide never shows a sold device or an
old price. A group with nothing in stock drops out of its page by itself.
"""
import re

SLUGS = ["student-laptops", "programming-engineering-laptops", "used-laptop-checklist", "how-to-buy"]
# short names for the footer, the section pages and llms.txt
NAMES = {
    "student-laptops": ("لابتوب للجامعة حسب الميزانية", "Student laptops by budget"),
    "programming-engineering-laptops": ("لابتوب للبرمجة والهندسة", "Laptops for programming and engineering"),
    "used-laptop-checklist": ("كيف تفحص لابتوب مستعمل", "How to check a used laptop"),
    "how-to-buy": ("كيف تشتري من Root", "How to buy from Root"),
}
PUBLISHED = "2027-01-01"
# Not recommended by name until the owner confirms the processor written on their pages (Jan 2027).
# They stay in the shop and in every price range; delete a slug from here to let the guides pick it again.
SKIP = {"dell-latitude-5410", "dell-latitude-5410-touch"}
TIERS = [(0, 400), (400, 600), (600, 850)]

CSS = '''
.gd{max-width:820px;margin:0 auto}
.ghead{padding:22px 0 6px}
.ghead h1{margin:0;font-weight:600;font-size:clamp(28px,4.6vw,44px);line-height:1.25;text-wrap:balance}
html[lang="en"] .ghead h1,html[lang="en"] .gd h2{font-family:var(--f-lat);font-weight:500;text-transform:uppercase}
html[lang="en"] .ghead h1{line-height:1.15}
.ghead .lead{margin:14px 0 0;font-size:17.5px;line-height:1.85}
.upd{margin:12px 0 0;font-size:13.5px;color:var(--muted)}
.gd h2{margin:42px 0 10px;font-weight:600;font-size:clamp(21px,2.8vw,28px);line-height:1.35;text-wrap:balance}
.gd p,.gd li{line-height:1.85}
.gd .tx{margin:0 0 12px;color:var(--muted)}
.gd .tx b,.gd li b{color:var(--ink);font-weight:600}
.gd .tx a,.gd .ul a,.gd .steps a,.gd .req a{color:var(--head)}
.gd bdi{white-space:nowrap}
.ul{margin:0 0 12px;padding-inline-start:20px;color:var(--muted);display:grid;gap:8px}
.picks{display:grid;gap:10px;margin:14px 0 0}
.pick{display:grid;grid-template-columns:104px minmax(0,1fr) auto;gap:16px;align-items:center;padding:12px 16px 12px 12px;border-radius:18px;text-decoration:none;color:var(--ink);transition:transform .2s}
html[dir="rtl"] .pick{padding:12px 12px 12px 16px}
.pick:hover{transform:translateY(-2px)}
.pick .pi{height:78px;display:grid;place-items:center;border-radius:12px;background:var(--hudbg)}
.pick .pi img{max-width:88%;max-height:68px;object-fit:contain}
.pick .pb{display:grid;gap:3px;min-width:0}
.pick .role{font-size:13px;color:var(--cyan-ink);font-weight:600}
.pick .pn{font-family:var(--f-lat);font-weight:500;font-size:17px;line-height:1.3;direction:ltr;text-align:start;overflow-wrap:anywhere}
html[dir="rtl"] .pick .pn,html[dir="rtl"] .pick .ps{text-align:right}
.pick .ps{font-family:var(--f-lat);font-size:13.5px;line-height:1.5;color:var(--muted);direction:ltr;overflow-wrap:anywhere}
.pick .ps i{font-style:normal;white-space:nowrap}
.pick .pc{font-size:13.5px;line-height:1.5;color:var(--muted)}
.pick .pp{font-family:var(--f-lat);direction:ltr;text-align:end;white-space:nowrap}
.pick .pp b{display:block;font-weight:500;font-size:26px;line-height:1.1;color:var(--head);font-variant-numeric:tabular-nums}
.pick .pp small{font-size:12.5px;letter-spacing:.1em;color:var(--cyan-ink);margin-left:3px}
.pick .pp s{font-size:14px;color:var(--faint)}
.gmore{margin:12px 0 0;font-size:15px}
.gmore a{color:var(--head);font-weight:600;text-underline-offset:4px}
.steps{list-style:none;margin:16px 0 0;padding:0;display:grid;gap:10px;counter-reset:s}
.steps li{counter-increment:s;display:grid;grid-template-columns:40px minmax(0,1fr);gap:12px;padding:16px 18px;border-radius:18px}
.steps li::before{content:counter(s,decimal-leading-zero);font-family:var(--f-lat);font-weight:500;font-size:19px;line-height:1.5;color:var(--cyan-ink);direction:ltr}
.steps h3{margin:0 0 2px;font-size:17px;font-weight:600;line-height:1.6}
.steps p{margin:0;color:var(--muted)}
.cmd{display:inline-block;max-width:100%;font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:13.5px;line-height:1.6;padding:1px 9px;border-radius:8px;background:var(--hudbg);color:var(--ink);direction:ltr;unicode-bidi:isolate;overflow-wrap:anywhere}
.req{margin:14px 0 0;border-radius:18px;overflow:hidden}
.req div{display:grid;grid-template-columns:minmax(0,210px) minmax(0,1fr);gap:4px 16px;padding:13px 18px;border-bottom:1px solid var(--line)}
.req div:last-child{border:0}
.req dt{font-weight:600;font-family:var(--f-lat);direction:ltr;text-align:start}
html[dir="rtl"] .req dt{text-align:right}
.req dd{margin:0;color:var(--muted);line-height:1.8}
.gcta{display:flex;align-items:center;justify-content:space-between;gap:14px 20px;flex-wrap:wrap;margin:44px 0 0;padding:22px 24px;border-radius:20px}
.gcta p{margin:0;font-weight:500;flex:1 1 260px;line-height:1.7}
.rel{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0 0}
.rel a{color:var(--ink);text-decoration:none;padding:9px 16px;border-radius:999px;border:1px solid var(--line-2);background:var(--w5);font-size:14.5px}
.rel a:hover{border-color:var(--head)}
@media (max-width:560px){
  .pick,html[dir="rtl"] .pick{grid-template-columns:76px minmax(0,1fr);gap:6px 12px;padding:12px}
  .pick .pi{height:64px;align-self:start;grid-row:1/3}.pick .pi img{max-height:54px}
  .pick .pp{grid-column:2;text-align:start;display:flex;align-items:baseline;gap:10px}
  html[dir="rtl"] .pick .pp{justify-content:flex-end}
  .pick .pp b{font-size:23px}
  .req div{grid-template-columns:1fr}
  .steps li{grid-template-columns:30px minmax(0,1fr);padding:14px}
}
'''


def spec(p, key):
    return next((str(v) for k, v in p.get("specs", []) if k == key), "")


def ram(p):
    m = re.search(r"(\d+)\s*GB", spec(p, "ram"))
    return int(m.group(1)) if m else 0


def storage(p):
    m = re.search(r"(\d+)\s*(TB|GB)", spec(p, "storage"))
    return int(m.group(1)) * (1000 if m.group(2) == "TB" else 1) if m else 0


def is_arm(p):
    return "snapdragon" in spec(p, "cpu").lower()


def h_class(p):
    """A full-power laptop processor: Intel/AMD models whose number ends in H, HX or HS."""
    return bool(re.search(r"\b\d{3,5}H[XS]?\b", spec(p, "cpu")))


def build(c):
    """c: the helpers of build.py. Returns [(slug, title, desc, ld, main)]."""
    bi, E, jd = c.bi, c.E, c.jd
    laps = [p for p in c.visible if p["category"] == "laptop" and p.get("status") == "available"]
    ok = sorted([p for p in laps if p["slug"] not in SKIP and not is_arm(p)], key=lambda p: (p["price"], p["slug"]))
    used = [p for p in laps if p.get("condition") in c.USED]
    new = [p for p in laps if p.get("condition") == "new"]
    arm = [p for p in laps if is_arm(p)]
    year = c.today[:4]
    d = f"{c.today[8:]}/{c.today[5:7]}/{c.today[:4]}"

    def cond(p):
        a, b = c.COND.get(p.get("condition"), ("", ""))
        na, ne = p.get("condition_note_ar") or "", p.get("condition_note_en") or ""
        return a + (f" · {na}" if na else ""), b + (f" · {ne}" if ne else "")

    def link(p):
        return f'<a href="p/{p["slug"]}.html"><bdi dir="ltr">{E(p["name"])}</bdi></a>'

    def row(p, role=None):
        ca, ce = cond(p)
        old = f'<s><span data-jod="{p["old_price"]}">{p["old_price"]}</span></s>' if p.get("old_price") else ""
        return (f'<a class="pick glass" href="p/{p["slug"]}.html"><span class="pi"><img loading="lazy" src="{E(p["image"])}" alt=""></span>'
                f'<span class="pb">{"<span class=role>" + bi(*role) + "</span>" if role else ""}<span class="pn">{E(p["name"])}</span>'
                f'<span class="ps">{chips(p)}</span><span class="pc">{bi(E(ca), E(ce))}</span></span>'
                f'<span class="pp"><b><span data-jod="{p["price"]}">{p["price"]}</span><small data-cu>JD</small></b>{old}</span></a>')

    def chips(p):
        x = (p.get("card_specs") or [])[:4]  # each spec keeps its dot, so a new line never starts with one
        return " ".join(f'<i>{E(v)}{" ·" if k < len(x) - 1 else ""}</i>' for k, v in enumerate(x))

    def picks(rows):
        return '<div class="picks">' + "".join(row(p, r) for p, r in rows) + "</div>"

    def h2(ar, en):
        return f"<h2>{bi(ar, en)}</h2>"

    def tx(ar, en):
        return f'<p class="tx">{bi(ar, en)}</p>'

    def ul(items):
        return '<ul class="ul">' + "".join(f"<li>{bi(a, b)}</li>" for a, b in items) + "</ul>"

    def more(href, ar, en):
        return f'<p class="gmore"><a href="{href}">{bi(ar + " ←", en + " →")}</a></p>'

    def g(slug, ar, en):
        return f'<a href="{slug}.html">{bi(ar, en)}</a>'

    def page(slug, title, h, lead, desc, body, faq, cta, up=None, stock=True):
        """desc: (ar, en) plain text for the meta description; lead: the direct answer, first thing after the h1."""
        rel = "".join(f'<a href="{s}.html">{bi(*NAMES[s])}</a>' for s in SLUGS if s != slug)
        crumb = f'<a href="index.html">{bi("الرئيسية", "Home")}</a>' + (f'<a href="{up[0]}.html">{bi(up[1], up[2])}</a>' if up else "")
        upd = f'<p class="upd">{bi(f"الأجهزة والأسعار محدّثة بتاريخ <bdi>{d}</bdi>، ومن المتوفر عند Root.", f"Devices and prices updated {d}, from what Root has in stock.")}</p>' if stock else ""
        main = f'''  <article class="gd"><nav class="crumbs" aria-label="breadcrumb">{crumb}</nav>
  <div class="ghead"><h1>{bi(*h)}</h1><p class="lead">{bi(*lead)}</p>{upd}</div>
  {body}
  {c.faq_block(faq)}
  <div class="gcta glass"><p>{bi(cta[0], cta[1])}</p><a class="btn pri" target="_blank" rel="noopener" data-product="guide-{slug}" href="{c.wa_link(cta[2])}" data-href-en="{c.wa_link(cta[3])}">{c.WA_USE}{bi("اسألنا على واتساب", "Ask us on WhatsApp")}</a></div>
  {h2("أدلة ثانية بتفيدك", "More guides")}<nav class="rel" aria-label="Guides">{rel}</nav></article>'''
        url = f"{c.BASE}/{slug}"
        trail = [("الرئيسية", c.BASE + "/")] + ([(up[1], f"{c.BASE}/{up[0]}")] if up else []) + [(h[0], url)]
        ld = [{"@context": "https://schema.org", "@type": "Article", "headline": h[0], "alternativeHeadline": h[1], "description": desc[0], "inLanguage": ["ar", "en"],
               "url": url, "mainEntityOfPage": url, "image": f"{c.BASE}/img/og-image.jpg", "datePublished": PUBLISHED, "dateModified": max(c.today, PUBLISHED),
               "author": {"@type": "Organization", "name": "Root Computers", "url": c.BASE + "/"}, "publisher": {"@id": c.BASE + "/#store", "@type": "Organization", "name": "Root Computers"}},
              {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                  {"@type": "ListItem", "position": k + 1, "name": n, "item": u} for k, (n, u) in enumerate(trail)]},
              c.faq_ld(faq)]
        return slug, title, f"{desc[0]} {desc[1]}", ld, main

    out = []

    # ---------- 1. student laptops by budget ----------
    def tier_rows(lo, hi):
        t = [p for p in ok if lo < p["price"] <= hi]
        everything = [p for p in laps if lo < p["price"] <= hi]
        big = [p for p in t if ram(p) >= 16]
        nw = [p for p in t if p.get("condition") == "new"]
        chosen = []
        for p in big[:1] + nw[:1] + big[1:] + t:
            if p not in chosen and len(chosen) < 3:
                chosen.append(p)
        low16 = min((p["price"] for p in everything if ram(p) >= 16), default=None)
        lownew = min((p["price"] for p in everything if p.get("condition") == "new"), default=None)

        def role(p):
            if ram(p) >= 16 and p["price"] == low16:
                return "أقل سعر برام 16GB بهالميزانية", "Lowest price with 16GB RAM in this budget"
            if p.get("condition") == "new" and p["price"] == lownew:
                return "أقل سعر لجهاز جديد بهالميزانية", "Lowest price for a new device in this budget"
            if "360" in " ".join(p.get("card_specs") or []):
                return "شاشة لمس بتلف 360 درجة", "Touchscreen that folds 360 degrees"
            return None
        return [(p, role(p)) for p in sorted(chosen, key=lambda p: (p["price"], p["slug"]))]

    enough = next((p for p in ok if ram(p) >= 16 and storage(p) >= 500), None)
    lead_ar = "لأغلب التخصصات بيكفيك معالج Core i5 أو Ryzen 5 حديث، مع رام 16GB وتخزين SSD سعة 512GB."
    lead_en = "For most majors, a recent Core i5 or Ryzen 5 with 16GB of RAM and a 512GB SSD is enough."
    if enough and enough["price"] == min(p["price"] for p in laps if ram(p) >= 16):
        ca, ce = cond(enough)
        lead_ar += f" أقل سعر عنا الآن برام 16GB هو {link(enough)} بـ{jd(enough['price'])} ({ca})."
        lead_en += f" Our lowest price right now with 16GB is the {link(enough)} at {jd(enough['price'])} ({ce})."
    body = h2("شو المواصفات اللي بتلزم تخصصك؟", "Which specs does your major need?") + ul([
        ("<b>إدارة وحقوق وآداب ولغات:</b> أوفيس وتصفح ومحاضرات أونلاين. رام 8GB بتمشّي الحال، و16GB بتريّحك لسنين أطول.",
         "<b>Business, law, arts and languages:</b> Office, browsing and online lectures. 8GB of RAM works, and 16GB stays comfortable for longer."),
        ("<b>طب وصيدلة وتمريض:</b> ملفات PDF كثيرة وتنقّل كل يوم. ركّز على شاشة 14 إنش وبطارية منيحة، وشاشة اللمس بتفيد بالكتابة على السلايدات.",
         "<b>Medicine, pharmacy and nursing:</b> many PDFs and daily carrying. Look for a 14-inch screen and a good battery. A touchscreen helps you write on slides."),
        ("<b>برمجة وأمن سيبراني وهندسة وعمارة:</b> هاي بدها رام ومعالج أقوى، وأحياناً كرت شاشة. شوف " + '<a href="programming-engineering-laptops.html">دليل البرمجة والهندسة</a>.',
         "<b>Programming, cyber security, engineering and architecture:</b> these need more RAM, a stronger processor and sometimes a graphics card. See the " + '<a href="programming-engineering-laptops.html">programming and engineering guide</a>.'),
    ])
    heads = {TIERS[0]: (f"لابتوب للجامعة لحد {jd(400)}", f"Student laptops up to {jd(400)}"),
             TIERS[1]: (f"من {jd(400)} لـ {jd(600)}", f"From {jd(400)} to {jd(600)}"),
             TIERS[2]: (f"من {jd(600)} لـ {jd(850)}", f"From {jd(600)} to {jd(850)}")}
    texts = {TIERS[0]: ("هون المستعمل ممكن يعطيك رام وتخزين أكثر، والجديد كفالته أطول.", "Here a used laptop can get you more memory and storage, and a new one has a longer warranty."),
             TIERS[1]: ("ميزانية مناسبة لأغلب الطلاب: أجهزة أعمال بحالة الجديد، أو جهاز جديد بالكرتونة.", "A budget that suits most students: like-new business laptops, or a new one in its box."),
             TIERS[2]: ("لمين بده جهاز يكمّل معه بعد التخرج، أو بيشتغل على برامج أثقل.", "For a laptop that carries on after graduation, or for heavier software.")}
    for t in TIERS:
        rows = tier_rows(*t)
        if rows:
            body += h2(*heads[t]) + tx(*texts[t]) + picks(rows)
    body += more("laptops.html", "كل اللابتوبات المتوفرة", "All laptops in stock")
    # a live new-against-used example at nearly the same price, only when stock has one
    pair = min(((n["price"] - u["price"], n["price"], n, u) for n in ok if n.get("condition") == "new" for u in ok
                if u.get("condition") in c.USED and 0 <= n["price"] - u["price"] <= 60 and ram(u) > ram(n)), key=lambda x: x[:2], default=None)
    body += h2("مستعمل ولا جديد بنفس الميزانية؟", "Used or new for the same money?")
    body += tx("الجديد كفالته أطول وبطاريته ما انستعملت. المستعمل بيعطيك مواصفات أعلى بنفس السعر، بس افحصه قبل ما تدفع.",
               "A new laptop has a longer warranty and an unused battery. A used one gets you higher specs for the same price, but check it before you pay.")
    if pair:
        n, u = pair[2], pair[3]
        body += tx(f"مثال من المتوفر الآن: {link(u)} مستعمل بـ{jd(u['price'])} وفيه رام {ram(u)}GB، و{link(n)} جديد بـ{jd(n['price'])} وفيه رام {ram(n)}GB.",
                   f"An example from stock right now: the {link(u)} is used, costs {jd(u['price'])} and has {ram(u)}GB of RAM. The {link(n)} is new, costs {jd(n['price'])} and has {ram(n)}GB.")
    body += more("used-laptop-checklist.html", "كيف تفحص اللابتوب المستعمل", "How to check a used laptop")
    faq = []
    if used:
        r = c.rng(used)
        faq.append(("قديش لازم أحط على لابتوب للجامعة؟", "How much should I spend on a student laptop?",
                    f"بيعتمد على تخصصك. اللابتوبات المستعملة المتوفرة عنا الآن أسعارها {r[0]}" + (f"، والجديدة {c.rng(new)[0]}." if new else "."),
                    f"It depends on your major. Used laptops in stock right now range {r[1]}" + (f", and new ones {c.rng(new)[1]}." if new else ".")))
    faq += [("رام 8GB ولا 16GB للجامعة؟", "8GB or 16GB of RAM for university?",
             "8GB بتكفي للأوفيس والتصفح. إذا بتفتح برامج كثيرة مع بعض، أو تخصصك برمجة أو هندسة، خذ 16GB. وانتبه: رام LPDDR بتكون ملحومة، فما بتقدر تزيدها بعدين.",
             "8GB is enough for Office and browsing. If you keep many programs open, or you study programming or engineering, get 16GB. LPDDR memory is soldered, so it can't be upgraded later."),
            ("i5 ولا i7؟", "Core i5 or Core i7?",
             "جيل المعالج وفئته أهم من الرقم. i5 من جيل حديث ممكن يكون أسرع من i7 أقدم منه بكم جيل، وللدراسة العادية i5 بيكفي.",
             "The generation and class matter more than the number. A recent i5 can be faster than an i7 from several generations earlier, and an i5 is enough for ordinary study."),
            c.Q_INBOX]
    if arm:
        a = arm[0]
        faq.append(("لابتوب بمعالج Snapdragon بزبط للجامعة؟", "Does a Snapdragon laptop work for university?",
                    f"للأوفيس والتصفح والمحاضرات آه. بس تأكد من برامج تخصصك قبل، لأن معالجه من نوع ARM، وبرامج مثل Revit وSOLIDWORKS بتطلب معالج Intel أو AMD. عنا منه {link(a)} بـ{jd(a['price'])}.",
                    f"For Office, browsing and lectures, yes. Check your major's software first, because its processor is ARM-based, and programs such as Revit and SOLIDWORKS ask for an Intel or AMD one. We have the {link(a)} at {jd(a['price'])}."))
    faq.append(c.Q_PAY)
    out.append(page("student-laptops", f"أحسن لابتوب للجامعة في الأردن {year} حسب الميزانية | Best student laptops in Jordan - Root",
                    ("أحسن لابتوب للجامعة في الأردن حسب ميزانيتك", "Best laptops for university students in Jordan, by budget"), (lead_ar, lead_en),
                    ("دليل اختيار لابتوب الجامعة في الأردن: المواصفات حسب التخصص، وأجهزة متوفرة بأسعارها لحد 400 و600 و850 دينار، جديد ومستعمل بكفالة.",
                     "How to choose a student laptop in Jordan: specs by major, and devices in stock with prices, new and used with warranty."),
                    body, faq, ("احكيلنا تخصصك وميزانيتك، ومنقترحلك جهاز من المتوفر.", "Tell us your major and budget, and we'll suggest a device from stock."
                                , "مرحباً Root، بدي لابتوب للجامعة.\nتخصصي: \nميزانيتي: ", "Hi Root, I need a laptop for university.\nMy major: \nMy budget: "),
                    up=("laptops", "لابتوبات", "Laptops")))

    # ---------- 2. programming and engineering ----------
    code = [p for p in ok if ram(p) >= 16 and h_class(p) and not c.has_gpu(p)]
    gpu = [p for p in ok if c.has_gpu(p)]
    gname = lambda p: re.sub(r"^(NVIDIA |AMD )?(GeForce )?", "", next((x for x in p.get("card_specs") or [] if re.search(r"RTX|GTX|Radeon RX|Quadro|T\d{3,4}", x)), spec(p, "gpu")))
    c_ = "https://www.autodesk.com/support/technical/article/System-requirements-for-AutoCAD-2027-including-Specialized-Toolsets"
    a_ = "https://www.autodesk.com/support/technical/article/System-requirements-for-Revit-2027-products"
    s_ = "https://www.solidworks.com/support/system-requirements"
    n_ = "https://developer.android.com/studio/install"
    src = lambda u: f' <a href="{u}" target="_blank" rel="noopener">{bi("المصدر", "Source")}</a>'
    body = h2("شو بتطلب البرامج نفسها؟", "What do the programs themselves ask for?")
    body += tx("هاي متطلبات الشركات المصنّعة، مش رأينا:", "These are the makers' own requirements, not our opinion:")
    body += '<dl class="req glass">' + "".join(f"<div><dt>{n}</dt><dd>{bi(x, y)}{s}</dd></div>" for n, x, y, s in [
        ("AutoCAD 2027", "رام 16GB كحد أدنى و32GB موصى فيها، وكرت شاشة بذاكرة 2GB على الأقل.", "16GB of RAM at minimum and 32GB recommended, with at least 2GB of graphics memory.", src(c_)),
        ("Revit 2027", "رام 16GB كحد أدنى، ومعالج Intel أو AMD، وكرت شاشة بذاكرة 4GB أو أكثر.", "16GB of RAM at minimum, an Intel or AMD processor, and a graphics card with 4GB of memory or more.", src(a_)),
        ("SOLIDWORKS 2026 / 2027", "رام 16GB كحد أدنى و32GB موصى فيها.", "16GB of RAM at minimum and 32GB recommended.", src(s_)),
        ("Android Studio", "رام 16GB إذا بدك تشغّل المحاكي (Emulator)، وبينصحوا بمعالج فئة H بدل فئة U.", "16GB of RAM to run the emulator, and an H-class processor is advised over a U-class one.", src(n_)),
    ]) + "</dl>"
    if code:
        rows = [(p, None) for p in code[:2]]
        nw = next((p for p in code if p.get("condition") == "new"), None)
        rows += [(p, None) for p in ([nw] if nw and nw not in code[:2] else code[2:3])]
        body += h2("لابتوب للبرمجة والأمن السيبراني", "Laptops for programming and cyber security")
        body += tx("هون الأهم الرام والمعالج، مش كرت الشاشة. إذا بتشغّل أنظمة وهمية (VM) للأمن السيبراني، كل نظام بياخذ حصته من الرام، فـ16GB هي البداية المنطقية. هدول رامهم 16GB ومعالجهم من فئة H:",
                   "Memory and processor matter most here, not the graphics card. If you run virtual machines for cyber security, each one takes its own share of RAM, so 16GB is the sensible start. These have 16GB and an H-class processor:")
        body += picks(rows)
    if gpu:
        strong = [p for p in gpu if ram(p) >= 16]
        ch = []
        for p in strong[:1] + gpu[:1] + strong[1:] + gpu:
            if p not in ch and len(ch) < 3:
                ch.append(p)
        ch.sort(key=lambda p: (p["price"], p["slug"]))
        body += h2("لابتوب للهندسة والعمارة والتصميم 3D", "Laptops for engineering, architecture and 3D design")
        t_ar, t_en = "الريفيت والسوليدوركس والرندر بدهم كرت شاشة منفصل. هدول كلهم كرتهم منفصل.", "Revit, SOLIDWORKS and rendering call for a dedicated graphics card. All of these have one."
        if any(ram(p) < 16 for p in ch):
            t_ar += " وانتبه للرام، لأن اللي رامه 8GB أقل من الحد الأدنى لهالبرامج. اسألنا عن زيادة الرام قبل ما تطلب."
            t_en += " Watch the memory: a model with 8GB is below the minimum these programs ask for. Ask us about adding RAM before you order."
        body += tx(t_ar, t_en) + picks([(p, (f'كرت <bdi dir="ltr">{E(gname(p))}</bdi> ورام {ram(p)}GB', f"{E(gname(p))} graphics and {ram(p)}GB of RAM")) for p in ch])
    body += more("laptops.html", "كل اللابتوبات المتوفرة", "All laptops in stock")
    faq = [("بيشتغل أوتوكاد على لابتوب بدون كرت شاشة منفصل؟", "Does AutoCAD run on a laptop without a dedicated graphics card?",
            "الرسم ثنائي الأبعاد عادةً بيشتغل على كرت مدمج حديث، بس Autodesk بتطلب كرت بذاكرة 2GB على الأقل. للمشاريع الكبيرة والـ3D خذ جهاز بكرت منفصل.",
            "2D drafting usually runs on recent integrated graphics, but Autodesk asks for at least 2GB of graphics memory. For large projects and 3D, get a dedicated card."),
           ("كم رام بلزمني للبرمجة؟", "How much RAM do I need for programming?",
            "16GB لأغلب الشغل. 8GB بتمشي للبدايات وللويب البسيط، بس محاكي Android Studio لحاله بيطلب جهاز رامه 16GB.",
            "16GB for most work. 8GB is fine for first steps and simple web work, but the Android Studio emulator alone asks for a 16GB machine."),
           ("لابتوب الجيمنج بينفع للهندسة؟", "Is a gaming laptop good for engineering?",
            "آه، لأنه بيجي بكرت شاشة منفصل ومعالج قوي. بالمقابل بيكون أثقل، وبطاريته عادةً أقصر من لابتوب الأعمال.",
            "Yes, because it comes with a dedicated graphics card and a strong processor. In return it's heavier, and its battery usually lasts less than a business laptop's."),
           ("بتزيدوا الرام والتخزين؟", "Do you upgrade memory and storage?",
            'آه، منضيف رام أو منركّب SSD إذا الجهاز بيسمح. ابعتلنا الموديل على واتساب. <a href="repair.html">الصيانة والترقية</a>',
            'Yes, we add RAM or fit an SSD when the device allows it. Send us the model on WhatsApp. <a href="repair.html">Repair and upgrades</a>'),
           c.Q_PAY]
    if arm:
        faq.insert(1, ("لابتوب Snapdragon بينفع للهندسة؟", "Is a Snapdragon laptop good for engineering?",
                       "ما بننصح فيه لهالتخصصات، لأن Revit وSOLIDWORKS بيطلبوا معالج Intel أو AMD، ومعالج Snapdragon من نوع ARM.",
                       "We don't recommend it for these majors, because Revit and SOLIDWORKS ask for an Intel or AMD processor, and Snapdragon is ARM-based."))
    out.append(page("programming-engineering-laptops", "لابتوب للبرمجة والهندسة في الأردن: المواصفات والأسعار | Engineering laptops in Jordan - Root",
                    ("لابتوب للبرمجة والهندسة في الأردن: شو المواصفات اللي بتلزمك؟", "Laptops for programming and engineering in Jordan: the specs you need"),
                    ("للبرمجة والأمن السيبراني خذ رام 16GB ومعالج من فئة H. للريفيت والسوليدوركس والتصميم 3D زيد عليهم كرت شاشة منفصل بذاكرة 4GB أو أكثر.",
                     "For programming and cyber security, get 16GB of RAM and an H-class processor. For Revit, SOLIDWORKS and 3D design, add a dedicated graphics card with 4GB of memory or more."),
                    ("مواصفات لابتوب البرمجة والأمن السيبراني والهندسة والعمارة: متطلبات AutoCAD وRevit وSOLIDWORKS الرسمية، وأجهزة متوفرة في الأردن بأسعارها.",
                     "Laptop specs for programming, cyber security, engineering and architecture, with official software requirements and devices in stock in Jordan."),
                    body, faq, ("احكيلنا شو البرامج اللي بتشتغل عليها وميزانيتك، ومنقترحلك جهاز.", "Tell us the programs you use and your budget, and we'll suggest a device.",
                                "مرحباً Root، بدي لابتوب للبرمجة أو الهندسة.\nالبرامج اللي بستخدمها: \nميزانيتي: ", "Hi Root, I need a laptop for programming or engineering.\nPrograms I use: \nMy budget: "),
                    up=("laptops", "لابتوبات", "Laptops")))

    # ---------- 3. checking a used laptop ----------
    cmd = lambda x: f'<code class="cmd">{x}</code>'
    dell = "https://www.dell.com/support/kbdoc/en-us/000130117"
    ms = "https://learn.microsoft.com/en-us/windows-hardware/design/minimum/supported/windows-11-25h2-supported-intel-processors"
    steps = [
        (("طابق المواصفات مع الإعلان", "Match the specs with the listing"),
         f"افتح {cmd('Settings &gt; System &gt; About')} وشوف المعالج والرام. وللتخزين وكرت الشاشة اضغط {cmd('Ctrl + Shift + Esc')} وافتح Performance.",
         f"Open {cmd('Settings &gt; System &gt; About')} for the processor and RAM. For storage and graphics, press {cmd('Ctrl + Shift + Esc')} and open Performance."),
        (("افحص صحة البطارية", "Check the battery's health"),
         f"افتح Command Prompt واكتب {cmd('powercfg /batteryreport')}، وبيطلعلك ملف بمجلد المستخدم. قارن Full Charge Capacity مع Design Capacity: كل ما قربوا من بعض البطارية أحسن. Dell بتنصح بتغييرها إذا نزلت تحت 40%." + src(dell),
         f"Open Command Prompt and type {cmd('powercfg /batteryreport')}. It saves a file in your user folder. Compare Full Charge Capacity with Design Capacity: the closer they are, the better. Dell advises replacing the battery below 40%." + src(dell)),
        (("افحص الشاشة", "Check the screen"), "افتح صورة بيضا وصورة سودا على كامل الشاشة، وعلّي الإضاءة للآخر. دوّر على نقاط ميتة أو خطوط أو بقع.",
         "Open a white picture and a black one full screen, with brightness at maximum. Look for dead pixels, lines or patches."),
        (("جرّب كل زر بالكيبورد والتاتش باد", "Try every key and the touchpad"), "افتح Notepad واكتب كل الأحرف والأرقام، وجرّب الضغط والسحب على التاتش باد.",
         "Open Notepad and type every letter and number, then click and scroll with the touchpad."),
        (("المنافذ والشاحن", "Ports and charger"), "ركّب فلاشة على كل منفذ USB، وجرّب HDMI والسماعات إذا بتقدر، وتأكد إن الجهاز بيشحن من شاحنه.",
         "Plug a USB stick into every port, try HDMI and headphones if you can, and make sure the laptop charges from its own charger."),
        (("الكاميرا والصوت والواي فاي", "Camera, sound and Wi-Fi"), "افتح تطبيق Camera وسجّل فيديو قصير، وبهيك بتفحص الكاميرا والمايك والسماعات مع بعض. وبعدها اشبك على الواي فاي.",
         "Open the Camera app and record a short video, which tests the camera, microphone and speakers together. Then connect to Wi-Fi."),
        (("صحة قرص التخزين", "Storage health"), f"افتح PowerShell واكتب {cmd('Get-PhysicalDisk')}. لازم يكون مكتوب Healthy تحت HealthStatus.",
         f"Open PowerShell and type {cmd('Get-PhysicalDisk')}. HealthStatus should say Healthy."),
        (("ويندوز 11 والتفعيل", "Windows 11 and activation"),
         f"من {cmd('Settings &gt; System &gt; Activation')} لازم تكون الحالة Active. ولمعالجات Intel، ويندوز 11 بيدعم الجيل الثامن وطالع." + src(ms),
         f"In {cmd('Settings &gt; System &gt; Activation')} the state should be Active. For Intel processors, Windows 11 supports the 8th generation and later." + src(ms)),
        (("الكفالة مكتوبة", "Get the warranty in writing"), "اسأل عن مدتها وشو بتغطي، وشو بيصير إذا خربت قطعة. وخلّيها مكتوبة، ولو برسالة واتساب.",
         "Ask how long it lasts, what it covers and what happens when a part fails. Have it in writing, even in a WhatsApp message."),
    ]
    body = h2("9 أشياء افحصها قبل ما تدفع", "9 things to check before you pay")
    body += '<ol class="steps">' + "".join(f'<li class="glass"><div><h3>{bi(*t)}</h3><p>{bi(a, b)}</p></div></li>' for t, a, b in steps) + "</ol>"
    body += h2("كيف بيصير الفحص عند Root؟", "How does checking work at Root?")
    body += tx('بتعمل هالفحص وقت ما يوصلك الجهاز، وما بتدفع إلا بعد ما تتأكد إنه مثل ما هو مكتوب على صفحته. بعد الاستلام ما في إرجاع، فخذ وقتك بالفحص. وأي عطل تقني بعدها بنعالجه ضمن <a href="warranty.html">الكفالة</a>.',
               'You run these checks when the laptop arrives, and you pay only once it matches its page. There are no returns after delivery, so take your time. Any technical fault after that is handled under the <a href="warranty.html">warranty</a>.')
    newest = sorted([p for p in ok if p.get("condition") in c.USED], key=lambda p: (-int((p.get("added") or "0").replace("-", "")), p["price"]))[:3]
    if newest:
        body += h2("لابتوبات مستعملة متوفرة الآن", "Used laptops in stock now") + picks([(p, None) for p in newest])
        body += more("used-laptops.html", "كل اللابتوبات المستعملة", "All used laptops")
    faq = [("شو الفرق بين مستعمل ومجدد وجديد بالكرتونة؟", "What's the difference between used, refurbished and new in box?",
            "الجديد بالكرتونة ما انستعمل. المستعمل إله صاحب قبلك وبينباع بحالته. المجدد (Refurbished) مستعمل انفحص وتصلّح قبل البيع، فاسأل مين جدّده وشو تغيّر فيه.",
            "New in box has never been used. Used had an owner before you and is sold as it is. Refurbished is a used device that was checked and repaired before sale, so ask who did it and what was replaced."),
           ("لابتوب مستعمل بيستاهل؟", "Is a used laptop worth it?",
            "آه إذا فحصته وعليه كفالة. لابتوبات الأعمال المستعملة مثل Dell Latitude وLenovo ThinkPad وHP EliteBook بتعطيك مواصفات أعلى من الجديد بنفس السعر غالباً.",
            "Yes, if you check it and it has a warranty. Used business laptops such as Dell Latitude, Lenovo ThinkPad and HP EliteBook often give you higher specs than a new one at the same price."),
           ("شو كفالة المستعمل عند Root؟", "What warranty do Root's used laptops have?",
            'كفالة شهرين: إذا صارت مشكلة تقنية مش من سوء استخدام، منغيّر القطعة الخربانة مجاناً أو منغيّر الجهاز. الشاحن مش مشمول. <a href="warranty.html">سياسة الكفالة</a>',
            'Two months: if a technical fault appears that isn\'t caused by misuse, we replace the faulty part free of charge or replace the device. Chargers are not covered. <a href="warranty.html">Warranty policy</a>'),
           c.Q_PAY]
    out.append(page("used-laptop-checklist", "كيف تفحص لابتوب مستعمل قبل الشراء: 9 خطوات | How to check a used laptop - Root",
                    ("كيف تفحص لابتوب مستعمل قبل ما تشتريه؟", "How to check a used laptop before you buy it"),
                    ("قبل ما تدفع، طابق المعالج والرام مع الإعلان، وافحص البطارية والشاشة والكيبورد والمنافذ، وتأكد إن ويندوز مفعّل والكفالة مكتوبة. كل الأوامر اللي تحت موجودة بويندوز وما بدها برامج.",
                     "Before you pay, match the processor and RAM with the listing, check the battery, screen, keyboard and ports, and make sure Windows is activated and the warranty is in writing. Every command below is built into Windows."),
                    ("فحص لابتوب مستعمل قبل الشراء بـ9 خطوات: المواصفات، صحة البطارية، الشاشة، الكيبورد، المنافذ، التخزين، تفعيل ويندوز والكفالة.",
                     "Check a used laptop in 9 steps: specs, battery health, screen, keyboard, ports, storage, Windows activation and warranty."),
                    body, faq, ("عندك سؤال عن لابتوب مستعمل معيّن؟ ابعتلنا اسمه.", "Have a question about a particular used laptop? Send us its name.",
                                "مرحباً Root، عندي سؤال عن لابتوب مستعمل: ", "Hi Root, I have a question about a used laptop: "),
                    up=("used-laptops", "لابتوبات مستعملة", "Used laptops"), stock=bool(newest)))

    # ---------- 4. how buying from Root works ----------
    steps = [
        (("اختار الجهاز", "Choose the device"), 'كل جهاز إله صفحة فيها سعره ومواصفاته وحالته وكفالته. وإذا مش لاقي طلبك، <a href="index.html#request">ابعتلنا المواصفات</a> ومنوفره لك.',
         'Every device has a page with its price, specs, condition and warranty. If you can\'t find what you want, <a href="index.html#request">send us the specs</a> and we\'ll source it.'),
        (("اطلبه على واتساب", "Order on WhatsApp"), "اضغط «اطلبه على واتساب» بصفحة الجهاز، والرسالة بتكون جاهزة باسمه وسعره. منأكدلك التوفر ومنرتب التوصيل.",
         "Tap “Order on WhatsApp” on the device page, and the message is ready with its name and price. We confirm it's available and arrange delivery."),
        (("منوصّله لعندك", "We deliver it to you"), f"التوصيل لكل مناطق المملكة: {jd(3)} داخل عمّان و{jd(5)} لباقي المحافظات. المجموع مع التوصيل مكتوب على صفحة كل جهاز.",
         f"We deliver across Jordan: {jd(3)} in Amman and {jd(5)} elsewhere. Each device page shows the total with delivery."),
        (("افحصه وبعدين ادفع", "Check it, then pay"), 'بتشغّل الجهاز وبتفحصه وقت الاستلام، وبتدفع بعد ما تتأكد إنه مثل ما هو مكتوب. <a href="used-laptop-checklist.html">شو تفحص؟</a>',
         'You turn it on and check it when it arrives, and pay once you\'re sure it matches the listing. <a href="used-laptop-checklist.html">What to check</a>'),
    ]
    body = h2("كيف بتطلب، خطوة بخطوة", "How to order, step by step")
    body += '<ol class="steps">' + "".join(f'<li class="glass"><div><h3>{bi(*t)}</h3><p>{bi(a, b)}</p></div></li>' for t, a, b in steps) + "</ol>"
    body += h2("الكفالة بعد الشراء", "Warranty after you buy") + ul([
        ("<b>المستعمل:</b> كفالة شهرين من Root. وفي أجهزة لسا عليها كفالة الشركة، ومكتوبة على صفحتها.", "<b>Used:</b> a 2-month Root warranty. Some devices are still under the maker's warranty, which is written on their page."),
        ("<b>الجديد:</b> كفالته ومدتها مكتوبة على صفحة كل جهاز.", "<b>New:</b> the warranty and its length are written on each device page."),
        ("<b>مش مشمول:</b> الشواحن، والأعطال من سوء الاستخدام.", "<b>Not covered:</b> chargers, and faults caused by misuse."),
        ("<b>الإرجاع:</b> ما في إرجاع أو استبدال بعد الاستلام، عشان هيك بتفحص قبل ما تدفع.", "<b>Returns:</b> there are no returns or exchanges after delivery, which is why you check before paying."),
    ]) + more("warranty.html", "سياسة الكفالة كاملة", "Full warranty policy")
    body += h2("كيف بتتأكد قبل ما تشتري من متجر أونلاين؟", "How can you be sure before buying from an online store?")
    body += tx('لا تحوّل مبلغ قبل ما تشوف الجهاز، واقرأ تقييمات الناس، واطلب الكفالة مكتوبة. عند Root الدفع على الأجهزة بعد المعاينة، وبتقدر تقرأ <a href="feedback.html">آراء الزبائن وتقييماتهم على Google</a>.',
               'Don\'t transfer money before you see the device, read what people say, and ask for the warranty in writing. At Root you pay for devices after checking them, and you can read <a href="feedback.html">customer feedback and Google reviews</a>.')
    faq = [("Root محل ولا متجر إلكتروني؟", "Is Root a shop or an online store?",
            "Root متجر إلكتروني بالأردن. بتختار من الموقع، والجهاز بيوصل لعندك.", "Root is an online store in Jordan. You choose on the site and the device comes to you."),
           ("متى بدفع؟", "When do I pay?",
            "للأجهزة: بعد ما تستلم وتفحص. لتراخيص البرامج: بتدفع، وبعدها مباشرة منبعتلك مفتاح التفعيل.", "For devices: after you receive and check them. For software licenses: you pay, and we send the activation key right after."),
           c.Q_INBOX,
           ("بتوصلوا لإربد والعقبة والزرقاء؟", "Do you deliver to Irbid, Aqaba and Zarqa?",
            f"آه، منوصّل لكل محافظات المملكة. التوصيل خارج عمّان {jd(5)}.", f"Yes, we deliver to every governorate. Delivery outside Amman is {jd(5)}."),
           ("كيف بطلب الكفالة إذا خرب الجهاز؟", "How do I use the warranty if something fails?",
            "راسلنا على واتساب باسم الجهاز ووصف المشكلة.", "Message us on WhatsApp with the device name and a description of the problem.")]
    out.append(page("how-to-buy", "كيف تشتري لابتوب أونلاين من Root: التوصيل والدفع والكفالة | How to buy from Root, Jordan",
                    ("كيف تشتري من Root: الطلب والتوصيل والدفع والكفالة", "How to buy from Root: ordering, delivery, payment and warranty"),
                    (f"بتختار الجهاز من الموقع وبتطلبه على واتساب، ومنوصّله لأي مكان بالأردن، وبتدفع بعد ما تفحصه. التوصيل {jd(3)} داخل عمّان و{jd(5)} لباقي المحافظات.",
                     f"You choose a device on the site and order on WhatsApp, we deliver anywhere in Jordan, and you pay after checking it. Delivery is {jd(3)} in Amman and {jd(5)} elsewhere."),
                    ("طريقة الطلب من Root في الأردن: توصيل لكل المملكة بـ3 دنانير داخل عمّان و5 لباقي المحافظات، والدفع بعد معاينة الجهاز، وكفالة مكتوبة.",
                     "How ordering from Root in Jordan works: delivery across the country, payment after you check the device, and a written warranty."),
                    body, faq, ("لسا عندك سؤال قبل ما تطلب؟", "Still have a question before you order?", "مرحباً Root، عندي سؤال قبل ما أطلب: ", "Hi Root, I have a question before I order: "), stock=False))
    return out
