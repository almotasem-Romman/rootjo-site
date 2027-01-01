#!/usr/bin/env python3
"""Build rootjo.com from site.html + products.json (v2 light design).

Usage:  python3 build.py [--out OUT_DIR]
Output: OUT/index.html (live page), OUT/index.preview.html (claude.ai preview body),
        OUT/p/<slug>.html, OUT/<section>.html, OUT/img/..., OUT/sitemap.xml, OUT/robots.txt, OUT/CNAME, OUT/.nojekyll
Config: config.json -> {"ga_id": "G-XXXX", "base_url": "https://rootjo.com"}
Shared CSS: the /*@base*/ and /*@card*/ blocks of site.html are reused by the product and section pages,
so the home page stays the single source of the design tokens and the product card.
"""
import json
from currency import CUR_CSS, CUR_BTN, CUR_JS
import guides
import os, re, shutil, sys, html, datetime, math
from urllib.parse import quote

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else os.path.join(HERE, "out")
cfg = {"ga_id": "", "base_url": "https://rootjo.com", "whatsapp": "962799167971"}
if os.path.exists(os.path.join(HERE, "config.json")):
    cfg.update(json.load(open(os.path.join(HERE, "config.json"), encoding="utf-8")))
BASE = cfg["base_url"].rstrip("/")
WA = cfg["whatsapp"]
products = json.load(open(os.path.join(HERE, "products.json"), encoding="utf-8"))
for p in products:  # an entry without a brand takes it from its name, so no card or page shows an empty one
    if not p.get("brand"):
        p["brand"] = "Microsoft" if re.match(r"(?i)(microsoft|windows|office)\b", p["name"]) else p["name"].split()[0]
visible = [p for p in products if p.get("status") != "hidden"]
TODAY = datetime.date.today()
today = TODAY.isoformat()
E = html.escape
# Root on Google Maps (the place number inside the g.page review link; the Business Profile id opens a nameless place)
MAPS = "https://www.google.com/maps?cid=517672390299109371"

if os.path.exists(OUT):
    shutil.rmtree(OUT)
os.makedirs(os.path.join(OUT, "p"))
shutil.copytree(os.path.join(HERE, "img"), os.path.join(OUT, "img"))

src = open(os.path.join(HERE, "site.html"), encoding="utf-8").read()
BASE_CSS = re.search(r"/\*@base\*/(.*?)/\*@end\*/", src, re.S).group(1)
FAQ_CSS = "\n".join(l for l in src.splitlines() if re.match(r"\.(faq|qa)[ {\[]", l)) + "\n"
CARD_CSS = re.search(r"/\*@card\*/(.*?)/\*@end\*/", src, re.S).group(1)
FONTS = re.search(r'<link rel="stylesheet" href="(https://fonts\.googleapis\.com[^"]+)"', src).group(1)

# ---------- shared vocab ----------
LBL = {
    "cpu": ("المعالج", "Processor"), "ram": ("الذاكرة", "Memory"), "storage": ("التخزين", "Storage"),
    "display": ("الشاشة", "Display"), "gpu": ("كرت الشاشة", "Graphics"), "wifi": ("الشبكة", "Wireless"),
    "ports": ("المنافذ", "Ports"), "keyboard": ("لوحة المفاتيح", "Keyboard"), "security": ("الحماية", "Security"),
    "weight": ("الوزن", "Weight"), "battery": ("البطارية", "Battery"), "os": ("نظام التشغيل", "Operating system"),
    "warranty": ("الكفالة", "Warranty"), "users": ("المستخدمين", "Users"), "duration": ("المدة", "Duration"),
    "devices": ("الأجهزة", "Devices"), "platforms": ("الأنظمة", "Platforms"), "cloud": ("التخزين السحابي", "Cloud storage"),
    "apps": ("التطبيقات", "Apps"), "monitor": ("الشاشة المرفقة", "Monitor"), "inbox": ("داخل العلبة", "In the box"), "type": ("النوع", "Type"), "license": ("الترخيص", "License"), "color": ("اللون", "Color"), "other": ("أخرى", "Other"),
    "panel": ("نوع اللوحة", "Panel"), "refresh": ("معدل التحديث", "Refresh rate"), "hdr": ("الألوان و HDR", "Color & HDR"),
    "eyecare": ("راحة العين", "Eye care"), "audio": ("الصوت", "Audio"), "mount": ("التثبيت والإمالة", "Mount & tilt"),
    "camera": ("الكاميرا", "Camera"), "npu": ("الذكاء الاصطناعي", "AI engine"), "charger": ("الشاحن", "Charger"),
    "cooling": ("التبريد", "Cooling"), "case": ("الكيس", "Case"), "psu": ("مزود الطاقة", "Power supply"),
    "connection": ("التوصيل", "Connection"), "mic": ("المايكروفون", "Microphone"), "controls": ("أزرار التحكم", "Controls"), "cable": ("الكيبل", "Cable"),
    "colors": ("دقة الألوان", "Color accuracy"), "usbhub": ("منافذ USB", "USB hub"),
}
COND = {"new": ("جديد بالكرتونة", "New in box"), "open-box": ("جديد بدون كرتونة", "New, no box"),
        "used": ("مستعمل", "Used"), "like-new": ("مستعمل بحالة الجديد", "Used, like new"), "digital": ("ترخيص رقمي", "Digital license")}
CAT_LAT = {"laptop": "Laptop", "desktop": "Desktop", "monitor": "Monitor", "accessory": "Accessory", "license": "License"}
CSLUG = {"laptop": "laptops", "desktop": "desktops", "monitor": "monitors", "accessory": "accessories", "license": "licenses", "repair": "repair"}
PERKS = {
    "win11": ("ويندوز 11 برو أصلي", "Genuine Windows 11 Pro", '<rect x="3" y="3" width="8" height="8"/><rect x="13" y="3" width="8" height="8"/><rect x="3" y="13" width="8" height="8"/><rect x="13" y="13" width="8" height="8"/>'),
    "office": ("أوفيس برو بلس أصلي", "Genuine MS Office Pro Plus", '<path d="M4 6l9-3 7 3v12l-7 3-9-3z"/><path d="M13 3v18"/>'),
    "gift": ("هدية: شنطة وماوس لاسلكي", "Free gift: bag and wireless mouse", '<rect x="3" y="8" width="18" height="13" rx="1"/><path d="M12 8v13M3 12h18M12 8c-2-4-6-4-6-1s4 1 6 1c2 0 6 2 6-1s-4-3-6 1"/>'),
    "gift_mouse": ("هدية: ماوس لاسلكي", "Free gift: wireless mouse", '<rect x="3" y="8" width="18" height="13" rx="1"/><path d="M12 8v13M3 12h18"/>'),
    "macos": ("نظام macOS الأصلي", "Genuine macOS", '<path d="M12 3l1.8 4.7 4.7 1.8-4.7 1.8L12 16l-1.8-4.7-4.7-1.8 4.7-1.8z"/>'),
    "delivery": ("توصيل لكل المملكة، الدفع بعد الاستلام والمعاينة", "Delivery across Jordan, pay after you receive and check it", '<path d="M3 6h11v10H3zM14 9h4l3 3v4h-7"/><circle cx="7" cy="17" r="2"/><circle cx="17" cy="17" r="2"/>'),
}
SECTIONS = [
    ("laptop", "لابتوبات", "Laptops", "جديد بالكرتونة ومستعمل بحالة ممتازة، وكل جهاز بكفالة واضحة.", "New in box and used in excellent condition, each with a clear warranty."),
    ("desktop", "كمبيوترات مكتبية", "Desktops", "كمبيوترات جاهزة أو تجميع حسب ميزانيتك.", "Ready-made desktops, or one built to your budget."),
    ("monitor", "شاشات", "Monitors", "شاشات جديدة بالكرتونة وبكفالة.", "New-in-box monitors with warranty."),
    ("accessory", "إكسسوارات", "Accessories", "سماعات وإكسسوارات كمبيوتر أصلية وجديدة بالكرتونة.", "Original, new-in-box headsets and computer accessories."),
    ("license", "تراخيص البرامج", "Software licenses", "ويندوز وأوفيس ومايكروسوفت 365 أصلي، والمفتاح بيوصلك بعد الدفع مباشرة.", "Genuine Windows, Office and Microsoft 365, with the key sent right after payment."),
    ("repair", "الصيانة والتجهيز", "Repair & setup", "فحص وإصلاح وترقية وتهيئة لجهازك، ومنعطيك التكلفة قبل أي شغل.", "Diagnosis, repair, upgrades and setup for your device, with the cost quoted before any work."),
]
USED = ("used", "like-new")
USED_SLUG = "used-laptops"
def _avail_in(cat, conds=None):
    return [p for p in visible if p["category"] == cat and p.get("status") == "available" and (not conds or p.get("condition") in conds)]
def _jd(n):
    return f'<bdi dir="ltr"><span data-jod="{n}">{n}</span> <span data-cu>JD</span></bdi>'
def _range(items):
    """(ar, en) price range of what is in stock, always taken from products.json so it never goes stale."""
    v = sorted(p["price"] for p in items)
    return (f"من {_jd(v[0])} لـ {_jd(v[-1])}", f"from {_jd(v[0])} to {_jd(v[-1])}") if len(v) > 1 and v[0] != v[-1] else (_jd(v[0]), _jd(v[0]))
def _faq_price(items, q_ar, q_en, what_ar, what_en):
    if not items:
        return []
    r = _range(items)
    return [(q_ar, q_en, f"{what_ar} المتوفرة حالياً {r[0]}، والسعر مكتوب على كل واحد منها.", f"{what_en} in stock right now range {r[1]}, and every one has its price on it.")]
Q_PAY = ("كيف التوصيل والدفع؟", "How do delivery and payment work?",
         f"منوصّل لكل مناطق المملكة: {_jd(3)} داخل عمّان و{_jd(5)} لباقي المحافظات. بتفحص الجهاز وقت الاستلام وبعدين بتدفع.",
         f"We deliver across Jordan: {_jd(3)} in Amman and {_jd(5)} elsewhere. You check the device when it arrives, then you pay.")
_W2 = ("إذا صار بالجهاز مشكلة تقنية مش ناتجة عن سوء استخدام، منغيّر القطعة الخربانة مجاناً أو منغيّر الجهاز. الشواحن غير مشمولة بالكفالة.",
       "If a technical fault appears that isn't caused by misuse, we replace the faulty part free of charge or replace the device. Chargers are not covered.")
WLINK = ' <a href="warranty.html">' + '%s</a>'
Q_INBOX = ("شو بيجي مع اللابتوب؟", "What comes with the laptop?",
           "أغلب لابتوبات ويندوز بتيجي مع ويندوز 11 برو وأوفيس برو بلس أصليين، وهدية شنطة وماوس لاسلكي. اللي بيجي مع كل جهاز مكتوب على صفحته.",
           "Most Windows laptops come with genuine Windows 11 Pro and Office Pro Plus, plus a free bag and wireless mouse. Each device page lists what is included.")
# SEO per section page: h1 (ar, en), <title>, intro (ar, en), FAQ [(q_ar, q_en, a_ar, a_en)]
PAGES = {
    "laptop": dict(h=("لابتوبات جديدة ومستعملة في الأردن", "New and used laptops in Jordan"),
        title="لابتوبات جديدة ومستعملة في الأردن | Laptops in Jordan - Root",
        intro=("لابتوبات جديدة بالكرتونة ومستعملة بحالة ممتازة، وكل جهاز كفالته مكتوبة عليه. التوصيل لكل المملكة، وبتدفع بعد ما تفحص الجهاز.",
               "New-in-box laptops and used ones in excellent condition, each with its warranty written on it. We deliver across Jordan, and you pay after checking the device."),
        faq=_faq_price(_avail_in("laptop"), "قديش أسعار اللابتوبات عند Root؟", "How much do laptops cost at Root?", "أسعار اللابتوبات", "Laptops")
            + [("شو الفرق بالكفالة بين الجديد والمستعمل؟", "How does the warranty differ between new and used?",
                "اللابتوب الجديد عليه كفالته المكتوبة على صفحته، والمستعمل عليه كفالة شهرين من Root. وفي أجهزة مستعملة لسا عليها كفالة الشركة، وبتلاقيها مكتوبة على الجهاز.",
                "A new laptop carries the warranty written on its page, and a used one carries a 2-month Root warranty. Some used devices are still under the maker's warranty, which is written on the device."),
               Q_INBOX, Q_PAY]),
    "used": dict(h=("لابتوبات مستعملة بكفالة في الأردن", "Used laptops in Jordan, with warranty"),
        title="لابتوبات مستعملة بكفالة في الأردن | Used laptops in Jordan - Root",
        intro=("لابتوبات مستعملة بحالة ممتازة من Dell وHP وLenovo وغيرها، وكفالتها مكتوبة على كل جهاز. التوصيل لكل المملكة، وبتدفع بعد ما تفحص الجهاز.",
               "Used laptops in excellent condition from Dell, HP, Lenovo and others, with the warranty written on each one. We deliver across Jordan, and you pay after checking the device."),
        faq=_faq_price(_avail_in("laptop", USED), "قديش أسعار اللابتوبات المستعملة؟", "How much do used laptops cost?", "أسعار اللابتوبات المستعملة", "Used laptops")
            + [("شو كفالة اللابتوب المستعمل؟", "What warranty does a used laptop have?",
                "كفالة شهرين من Root. " + _W2[0] + " وفي أجهزة لسا عليها كفالة الشركة، وبتلاقيها مكتوبة على الجهاز." + WLINK % "سياسة الكفالة كاملة",
                "A 2-month Root warranty. " + _W2[1] + " Some devices are still under the maker's warranty, which is written on the device." + WLINK % "Full warranty policy"),
               ("بقدر أفحص الجهاز قبل ما أدفع؟", "Can I check the device before I pay?",
                "أكيد. بتفحصه وقت الاستلام، وما بتدفع إلا بعد ما تتأكد إنه مثل ما هو موصوف. بعد الاستلام ما في إرجاع أو استبدال، وأي عطل تقني بنعالجه ضمن الكفالة.",
                "Yes. You check it when it arrives and pay only once you're sure it matches the listing. There are no returns or exchanges after delivery, and any technical fault is handled under the warranty."),
               ("شو أفحص بلابتوب مستعمل وقت الاستلام؟", "What should I check on a used laptop when it arrives?",
                "شغّله وتأكد من الشاشة والكيبورد والكاميرا والسماعات والواي فاي والمنافذ، وجرّبه على البطارية وعلى الشاحن، وقارن المعالج والرام والتخزين مع المكتوب على صفحته.",
                "Turn it on and check the screen, keyboard, camera, speakers, Wi-Fi and ports. Run it on battery and on the charger, and compare the processor, memory and storage with its page."),
               Q_INBOX, Q_PAY]),
    "desktop": dict(h=("كمبيوترات مكتبية في الأردن", "Desktop computers in Jordan"),
        title="كمبيوترات مكتبية وتجميعات في الأردن | Desktops in Jordan - Root",
        intro=("كمبيوترات جاهزة للشغل والألعاب، أو تجميع حسب ميزانيتك. التوصيل لكل المملكة، وبتدفع بعد ما تفحص الجهاز.",
               "Ready-made desktops for work and gaming, or one built to your budget. We deliver across Jordan, and you pay after checking the device."),
        faq=_faq_price(_avail_in("desktop"), "قديش أسعار الكمبيوترات المكتبية؟", "How much do desktops cost?", "أسعار الكمبيوترات", "Desktops")
            + [("بتجمّعوا كمبيوتر حسب الميزانية؟", "Do you build a PC to a budget?",
                "آه. احكيلنا على واتساب ميزانيتك وشو بدك تستخدم الجهاز، ومنرد عليك بالخيارات والأسعار.",
                "Yes. Tell us your budget and what you'll use it for on WhatsApp, and we reply with options and prices."),
               ("شو كفالة الكمبيوتر المكتبي؟", "What warranty does a desktop have?",
                "كل كمبيوتر كفالته مكتوبة عليه وعلى صفحته." + WLINK % "سياسة الكفالة كاملة",
                "Each desktop has its warranty written on it and on its page." + WLINK % "Full warranty policy"), Q_PAY]),
    "monitor": dict(h=("شاشات كمبيوتر في الأردن", "Computer monitors in Jordan"),
        title="شاشات كمبيوتر جديدة بكفالة في الأردن | Monitors in Jordan - Root",
        intro=("شاشات جديدة بالكرتونة وبكفالة، للشغل والألعاب والتصميم. التوصيل لكل المملكة، وبتدفع بعد ما تفحص الشاشة.",
               "New-in-box monitors with warranty, for work, gaming and design. We deliver across Jordan, and you pay after checking the monitor."),
        faq=_faq_price(_avail_in("monitor"), "قديش أسعار الشاشات؟", "How much do monitors cost?", "أسعار الشاشات", "Monitors")
            + [("شو كفالة الشاشات؟", "What warranty do monitors have?",
                "كل شاشة جديدة كفالتها مكتوبة عليها وعلى صفحتها." + WLINK % "سياسة الكفالة كاملة",
                "Every new monitor has its warranty written on it and on its page." + WLINK % "Full warranty policy"), Q_PAY]),
    "accessory": dict(h=("سماعات وإكسسوارات كمبيوتر في الأردن", "Headsets and computer accessories in Jordan"),
        title="سماعات وإكسسوارات كمبيوتر في الأردن | Accessories in Jordan - Root",
        intro=("سماعات وإكسسوارات أصلية وجديدة بالكرتونة، للشغل والدراسة والاجتماعات. التوصيل لكل المملكة، وبتدفع بعد ما تفحص القطعة.",
               "Original, new-in-box headsets and accessories for work, study and meetings. We deliver across Jordan, and you pay after checking the item."),
        faq=_faq_price(_avail_in("accessory"), "قديش أسعار السماعات والإكسسوارات؟", "How much do headsets and accessories cost?", "أسعار الإكسسوارات", "Accessories")
            + [("شو الفرق بين سماعة USB وسماعة 3.5mm؟", "What's the difference between a USB and a 3.5mm headset?",
                "سماعة USB بتشبك على منفذ USB بالكمبيوتر وبتشتغل مباشرة. سماعة 3.5mm بتشبك على مدخل السماعات، فبتزبط على الكمبيوتر وعلى أي موبايل فيه هاد المدخل.",
                "A USB headset plugs into the computer's USB port and works right away. A 3.5mm headset uses the headphone jack, so it works with a computer and with any phone that has that jack."), Q_PAY]),
    "license": dict(h=("تراخيص ويندوز وأوفيس في الأردن", "Windows and Office licenses in Jordan"),
        title="تراخيص ويندوز وأوفيس في الأردن | Software licenses - Root",
        intro=("ويندوز وأوفيس ومايكروسوفت 365 أصلي وبرامج ثانية، والمفتاح بيوصلك بعد الدفع مباشرة.",
               "Genuine Windows, Office and Microsoft 365, plus other software, with the key sent right after payment."),
        faq=_faq_price(_avail_in("license"), "قديش أسعار التراخيص؟", "How much do licenses cost?", "أسعار التراخيص", "Licenses")
            + [("كيف بيوصلني الترخيص؟", "How do I get the license?",
                "التراخيص رقمية: منبعتلك مفتاح التفعيل بعد الدفع مباشرة.", "Licenses are digital: we send you the activation key right after payment."),
               ("شو أعمل إذا ما زبط التفعيل؟", "What if activation doesn't work?",
                "راسلنا على واتساب ومنساعدك بالتفعيل.", "Message us on WhatsApp and we'll help you activate it.")]),
    "repair": dict(h=("صيانة وتجهيز لابتوبات وكمبيوترات", "Laptop and PC repair and setup"),
        title="صيانة لابتوبات وكمبيوترات في الأردن | Laptop repair - Root",
        intro=("فحص وإصلاح وترقية وتهيئة لجهازك في الأردن، ومنعطيك التكلفة قبل أي شغل.",
               "Diagnosis, repair, upgrades and setup for your device in Jordan, with the cost quoted before any work."),
        faq=[("بعرف التكلفة قبل ما تصلحوا الجهاز؟", "Will I know the cost before the repair?",
              "آه. منفحص الجهاز ومنحدد المشكلة ومنعطيك التكلفة قبل أي إصلاح.", "Yes. We check the device, find the fault and give you the cost before any repair."),
             ("بترقّوا الرام والتخزين؟", "Do you upgrade memory and storage?",
              "آه، منضيف رام أو منركّب SSD. ابعتلنا موديل جهازك على واتساب.", "Yes, we add RAM or fit an SSD. Send us your device's model on WhatsApp."),
             ("كيف بحجز صيانة؟", "How do I book a repair?",
              "اختار الخدمة واضغط «احجز على واتساب»، واكتبلنا شو المشكلة.", "Pick a service, tap “Book on WhatsApp” and tell us the problem.")]),
}
REPAIR = [
    ("$ diagnose --quote-first", "فحص وتشخيص", "Diagnosis", "نفحص الجهاز ونحدد المشكلة ونعطيك التكلفة قبل أي إصلاح.", "We check the device, find the fault and give you the cost before any repair.", "مرحباً Root، بدي أفحص جهازي. المشكلة: ", "Hi Root, I'd like my device checked. The problem: "),
    ("$ install --windows --office", "تثبيت ويندوز وأوفيس", "Windows & Office setup", "تثبيت نظام نظيف مع تفعيل أصلي وتعريفات كاملة.", "A clean install with genuine activation and all drivers.", "مرحباً Root، بدي تثبيت ويندوز وأوفيس على جهازي. ", "Hi Root, I'd like Windows and Office installed on my device. "),
    ("$ upgrade --ram --ssd", "ترقية الرام والتخزين", "RAM & SSD upgrades", "نرفع سرعة جهازك بإضافة رام أو تركيب SSD.", "Speed up your device with more RAM or an SSD.", "مرحباً Root، بدي أرقّي جهازي (رام / SSD). موديل الجهاز: ", "Hi Root, I'd like to upgrade my device (RAM / SSD). Model: "),
    ("$ clean --tune-up", "تنظيف وتحسين الأداء", "Cleaning & tune-up", "تنظيف داخلي وتحسين أداء الجهاز وحرارته.", "Internal cleaning and a tune-up for speed and temperature.", "مرحباً Root، بدي تنظيف وصيانة لجهازي. ", "Hi Root, I'd like my device cleaned and tuned up. "),
]


def bi(ar, en, tag="span"):
    return f'<{tag} class="t-ar">{ar}</{tag}><{tag} class="t-en">{en}</{tag}>'


HEARD_AR = "\n\nكيف عرفت عنّا؟ (Google / Instagram / ذكاء اصطناعي مثل ChatGPT أو Gemini / صديق): "
HEARD_EN = "\n\nHow did you hear about us? (Google / Instagram / AI like ChatGPT or Gemini / a friend): "

def wa_link(text):
    # every WhatsApp message ends with "how did you hear about us?" so the owner can see where customers come from
    heard = HEARD_AR if any("\u0600" <= ch <= "\u06ff" for ch in text) else HEARD_EN
    return f"https://wa.me/{WA}?text={quote(text.rstrip() + heard)}"


def offer_on(p):
    return bool(p.get("offer_until")) and p.get("status") != "sold" and TODAY <= datetime.date.fromisoformat(p["offer_until"])


def offer_tag(p, plain):
    u = p["offer_until"]
    return f'<span class="tag offer" data-until="{u}" data-added="{p.get("added") or ""}" data-plain="{plain}">Offer · {u[8:]}/{u[5:7]}</span>'


def new_tag(p, plain):
    """The page script turns this back into the plain tag once the 10 days pass, without waiting for a rebuild."""
    return f'<span class="tag new" data-added="{p["added"]}" data-plain="{plain}">New in</span>'


LAST_TAG = '<span class="tag offer">Last one</span>'


def is_new(p):
    if not p.get("added") or p.get("status") == "sold":
        return False
    try:
        d = (TODAY - datetime.date.fromisoformat(p["added"])).days
    except ValueError:
        return False
    return 0 <= d <= 10


def hud_label(x, cat):
    v = str(x).lower()
    if cat == "monitor":
        for pat, lab in [(r'"|inch', "SIZE"), (r"hz|ms\b", "REFRESH"), (r"\bips\b|\bva\b|oled|tn\b", "PANEL"), (r"hdr|srgb|dci", "COLOR"),
                         (r"usb|hdmi|dp\b", "PORTS"), (r"stand|pivot|height|vesa", "STAND"), (r"\d+:\d+", "RATIO")]:
            if re.search(pat, v):
                return lab
        return "SPEC"
    if cat == "accessory":
        for pat, lab in [(r"mic\b", "MIC"), (r"control|mute", "CONTROLS"), (r"usb|jack|bluetooth|wireless", "CONNECTION"), (r"cable", "CABLE"), (r"stereo|driver|\bhd\b|sound", "AUDIO")]:
            if re.search(pat, v):
                return lab
        return "SPEC"
    if cat == "license":
        for pat, lab in [(r"person|user", "USERS"), (r"month|year|lifetime|permanent", "TERM"), (r"device|pc\b", "DEVICES"), (r"cloud", "CLOUD")]:
            if re.search(pat, v):
                return lab
        return "TYPE"
    if re.search(r"gpu|rtx|gtx|radeon|geforce|quadro|t1000|t500|arc a|nvidia", v) and "cpu" not in v:
        return "GPU"
    for pat, lab in [(r"cpu|chip|core|ryzen|xeon|celeron|pentium|snapdragon|apple|\ba1[0-9]\b|\bm[1-5]\b", "CPU"), (r"ddr|lpddr|ram|unified|^\d+ ?gb$", "RAM"),
                     (r"ssd|nvme|hdd|\btb\b", "SSD"), (r'"|inch|fhd|qhd|uhd|wuxga|oled|retina|touch', "DISPLAY"), (r"wi-?fi|bluetooth", "WIRELESS")]:
        if re.search(pat, v):
            return lab
    return "SPEC"


def order_msgs(p):
    share = f"rootjo.com/p/{p['slug']}"
    n = p["name"]
    if p.get("status") == "sold":
        return (f"مرحباً Root، {n} غير متوفر حالياً. في إشي مشابه؟\n{share}", f"Hi Root, {n} is out of stock. Do you have something similar?\n{share}")
    return (f"مرحباً Root، بدي أطلب: {n} بسعر {p['price']} JD\n{share}", f"Hi Root, I'd like to order: {n} ({p['price']} JD)\n{share}")


WA_USE = '<svg viewBox="0 0 24 24"><use href="#wa-i"/></svg>'
WA_SYMBOL = re.search(r'(<svg width="0" height="0"[^>]*>.*?</svg>)', src, re.S).group(1)


def card(p, pre, bilingual=True):
    """Product card, same markup as the home page's JS card()."""
    sold = p.get("status") == "sold"
    c = COND.get(p.get("condition"), ("", ""))
    na, ne = p.get("condition_note_ar") or "", p.get("condition_note_en") or ""
    ctext_ar = E(c[0]) + (f" · {E(na)}" if na else "")
    ctext_en = E(c[1]) + (f" · {E(ne)}" if ne else "")
    ctext = bi(ctext_ar, ctext_en) if bilingual else ctext_ar
    m_ar, m_en = order_msgs(p)
    hud = "".join(f"<li><em>{hud_label(x, p['category'])}</em>{E(x)}</li>" for x in (p.get("card_specs") or [])[:4])
    plain = "Used" if p.get("condition") in ("used", "like-new") else "Digital" if p.get("condition") == "digital" else "New"
    if sold:
        tag = '<span class="tag">Sold out</span>'
    elif offer_on(p):
        tag = offer_tag(p, plain)
    elif p.get("last_one"):
        tag = LAST_TAG
    elif is_new(p):
        tag = new_tag(p, plain)
    else:
        tag = f'<span class="tag">{plain}</span>'
    url = f"{pre}p/{p['slug']}.html"
    lab_ar = "اطلب مشابه" if sold else "اطلبه"
    lab_en = "Ask for similar" if sold else "Order"
    label = bi(lab_ar, lab_en) if bilingual else lab_ar
    hen = f' data-href-en="{wa_link(m_en)}"' if bilingual else ""
    old = f'<s><span data-jod="{p["old_price"]}">{p["old_price"]}</span> <span data-cu>JD</span></s>' if p.get("old_price") else ""
    return (f'<article class="card{" sold" if sold else ""}">'
            f'<div class="cmeta"><span>{CAT_LAT.get(p["category"], "")} · {E(p.get("brand") or "")}</span>{tag}</div>'
            f'<a class="cimg" href="{url}" tabindex="-1" aria-hidden="true"><img loading="lazy" src="{pre}{E(p["image"])}" alt=""></a>'
            f'<div class="cbody"><h3 class="cname"><a href="{url}">{E(p["name"])}</a></h3>'
            f'<div class="ccond {E(p.get("condition", ""))}">{ctext}</div>'
            + (f'<ul class="hud">{hud}</ul>' if hud else "") + "</div>"
            f'<a class="buy" target="_blank" rel="noopener" data-product="{E(p["slug"])}" href="{wa_link(m_ar)}"{hen}><span class="l">{WA_USE}{label}</span>'
            f'<span class="p">{old}<b><span data-jod="{p["price"]}">{p["price"]}</span><small data-cu>JD</small></b></span></a></article>')


# ---------- home page ----------
def home_sort(p):
    return (p.get("status") == "sold", not p.get("pinned"), "".join(chr(0x10FFFF - ord(ch)) for ch in (p.get("added") or "")))

N_SOLD = sum(p.get("status") == "sold" for p in visible)


def sold_btn(bilingual=True):
    """one button at the end of a list instead of all the sold devices"""
    return f'<a class="soldbtn" href="sold.html"><span>{bi("أجهزة انباعت", "Sold devices") if bilingual else "أجهزة انباعت"}</span><b>{N_SOLD}</b><i></i></a>' if N_SOLD else ""


grid0 = "".join(card(p, "", bilingual=False) for p in sorted(visible, key=home_sort) if p.get("status") != "sold") + sold_btn(False)
data = json.dumps(visible, ensure_ascii=False).replace("</", "<\\/")
# official brand logos of the brands strip (brands.json: Simple Icons / Iconify "logos" files, not redrawn)
BRANDS = "".join(f'<symbol id="lg-{x["id"]}" viewBox="{x["vb"]}">{x["body"]}</symbol>' for x in json.load(open(os.path.join(HERE, "brands.json"), encoding="utf-8")) if not x["as_text"])  # as_text: the owner of the mark asks for a licence, so the strip shows the name
body = src.replace("__CUR_CSS__", CUR_CSS).replace("__CUR_BTN__", CUR_BTN).replace("__CUR_JS__", CUR_JS).replace("__PRODUCTS__", data).replace("__GA_ID__", cfg["ga_id"]).replace("__GRID__", grid0).replace("__BRANDS__", BRANDS)
open(os.path.join(OUT, "index.preview.html"), "w", encoding="utf-8").write(body)

_qs = dict(re.findall(r'data-i18n="(q\d+)">([^<]+)<', body)); _as = dict(re.findall(r'data-i18n="(a\d+)">([^<]+)<', body))
FAQ_LD = json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "inLanguage": "ar",
    "mainEntity": [{"@type": "Question", "name": _qs[k], "acceptedAnswer": {"@type": "Answer", "text": _as["a" + k[1:]]}} for k in sorted(_qs, key=lambda x: int(x[1:]))]}, ensure_ascii=False)
GA_SNIPPET = (f'<script async src="https://www.googletagmanager.com/gtag/js?id={cfg["ga_id"]}"></script>\n'
    f'<script>window.__gaHead=1;window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag("js",new Date());gtag("config","{cfg["ga_id"]}");</script>\n') if cfg["ga_id"] else ""
THEME = "#eef0f3"
STORE_LD = json.dumps({"@context": "https://schema.org", "@type": ["Store", "ComputerStore"], "@id": BASE + "/#store",
    "name": "Root Computers", "alternateName": ["Root", "روت", "روت للكمبيوتر", "Root Jordan", "روت الأردن", "Root - Your Tech Partner"], "url": BASE + "/",
    "logo": {"@type": "ImageObject", "@id": BASE + "/#logo", "url": BASE + "/img/logo.png", "contentUrl": BASE + "/img/logo.png",
             "width": 509, "height": 333, "caption": "Root Computers logo"},
    "image": [BASE + "/img/og-image.jpg", BASE + "/img/logo.png", BASE + "/img/favicon.png"],
    "description": "Online store in Jordan selling new and used laptops, desktops, monitors, accessories and genuine software licenses, with warranty, delivery across Jordan and payment after the customer receives and checks the device. متجر إلكتروني أردني للابتوبات والكمبيوترات الجديدة والمستعملة بكفالة.",
    "telephone": "+" + WA, "email": "info@rootjo.com",
    "contactPoint": [{"@type": "ContactPoint", "telephone": "+962799167971", "contactType": "sales", "availableLanguage": ["ar", "en"]},
                     {"@type": "ContactPoint", "telephone": "+962791851390", "contactType": "customer service", "availableLanguage": ["ar", "en"]}],
    "address": {"@type": "PostalAddress", "addressCountry": "JO"},
    "areaServed": {"@type": "Country", "name": "Jordan"}, "currenciesAccepted": "JOD", "paymentAccepted": "Cash on delivery",
    "knowsAbout": ["used laptops", "new laptops", "gaming laptops", "business laptops", "Windows licenses", "Microsoft Office licenses", "laptop repair"],
    "sameAs": ["https://www.instagram.com/rootcomputers/", "https://www.facebook.com/p/RootComputers-61565581462215/", MAPS],
    "hasMerchantReturnPolicy": {"@type": "MerchantReturnPolicy", "applicableCountry": "JO",
                                "returnPolicyCategory": "https://schema.org/MerchantReturnNotPermitted", "url": BASE + "/warranty"}}, ensure_ascii=False)
SITE_LD = json.dumps({"@context": "https://schema.org", "@type": "WebSite", "@id": BASE + "/#website", "url": BASE + "/",
    "name": "Root Computers", "alternateName": ["Root", "روت", "Root Jordan"], "inLanguage": ["ar", "en"],
    "publisher": {"@id": BASE + "/#store"}}, ensure_ascii=False)
LIST_LD = json.dumps({"@context": "https://schema.org", "@type": "ItemList", "itemListElement": [
    {"@type": "ListItem", "position": k + 1, "url": f"{BASE}/p/{p['slug']}", "name": p["name"]} for k, p in enumerate([q for q in visible if q.get("status") != "sold"])]}, ensure_ascii=False)
head = f'''<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
{GA_SNIPPET}<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="description" content="Root متجر إلكتروني أردني للابتوبات الجديدة والمستعملة بكفالة: مستعمل بكفالة شهرين، توصيل لكل المملكة والدفع بعد الاستلام والمعاينة، مع ويندوز وأوفيس أصلي. Root is an online store in Jordan for new and used laptops, desktops and monitors with warranty and delivery.">
<meta name="theme-color" content="{THEME}">
<link rel="canonical" href="{BASE}/">
<meta property="og:title" content="Root | لابتوبات جديدة ومستعملة بكفالة في الأردن">
<meta property="og:description" content="لابتوبات وكمبيوترات وشاشات جديدة ومستعملة، تراخيص برامج، وصيانة. New and used laptops, licenses and repair in Jordan.">
<meta property="og:type" content="website">
<meta property="og:url" content="{BASE}/">
<meta property="og:image" content="{BASE}/img/og-image.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Root Computers logo - Your Tech Partner">
<meta property="og:site_name" content="Root Computers">
<meta property="og:locale" content="ar_JO">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="Root | لابتوبات جديدة ومستعملة بكفالة في الأردن">
<meta name="twitter:image" content="{BASE}/img/og-image.jpg">
<meta name="twitter:image:alt" content="Root Computers logo - Your Tech Partner">
<link rel="icon" type="image/png" href="img/favicon.png">
<script>(function(){{var l="ar";try{{l=localStorage.getItem("root-lang")||l}}catch(e){{}}if(location.hash==="#en")l="en";if(location.hash==="#ar")l="ar";document.documentElement.lang=l;try{{if(localStorage.getItem("root-theme")==="dark"){{document.documentElement.dataset.theme="dark";var tc=document.querySelector('meta[name=theme-color]');if(tc)tc.content="#0a0f1f"}}}}catch(e){{}};document.documentElement.dir=l==="en"?"ltr":"rtl"}})();</script>
<script type="application/ld+json">{STORE_LD}</script>
<script type="application/ld+json">{SITE_LD}</script>
<script type="application/ld+json">{FAQ_LD}</script>
<script type="application/ld+json">{LIST_LD}</script>
'''
body_live = re.sub(r'<meta name="claude:viewport-fit-sides"[^>]*>\n?', "", body)
assert body_live.count("</style>") == 1
live = head + body_live.replace("</style>", "\n</style>\n</head>\n<body ontouchstart="">", 1) + "\n</body>\n</html>\n"
open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(live)

# ---------- shared shell for product + section pages ----------
SUB_CSS = BASE_CSS + CARD_CSS + CUR_CSS + '''
html[lang="ar"] .t-en,html[lang="en"] .t-ar{display:none!important}
body{padding-bottom:30px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(258px,1fr));gap:16px}
.k{display:block;font-family:var(--f-lat);font-size:12.5px;letter-spacing:.3em;text-transform:uppercase;color:var(--cyan-ink)}
.crumbs{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin:26px 0 6px;font-size:14px;color:var(--muted)}
.crumbs a{text-decoration:none;color:var(--muted);padding:4px 10px;border-radius:999px;border:1px solid var(--line);background:var(--w5)}
.crumbs a:hover{color:var(--ink);border-color:var(--line-2)}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:9px;min-height:52px;padding-inline:22px;border-radius:14px;text-decoration:none;font-weight:500;font-size:16px;border:1px solid transparent;cursor:pointer;transition:background .2s,border-color .2s,transform .2s}
.btn:hover{transform:translateY(-1px)}
.btn svg{width:19px;height:19px;flex:none;fill:currentColor}
.btn.pri{background:var(--navy);color:var(--on-navy)}
.btn.pri:hover{background:var(--navy-hi)}
.btn.sec{border-color:var(--line-2);color:var(--ink);background:var(--w5)}
.btn.sec:hover{border-color:var(--head)}
.glass{background:var(--w70);border:1px solid var(--edge);box-shadow:0 1px 0 var(--hi) inset,0 24px 50px -40px rgba(15,23,48,.5);backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px)}
.foot{margin-top:60px;padding-block:28px 40px;border-top:1px solid var(--line)}
.foot .wrap{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;color:var(--muted);font-size:13.5px}
.foot .lat{letter-spacing:.14em;text-transform:uppercase;font-size:12px}
.foot a{color:var(--muted)}
.foot .seclinks{justify-content:flex-start;gap:4px 18px;margin-bottom:14px;font-size:14.5px}
.foot .seclinks a{color:var(--ink);text-decoration:none;padding-block:6px}
.foot .seclinks a:hover{text-decoration:underline;text-underline-offset:4px}
.foot .glinks a{color:var(--muted)}
@media (max-width:520px){.ibtn.solid .lbl{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
'''

THEME_JS = '''(function(){var h=document.documentElement,b=document.getElementById("themeBtn");
function dark(){return h.dataset.theme==="dark"}
function sync(){var d=dark();if(b){b.setAttribute("aria-pressed",d?"true":"false");b.setAttribute("aria-label",h.lang==="en"?(d?"Switch to light mode":"Switch to dark mode"):(d?"التبديل إلى الوضع الفاتح":"التبديل إلى الوضع الداكن"))}var m=document.querySelector('meta[name="theme-color"]');if(m)m.content=d?"#0a0f1f":"#eef0f3"}
sync();
if(b)b.addEventListener("click",function(){if(dark())delete h.dataset.theme;else h.dataset.theme="dark";try{localStorage.setItem("root-theme",dark()?"dark":"light")}catch(e){}sync();window.dispatchEvent(new Event("resize"))});
new MutationObserver(sync).observe(h,{attributes:true,attributeFilter:["lang"]});})();'''

FIELD_JS = '''
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var cv = document.getElementById("field"), ctx = cv.getContext("2d"), W, H, G = [], mx = -1e4, my = -1e4, t0 = performance.now();
  var CH = ">_{}[]/\\\\;:#$=+<>01RT".split("");
  function size() { var dpr = Math.min(window.devicePixelRatio || 1, 2); W = innerWidth; H = innerHeight; cv.width = W * dpr; cv.height = H * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    var n = Math.min(80, Math.floor(W * H / 16000)); G = []; for (var k = 0; k < n; k++) G.push({ x: Math.random() * W, y: Math.random() * H, s: 13 + Math.random() * 15, a: .15 + Math.random() * .12, v: .05 + Math.random() * .14, c: CH[(Math.random() * CH.length) | 0], ph: Math.random() * 6.28 }); }
  function DK() { return document.documentElement.dataset.theme === "dark"; }
  function blob(x, y, r, rgb, a) { var g = ctx.createRadialGradient(x, y, 0, x, y, r); g.addColorStop(0, "rgba(" + rgb + "," + a + ")"); g.addColorStop(1, "rgba(" + rgb + ",0)"); ctx.fillStyle = g; ctx.fillRect(x - r, y - r, r * 2, r * 2); }
  function frame(now) { var t = (now - t0) / 1000, R = Math.max(W, H) * .5; ctx.clearRect(0, 0, W, H);
    blob(W * (.22 + .08 * Math.sin(t * .11)), H * (.25 + .1 * Math.cos(t * .09)), R, "40,205,228", DK() ? .10 : .14);
    blob(W * (.8 + .07 * Math.cos(t * .08)), H * (.7 + .1 * Math.sin(t * .1)), R * .9, DK() ? "80,110,230" : "27,42,82", DK() ? .16 : .09);
    for (var k = 0; k < G.length; k++) { var g = G[k];
      if (!reduce) { g.y -= g.v; g.x += Math.sin(t * .3 + g.ph) * .08; if (g.y < -30) { g.y = H + 30; g.x = Math.random() * W; } }
      var dx = g.x - mx, dy = g.y - my, near = Math.max(0, 1 - Math.sqrt(dx * dx + dy * dy) / 170), a = g.a * (.75 + .25 * Math.sin(t * .8 + g.ph)) + near * .25;
      ctx.font = "300 " + g.s + "px 'Chakra Petch', monospace"; ctx.fillStyle = near > .05 ? (DK() ? "rgba(79,216,236," : "rgba(11,142,164,") + a.toFixed(3) + ")" : (DK() ? "rgba(150,185,255," : "rgba(27,42,82,") + a.toFixed(3) + ")"; ctx.fillText(g.c, g.x, g.y); } }
  function loop(now) { if (!document.hidden) frame(now); requestAnimationFrame(loop); }
  size(); frame(performance.now());
  addEventListener("resize", function () { size(); frame(performance.now()); });
  addEventListener("pointermove", function (e) { mx = e.clientX; my = e.clientY; }, { passive: true });
  if (!reduce) requestAnimationFrame(loop);
'''


def sec_links(pre):
    links = [(CSLUG["laptop"], "لابتوبات", "Laptops"), (USED_SLUG, "لابتوبات مستعملة", "Used laptops")] + [(CSLUG[c], a, e) for c, a, e, _, _ in SECTIONS if c != "laptop"]
    return '<nav class="wrap seclinks" aria-label="Sections">' + "".join(f'<a href="{pre}{sl}.html">{bi(E(a), E(e))}</a>' for sl, a, e in links) + "</nav>" + guide_links(pre)


def guide_links(pre):
    return '<nav class="wrap seclinks glinks" aria-label="Guides">' + "".join(f'<a href="{pre}{s}.html">{bi(*guides.NAMES[s])}</a>' for s in guides.SLUGS) + "</nav>"


def shell(*, pre, title, desc, canonical, og_image, og_type, ld, css, main, where):
    return f'''<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
{GA_SNIPPET}<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:image" content="{og_image}">
<meta property="og:url" content="{canonical}">
<meta property="og:site_name" content="Root Computers">
<meta property="og:locale" content="ar_JO">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{E(title)}">
<meta name="twitter:image" content="{og_image}">
<meta name="theme-color" content="{THEME}">
<link rel="icon" type="image/png" href="{pre}img/favicon.png">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{FONTS}">
<script>(function(){{var l="ar";try{{l=localStorage.getItem("root-lang")||l}}catch(e){{}}if(location.hash==="#en")l="en";if(location.hash==="#ar")l="ar";document.documentElement.lang=l;try{{if(localStorage.getItem("root-theme")==="dark"){{document.documentElement.dataset.theme="dark";var tc=document.querySelector('meta[name=theme-color]');if(tc)tc.content="#0a0f1f"}}}}catch(e){{}};document.documentElement.dir=l==="en"?"ltr":"rtl"}})();</script>
{"".join(chr(10) * (k > 0) + '<script type="application/ld+json">' + json.dumps(x, ensure_ascii=False) + "</script>" for k, x in enumerate(ld if isinstance(ld, list) else [ld]))}
<style>{css}</style>
</head>
<body ontouchstart="">
<canvas id="field" aria-hidden="true"></canvas>
<header class="top"><div class="wrap bar">
  <a class="logo" href="{pre}index.html" aria-label="Root"><img class="lg-l" src="{pre}img/logo.png" alt="Root Computers logo"><img class="lg-d" src="{pre}img/logo-light-on-dark.png" alt="Root Computers logo"><span class="lname">Root</span></a>
  <div class="tools">
    {CUR_BTN}
    <button type="button" class="ibtn" id="langBtn"><span class="t-ar">EN</span><span class="t-en lang-ar">عربي</span></button>
    <button type="button" class="ibtn theme" id="themeBtn" aria-label="الوضع الداكن"><svg class="t-moon" viewBox="0 0 24 24"><path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5Z"/></svg><svg class="t-sun" viewBox="0 0 24 24"><circle cx="12" cy="12" r="4"/><path d="M12 2.5v2.2M12 19.3v2.2M2.5 12h2.2M19.3 12h2.2M5.3 5.3l1.6 1.6M17.1 17.1l1.6 1.6M18.7 5.3l-1.6 1.6M6.9 17.1l-1.6 1.6"/></svg></button>
    <a class="ibtn solid" target="_blank" rel="noopener" data-product="{E(where)}" href="{wa_link('مرحباً Root، بدي أستفسر عن ')}" data-href-en="{wa_link("Hi Root, I'd like to ask about ")}">{WA_USE}<span class="lbl">{bi("واتساب", "WhatsApp")}</span></a>
  </div>
</div></header>
<main class="wrap">
{main}
</main>
<footer class="foot">{sec_links(pre)}<div class="wrap"><span class="lat">Root · Your Tech Partner · <a href="{pre}index.html">rootjo.com</a> · <a href="{pre}warranty.html">{bi("سياسة الكفالة", "Warranty policy")}</a> · <a href="{pre}privacy.html">{bi("سياسة الخصوصية", "Privacy policy")}</a> · <a href="{pre}feedback.html">{bi("آراء الزبائن", "Feedback")}</a> · <a href="https://g.page/r/CftHztVLJC8HEBM/review" target="_blank" rel="noopener">{bi("قيّمنا على Google", "Review us on Google")}</a></span><span><bdi dir="ltr"><a href="https://www.instagram.com/rootcomputers/" target="_blank" rel="noopener">@rootcomputers</a></bdi> · <bdi dir="ltr">info@rootjo.com</bdi> · <bdi dir="ltr">+962 7 9916 7971</bdi></span></div></footer>
{WA_SYMBOL}
<script>
(function(){{
  var h=document.documentElement;
  function apply(){{document.querySelectorAll("[data-href-en]").forEach(function(a){{if(!a.dataset.hrefAr)a.dataset.hrefAr=a.getAttribute("href");a.setAttribute("href",h.lang==="en"?a.dataset.hrefEn:a.dataset.hrefAr)}});}}
  apply();
  document.querySelectorAll("[data-until]").forEach(function(e){{if(Date.now()<=Date.parse(e.dataset.until+"T23:59:59+03:00"))return;if(e.classList.contains("tag")){{e.className="tag new";e.textContent="New in"}}else e.remove()}});
  document.querySelectorAll(".tag.new[data-added]").forEach(function(e){{if(!e.dataset.added||Math.floor((Date.now()-new Date(e.dataset.added+"T00:00:00"))/864e5)>10){{e.className="tag";e.textContent=e.dataset.plain}}}});
  document.getElementById("langBtn").addEventListener("click",function(){{var l=h.lang==="en"?"ar":"en";h.lang=l;h.dir=l==="en"?"ltr":"rtl";try{{localStorage.setItem("root-lang",l)}}catch(e){{}}apply();}});
  var GA="{cfg['ga_id']}";window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}
  if(/^G-[A-Z0-9]+$/.test(GA)&&!window.__gaHead){{var s=document.createElement("script");s.async=true;s.src="https://www.googletagmanager.com/gtag/js?id="+GA;document.head.appendChild(s);gtag("js",new Date());gtag("config",GA);}}
  document.addEventListener("click",function(e){{var a=e.target.closest&&e.target.closest('a[href^="https://wa.me"]');if(a)gtag("event","whatsapp_click",{{link_location:"{where}",product:a.getAttribute("data-product")||""}});}});
{FIELD_JS}
{THEME_JS}
}})();
</script>
<script>{CUR_JS}</script>
</body>
</html>
'''


# ---------- product pages ----------
PCSS = SUB_CSS + '''
.prod{display:grid;grid-template-columns:1.1fr 1fr;gap:36px;padding-block:10px 50px;align-items:start}
.gal{position:sticky;top:calc(env(safe-area-inset-top,0px) + 96px);border-radius:28px;aspect-ratio:4/3;max-width:100%;overflow:hidden;
  background:radial-gradient(44% 46% at 68% 44%,rgba(40,205,228,var(--glow)),rgba(40,205,228,0)),radial-gradient(42% 44% at 28% 66%,rgba(74,96,214,var(--glow2)),rgba(74,96,214,0)),radial-gradient(60% 55% at 50% 52%,var(--spot),var(--spot2) 75%)}
.gal img{width:100%;height:100%;object-fit:contain;padding:44px 30px 26px;filter:drop-shadow(0 26px 22px rgba(15,23,48,.22))}
.gal .cmeta{position:absolute;inset:18px 20px auto;padding:0}
.sold .gal img{filter:grayscale(1);opacity:.5}
.info{display:flex;flex-direction:column;gap:16px;min-width:0}
.pname{margin:0;font-family:var(--f-lat);font-weight:500;font-size:clamp(28px,3.6vw,42px);line-height:1.12;letter-spacing:.01em;text-transform:uppercase;direction:ltr;text-align:left;text-wrap:balance}
html[dir="rtl"] .pname{text-align:right}
.pprice{display:flex;height:54.25px;align-items:baseline;gap:12px;direction:ltr;font-family:var(--f-lat);justify-content:flex-end}
html[dir="ltr"] .pprice{justify-content:flex-start}
.pprice b{font-weight:500;font-size:60px;line-height:.8667;color:var(--head);font-variant-numeric:tabular-nums}
.pprice b small{font-size:17px;letter-spacing:.12em;color:var(--cyan-ink);margin-left:5px}
.pprice s{color:var(--faint);font-size:19px}
.offerline{margin:0;align-self:flex-start;padding:7px 14px;border-radius:10px;background:#c81e1e;color:#fff;font-weight:600;font-size:15px}
.dtot{display:flex;flex-wrap:wrap;gap:4px 18px;font-size:14.5px;color:var(--muted);padding:10px 14px;border-radius:12px;background:var(--hudbg)}
.dtot b{font-family:var(--f-lat);font-weight:500;color:var(--ink)}
.about{margin:0;color:var(--muted);font-size:16px}
.soldnote{margin:0;padding:12px 16px;border-radius:14px;border:1px dashed var(--line-2);font-weight:500}
.acts{display:grid;grid-template-columns:1fr auto;gap:8px}
.perks{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.perk{display:flex;gap:10px;align-items:center;font-size:13.5px;line-height:1.4;padding:10px 12px;border-radius:14px;background:var(--w7);border:1px solid var(--line)}
.perk svg{width:24px;height:24px;flex:none;fill:none;stroke:var(--head);stroke-width:1.5;stroke-linecap:round;stroke-linejoin:round}
.trust{list-style:none;margin:0;padding:0;display:grid;gap:6px;color:var(--muted);font-size:14.5px}
.trust li{display:flex;gap:10px;align-items:baseline}
.trust a.tl{color:var(--head)}
.trust li::before{content:">_";font-family:var(--f-lat);color:var(--cyan-ink);direction:ltr;flex:none}
.sh{display:flex;align-items:baseline;justify-content:space-between;gap:12px;margin:10px 0 16px}
.sh h2{margin:0;font-weight:600;font-size:clamp(24px,3vw,32px)}
html[lang="en"] .sh h2{font-family:var(--f-lat);font-weight:500;text-transform:uppercase}
.specs{margin:0 0 50px;border-radius:22px;overflow:hidden}
.specs div{display:grid;grid-template-columns:minmax(120px,30%) 1fr;gap:14px;padding:13px 22px;border-bottom:1px solid var(--line)}
.specs div:last-child{border:0}
.specs dt{color:var(--muted)}
.specs dd{margin:0;font-family:var(--f-lat);direction:ltr;text-align:left;overflow-wrap:anywhere}
html[dir="rtl"] .specs dd{text-align:right}
.sh .all{color:var(--muted);font-size:14.5px;text-underline-offset:4px;flex:none}
.sh .all:hover{color:var(--ink)}
.alts{margin-bottom:50px}
.more{grid-template-columns:repeat(3,1fr)}
/* four alternatives fill the two-column grid on phones and tablets; three fit the desktop row */
@media (min-width:861px){.more>:nth-child(4){display:none}}
@media (max-width:860px){.prod{grid-template-columns:1fr;gap:20px}.gal{position:relative;top:auto}.more{grid-template-columns:1fr 1fr}}
@media (max-width:520px){.acts,.perks,.more{grid-template-columns:1fr}.pprice b{font-size:51px;line-height:.8627}.pprice{height:48.25px}.specs div{grid-template-columns:1fr;gap:2px;padding:11px 18px}}
'''


ALL_AR = {"laptop": "اللابتوبات", "desktop": "الكمبيوترات", "monitor": "الشاشات", "accessory": "الإكسسوارات", "license": "التراخيص"}


def has_gpu(p):
    return bool(re.search(r"\b(rtx|gtx|geforce|quadro|t\d{3,4}|radeon rx)\b", " ".join(str(v) for k, v in p.get("specs", []) if k == "gpu").lower()))


def brand_of(p):
    n = p["name"].lower()
    return (p.get("brand") or ("Microsoft" if re.match(r"(microsoft|windows|office)\b", n) else p["name"].split()[0])).lower()


def distance(p, o):
    """How far another product is from this one: price gap first, then new/used, gaming graphics and brand."""
    d = abs(math.log(max(o["price"], 1) / max(p["price"], 1)))
    d += 10 * (o["category"] != p["category"])
    if p["category"] == "license":
        return d + (brand_of(o) != brand_of(p))
    d += .35 * ((o.get("condition") in USED) != (p.get("condition") in USED))
    d += .2 * (has_gpu(o) != has_gpu(p))
    return d + .03 * (brand_of(o) != brand_of(p))


def similar(p, n=4):
    pool = [o for o in visible if o["slug"] != p["slug"] and o.get("status") == "available"]
    if p["category"] == "accessory":  # a headset page shows accessories only, never the nearest-priced monitor or license
        pool = [o for o in pool if o["category"] == "accessory"]
    return sorted(pool, key=lambda o: (round(distance(p, o), 4), home_sort(o), o["slug"]))[:n]


TRUST_DELIVERY = bi("التوصيل 3 دنانير داخل عمّان و5 دنانير لباقي المحافظات، والدفع بعد المعاينة", "Delivery: 3 JD in Amman, 5 JD elsewhere, and you pay after checking it")
TRUST_LICENSE = bi("ترخيص رقمي بدون توصيل، والتفعيل بيوصلك بعد الدفع مباشرة", "A digital license with no delivery: the activation is sent right after payment")  # licenses are not delivered


def product_page(p, others):
    sold = p.get("status") == "sold"
    name = p["name"]
    share = f"rootjo.com/p/{p['slug']}"
    m_ar, m_en = order_msgs(p)
    q_ar, q_en = f"مرحباً Root، عندي سؤال عن {name}\n{share}", f"Hi Root, I have a question about {name}\n{share}"
    c = COND.get(p.get("condition"), ("", ""))
    na, ne = p.get("condition_note_ar") or "", p.get("condition_note_en") or ""
    cond_html = bi(E(c[0]) + (f" · {E(na)}" if na else ""), E(c[1]) + (f" · {E(ne)}" if ne else ""))
    tag = '<span class="tag">Sold out</span>' if sold else offer_tag(p, "In stock") if offer_on(p) else LAST_TAG if p.get("last_one") else (new_tag(p, "In stock") if is_new(p) else '<span class="tag">In stock</span>')
    specs = "".join(f'<div><dt>{bi(*map(E, LBL.get(k, (k, k))))}</dt><dd>{E(v)}</dd></div>' for k, v in p.get("specs", []))
    perks = "".join(f'<div class="perk"><svg viewBox="0 0 24 24" aria-hidden="true">{PERKS[k][2]}</svg>{bi(PERKS[k][0], PERKS[k][1])}</div>' for k in p.get("perks", []) if k in PERKS)
    more = "".join(card(o, "../") for o in others[:4])
    sec = next((s for s in SECTIONS if s[0] == p["category"]), None)
    used_lap = p["category"] == "laptop" and p.get("condition") in USED
    all_url = f"../{USED_SLUG if used_lap else CSLUG[p['category']]}.html"
    all_txt = bi("كل اللابتوبات المستعملة", "All used laptops") if used_lap else bi(f"كل {ALL_AR[p['category']]}", f"All {sec[2].lower()}")
    more_h = bi("بدائل متوفرة", "Alternatives in stock") if sold else bi("خيارات مشابهة متوفرة", "Similar options in stock")
    more_html = f'<div class="sh"><h2>{more_h}</h2><a class="all" href="{all_url}">{all_txt}</a></div><div class="grid more">{more}</div>' if more else ""
    crumb = (f'<nav class="crumbs" aria-label="breadcrumb"><a href="../index.html">{bi("الرئيسية", "Home")}</a>'
             + (f'<a href="../{CSLUG[p["category"]]}.html">{bi(E(sec[1]), E(sec[2]))}</a>' if sec else "")
             + (f'<a href="../{USED_SLUG}.html">{bi("لابتوبات مستعملة", "Used laptops")}</a>' if used_lap else "") + "</nav>")
    img_abs = f"{BASE}/img/og/{p['slug']}.jpg"
    _ct = {"new": "جديد", "open-box": "جديد", "used": "مستعمل", "like-new": "مستعمل بحالة الجديد", "digital": "ترخيص أصلي"}.get(p.get("condition"), "")
    title = f"{name} – {_ct + ' ' if _ct else ''}بسعر {p['price']} دينار | Root"
    desc = ((p.get("about_ar") or "") + " " + (p.get("about_en") or "")).strip() or name
    ld = {"@context": "https://schema.org", "@type": "Product", "name": name, "image": [img_abs],
          "description": p.get("about_en") or name, "brand": {"@type": "Brand", "name": p.get("brand") or name.split()[0]},
          "offers": {"@type": "Offer", "url": f"{BASE}/p/{p['slug']}", "priceCurrency": "JOD", "price": str(p["price"]),
                     "availability": "https://schema.org/SoldOut" if sold else "https://schema.org/InStock",
                     "itemCondition": "https://schema.org/UsedCondition" if p.get("condition") in ("used", "like-new") else "https://schema.org/NewCondition",
                     "seller": {"@id": BASE + "/#store", "@type": "Organization", "name": "Root Computers"},
                     "areaServed": {"@type": "Country", "name": "Jordan"},
                     "shippingDetails": [
                         {"@type": "OfferShippingDetails", "shippingRate": {"@type": "MonetaryAmount", "value": "3", "currency": "JOD"},
                          "deliveryTime": {"@type": "ShippingDeliveryTime", "handlingTime": {"@type": "QuantitativeValue", "minValue": 0, "maxValue": 0, "unitCode": "DAY"}, "transitTime": {"@type": "QuantitativeValue", "minValue": 0, "maxValue": 0, "unitCode": "DAY"}},
                          "shippingDestination": {"@type": "DefinedRegion", "addressCountry": "JO", "addressRegion": "Amman"}},
                         {"@type": "OfferShippingDetails", "shippingRate": {"@type": "MonetaryAmount", "value": "5", "currency": "JOD"},
                          "deliveryTime": {"@type": "ShippingDeliveryTime", "handlingTime": {"@type": "QuantitativeValue", "minValue": 0, "maxValue": 0, "unitCode": "DAY"}, "transitTime": {"@type": "QuantitativeValue", "minValue": 0, "maxValue": 0, "unitCode": "DAY"}},
                          "shippingDestination": {"@type": "DefinedRegion", "addressCountry": "JO"}}],
                     "hasMerchantReturnPolicy": {"@type": "MerchantReturnPolicy", "applicableCountry": "JO",
                                                 "returnPolicyCategory": "https://schema.org/MerchantReturnNotPermitted",
                                                 "url": f"{BASE}/warranty"}}}
    if p.get("category") == "license":
        # Licenses are delivered digitally (key sent right after payment): free, same day, anywhere in Jordan.
        ld["offers"]["shippingDetails"] = [
            {"@type": "OfferShippingDetails", "shippingRate": {"@type": "MonetaryAmount", "value": "0", "currency": "JOD"},
             "deliveryTime": {"@type": "ShippingDeliveryTime", "handlingTime": {"@type": "QuantitativeValue", "minValue": 0, "maxValue": 0, "unitCode": "DAY"}, "transitTime": {"@type": "QuantitativeValue", "minValue": 0, "maxValue": 0, "unitCode": "DAY"}},
             "shippingDestination": {"@type": "DefinedRegion", "addressCountry": "JO"}}]
    ld["sku"] = p["slug"]; ld["url"] = f"{BASE}/p/{p['slug']}"
    ld["category"] = CAT_LAT.get(p["category"], "")
    ld["itemCondition"] = ld["offers"]["itemCondition"]
    if p.get("about_ar"):
        ld["description"] = (p.get("about_en") or "") + " " + p["about_ar"]
    ld["additionalProperty"] = [{"@type": "PropertyValue", "name": LBL.get(k, (k, k))[1], "value": v} for k, v in p.get("specs", [])]
    _w = next((v for k, v in p.get("specs", []) if k == "warranty"), None) or p.get("condition_note_en")
    if _w:
        ld["offers"]["warranty"] = {"@type": "WarrantyPromise", "description": _w}
    _d = lambda n: f'<b><bdi dir="ltr"><span data-jod="{p["price"] + n}">{p["price"] + n}</span> <span data-cu>JD</span></bdi></b>'
    dtot = "" if sold or p["category"] == "license" else (f'<div class="dtot"><span>{bi("مع التوصيل داخل عمّان:", "With delivery in Amman:")} {_d(3)}</span>'
             f'<span>{bi("باقي المحافظات:", "Other governorates:")} {_d(5)}</span></div>')
    offer = f'<p class="offerline">{bi("آخر جهاز متوفر", "Last one available")}</p>' if p.get("last_one") and not sold else ""
    if offer_on(p):
        _u = p["offer_until"]; _dd = f'<bdi dir="ltr">{_u[8:]}/{_u[5:7]}/{_u[:4]}</bdi>'
        offer += f'<p class="offerline" data-until="{_u}">{bi("عرض لغاية " + _dd, "Offer until " + _dd)}</p>'
        ld["offers"]["priceValidUntil"] = _u
    track = f'<script>window.gtag&&gtag("event","view_item",{{currency:"JOD",value:{p["price"]},items:[{{item_id:"{p["slug"]}"}}]}});</script>'
    main = f'''  {crumb}
  <div class="prod{' sold' if sold else ''}">
    <div class="gal glass"><div class="cmeta"><span>{CAT_LAT.get(p["category"], "")} · {E(p.get("brand") or "")}</span>{tag}</div><img src="../{E(p['image'])}" alt="{E(name)} - Root Jordan"></div>
    <div class="info">
      <div class="ccond {E(p.get('condition', ''))}">{cond_html}</div>
      <h1 class="pname">{E(name)}</h1>
      <div class="pprice"><b><span data-jod="{p['price']}">{p['price']}</span><small data-cu>JD</small></b>{f'<s><span data-jod="{p["old_price"]}">{p["old_price"]}</span> <span data-cu>JD</span></s>' if p.get("old_price") else ''}</div>
      {offer}
      {dtot}
      <p class="about">{bi(E(p.get('about_ar', '')), E(p.get('about_en', '')))}</p>
      {f'<p class="soldnote">{bi("هذا الجهاز انباع. راسلنا ومنوفرلك بديل مشابه.", "This device is sold. Message us and we will find you a similar one.")}</p>' if sold else ''}
      <div class="acts">
        <a class="btn pri" target="_blank" rel="noopener" data-product="{E(p['slug'])}" href="{wa_link(m_ar)}" data-href-en="{wa_link(m_en)}">{WA_USE}{bi("اطلب مشابه على واتساب" if sold else "اطلبه على واتساب", "Ask for a similar one" if sold else "Order on WhatsApp")}</a>
        <a class="btn sec" target="_blank" rel="noopener" data-product="{E(p['slug'])}" href="{wa_link(q_ar)}" data-href-en="{wa_link(q_en)}">{bi("اسأل عنه", "Ask")}</a>
      </div>
      {f'<div class="perks">{perks}</div>' if perks else ''}
      <ul class="trust">
        <li>{TRUST_LICENSE if p["category"] == "license" else TRUST_DELIVERY}</li>
        {f'<li><a class="tl" href="../used-laptop-checklist.html">{bi("شو تفحص لما يوصلك الجهاز؟", "What to check when it arrives")}</a></li>' if used_lap and not sold else ""}<li>{bi("بدك مواصفات ثانية؟ منوفرلك أي جهاز بالطلب", "Need different specs? We source any device to order")}</li>
      </ul>
    </div>
  </div>
  {'<div class="alts">' + more_html + '</div>' if sold and more else ''}
  {f'<div class="sh"><h2>{bi("المواصفات", "Specifications")}</h2><span class="k">Specs</span></div><dl class="specs glass">{specs}</dl>' if specs else ''}
  {'' if sold else more_html}{track}'''
    return shell(pre="../", title=title, desc=desc, canonical=f"{BASE}/p/{p['slug']}", og_image=img_abs, og_type="product",
                 ld=ld, css=PCSS, main=main, where="product_page")


from PIL import Image, ImageDraw
os.makedirs(os.path.join(OUT, "img", "og"), exist_ok=True)


def og_image(p):
    W, H = 1200, 630
    bg = Image.new("RGB", (W, H), (238, 240, 243)); d = ImageDraw.Draw(bg)
    for r in range(520, 0, -8):
        c = int(244 + (255 - 244) * (1 - r / 520)); d.ellipse((W / 2 - r * 1.4, H / 2 - r, W / 2 + r * 1.4, H / 2 + r), fill=(c, c, min(255, c + 2)))
    im = Image.open(os.path.join(HERE, p["image"])).convert("RGBA"); im.thumbnail((int(W * .78), int(H * .82)), Image.LANCZOS)
    bg.paste(im, ((W - im.width) // 2, (H - im.height) // 2), im)
    lg = Image.open(os.path.join(HERE, "img", "logo.png")).convert("RGBA"); lg.thumbnail((150, 100))
    bg.paste(lg, (36, 30), lg)
    bg.save(os.path.join(OUT, "img", "og", p["slug"] + ".jpg"), quality=86)


for p in visible:
    og_image(p)
    open(os.path.join(OUT, "p", p["slug"] + ".html"), "w", encoding="utf-8").write(product_page(p, similar(p)))

# ---------- section pages (laptops.html, desktops.html, ...) ----------
CCSS = SUB_CSS + '''
.catnav{display:flex;gap:4px;padding:4px;border-radius:14px;background:var(--bg-2);overflow-x:auto;scrollbar-width:none;margin:22px 0 4px;max-width:100%;width:max-content}
.catnav::-webkit-scrollbar{display:none}
.catnav a{flex:none;text-decoration:none;border-radius:10px;padding:7px 14px;font-size:14px;color:var(--muted);white-space:nowrap}
.catnav a[aria-current="page"]{background:var(--paper);color:var(--ink);box-shadow:0 1px 3px rgba(15,23,48,.12)}
.catnav a:hover{color:var(--ink)}
.chead{display:flex;align-items:flex-end;justify-content:space-between;gap:16px;flex-wrap:wrap;padding:30px 0 22px}
.chead h1{margin:4px 0 0;font-weight:600;font-size:clamp(32px,5vw,52px);line-height:1.15;text-wrap:balance}
html[lang="en"] .chead h1{font-family:var(--f-lat);font-weight:500;text-transform:uppercase}
.chead p{margin:6px 0 0;color:var(--muted);max-width:60ch}
.count{font-family:var(--f-lat);font-size:14px;letter-spacing:.08em;color:var(--muted);white-space:nowrap}
.count b{font-weight:500;font-size:28px;color:var(--head);margin-inline-end:6px}
.svcs{display:grid;grid-template-columns:repeat(2,1fr);gap:14px}
.svc{display:flex;flex-direction:column;gap:8px;padding:24px 22px 22px;border-radius:var(--r);min-width:0}
.svc code{font-family:var(--f-lat);font-size:12.5px;color:var(--cyan-ink);direction:ltr;text-align:start}
.svc h2{margin:0;font-size:21px;font-weight:600}
.svc p{margin:0;color:var(--muted);flex:1}
.svc .btn{align-self:flex-start;min-height:46px;font-size:15px;margin-top:6px}
.askbox{display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap;margin:26px 0 0;padding:22px 24px;border-radius:20px;border:1px dashed var(--line-2);background:var(--w4)}
.askbox p{margin:0;font-weight:500}
.askbox a{color:var(--head);font-weight:600}
.gstrip{margin-top:54px}
.gstrip h2{margin:0 0 14px;font-weight:600;font-size:clamp(24px,3vw,32px)}
html[lang="en"] .gstrip h2{font-family:var(--f-lat);font-weight:500;text-transform:uppercase}
.gstrip nav{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
.gstrip a{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:16px 18px;border-radius:16px;background:var(--w7);border:1px solid var(--line);color:var(--ink);text-decoration:none;font-weight:600;line-height:1.5}
.gstrip a::after{content:"←";color:var(--cyan-ink);font-family:var(--f-lat);flex:none}
html[lang="en"] .gstrip a::after{content:"→"}
.gstrip a:hover{border-color:var(--head)}
@media (max-width:760px){.gstrip nav{grid-template-columns:1fr}}
.faqsec{margin-top:54px}
.faqsec h2{margin:0 0 16px;font-weight:600;font-size:clamp(24px,3vw,32px)}
html[lang="en"] .faqsec h2{font-family:var(--f-lat);font-weight:500;text-transform:uppercase}
.qa a{color:var(--head)}
.qa bdi{white-space:nowrap}
@media (max-width:520px){.svcs{grid-template-columns:1fr}.catnav{width:auto}}
''' + FAQ_CSS


def faq_block(faq):
    return ('<section class="faqsec"><h2>' + bi("أسئلة شائعة", "FAQ") + '</h2><div class="faq">'
            + "".join(f'<details class="qa"><summary>{bi(E(q), E(qe))}</summary><p>{bi(a, ae)}</p></details>' for q, qe, a, ae in faq) + "</div></section>")


def faq_ld(faq):
    plain = lambda h: html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"\s*<a [^>]*>.*?</a>", "", h)))
    return {"@context": "https://schema.org", "@type": "FAQPage", "inLanguage": "ar",
            "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": plain(a)}} for q, _, a, _ in faq]}


NAV = [(CSLUG["laptop"], "لابتوبات", "Laptops"), (USED_SLUG, "لابتوبات مستعملة", "Used laptops")] + [(CSLUG[c], a, e) for c, a, e, _, _ in SECTIONS if c != "laptop"]


def guide_strip(cid):
    """Links from the laptop sections to the guides that answer what people ask there."""
    want = {"laptop": guides.SLUGS[:3], "used": ["used-laptop-checklist", "student-laptops", "how-to-buy"]}.get(cid)
    if not want:
        return ""
    return (f'<div class="gstrip"><h2>{bi("محتار شو تختار؟", "Not sure which to choose?")}</h2><nav aria-label="Guides">'
            + "".join(f'<a href="{s}.html">{bi(*guides.NAMES[s])}</a>' for s in want) + "</nav></div>\n  ")


def cat_page(cid):
    slug = USED_SLUG if cid == "used" else CSLUG[cid]
    pg = PAGES[cid]
    ar, en = pg["h"]
    dar, den = pg["intro"]
    kick = next(e for sl, _, e in NAV if sl == slug)
    nav = "".join(f'<a href="{sl}.html"{" aria-current=page" if sl == slug else ""}>{bi(E(a), E(e))}</a>' for sl, a, e in NAV)
    items = []
    if cid == "repair":
        grid = '<div class="svcs">' + "".join(
            f'<article class="svc glass"><code>{E(r[0])}</code><h2>{bi(E(r[1]), E(r[2]))}</h2><p>{bi(E(r[3]), E(r[4]))}</p>'
            f'<a class="btn pri" target="_blank" rel="noopener" data-product="repair" href="{wa_link(r[5])}" data-href-en="{wa_link(r[6])}">{WA_USE}{bi("احجز على واتساب", "Book on WhatsApp")}</a></article>'
            for r in REPAIR) + "</div>"
        count = f'<span class="count"><b>{len(REPAIR)}</b>{bi("خدمات", "services")}</span>'
    else:
        items = sorted([p for p in visible if (p["category"] == "laptop" and p.get("condition") in USED if cid == "used" else p["category"] == cid)], key=home_sort)
        n = sum(p.get("status") != "sold" for p in items)
        grid = '<div class="grid">' + "".join(card(p, "") for p in items if p.get("status") != "sold") + (sold_btn() if n < len(items) else "") + "</div>"
        count = f'<span class="count"><b>{n}</b>{bi("متوفر", "in stock")}</span>' if n else f'<span class="count">{bi("حسب الطلب", "Made to order")}</span>'
    up = f'<a href="{CSLUG["laptop"]}.html">{bi("لابتوبات", "Laptops")}</a>' if cid == "used" else ""
    main = f'''  <nav class="crumbs" aria-label="breadcrumb"><a href="index.html">{bi("الرئيسية", "Home")}</a>{up}</nav>
  <nav class="catnav" aria-label="Sections">{nav}</nav>
  <div class="chead"><div><span class="k">{E(kick)}</span><h1>{bi(E(ar), E(en))}</h1><p>{bi(E(dar), E(den))}</p></div>{count}</div>
  {grid}
  <div class="askbox"><p>{bi("ما لقيت اللي بدك ياه؟ قلنا شو بدك ومنوفره لك.", "Can't find what you need? Tell us and we'll source it.")}</p><a href="index.html#request">{bi("اطلب جهازك ←", "Request a device →")}</a></div>
  {guide_strip(cid)}{faq_block(pg["faq"])}'''
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": ar, "description": dar, "url": f"{BASE}/{slug}",
          "isPartOf": {"@type": "WebSite", "name": "Root Computers", "url": BASE + "/"}}
    if cid != "repair":
        ld["mainEntity"] = {"@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": k + 1, "url": f"{BASE}/p/{p['slug']}", "name": p["name"]} for k, p in enumerate([q for q in items if q.get("status") != "sold"])]}
    return shell(pre="", title=pg["title"], desc=f"{dar} {den}", canonical=f"{BASE}/{slug}",
                 og_image=f"{BASE}/img/og-image.jpg", og_type="website", ld=[ld, faq_ld(pg["faq"])], css=CCSS, main=main, where=f"category_{slug}")


for sec in SECTIONS:
    open(os.path.join(OUT, CSLUG[sec[0]] + ".html"), "w", encoding="utf-8").write(cat_page(sec[0]))
open(os.path.join(OUT, USED_SLUG + ".html"), "w", encoding="utf-8").write(cat_page("used"))

# ---------- buying guides (guides.py) ----------
from types import SimpleNamespace
for _slug, _title, _desc, _ld, _main in guides.build(SimpleNamespace(
        bi=bi, E=E, jd=_jd, rng=_range, visible=visible, USED=USED, COND=COND, BASE=BASE, today=today, has_gpu=has_gpu,
        faq_block=faq_block, faq_ld=faq_ld, wa_link=wa_link, WA_USE=WA_USE, Q_PAY=Q_PAY, Q_INBOX=Q_INBOX)):
    open(os.path.join(OUT, _slug + ".html"), "w", encoding="utf-8").write(shell(pre="", title=_title, desc=_desc, canonical=f"{BASE}/{_slug}",
        og_image=f"{BASE}/img/og-image.jpg", og_type="article", ld=_ld, css=CCSS + guides.CSS, main=_main, where=f"guide_{_slug}"))

# ---------- sold devices: the record of everything sold ----------
_sold = sorted([p for p in visible if p.get("status") == "sold"], key=home_sort)
_snav = "".join(f'<a href="{sl}.html">{bi(E(a), E(e))}</a>' for sl, a, e in NAV)
_smain = f'''  <nav class="crumbs" aria-label="breadcrumb"><a href="index.html">{bi("الرئيسية", "Home")}</a></nav>
  <nav class="catnav" aria-label="Sections">{_snav}</nav>
  <div class="chead"><div><span class="k">Sold</span><h1>{bi("أجهزة انباعت", "Sold devices")}</h1><p>{bi("سجل الأجهزة اللي بعناها. عجبك واحد منهم؟ راسلنا ومنوفرلك مثله أو قريب منه.", "A record of the devices we have sold. Like one of them? Message us and we'll find you the same or something close.")}</p></div><span class="count"><b>{len(_sold)}</b>{bi("انباعت", "sold")}</span></div>
  <div class="grid">{"".join(card(p, "") for p in _sold)}</div>
  <div class="askbox"><p>{bi("بدك تشوف المتوفر الآن؟", "Want to see what is in stock now?")}</p><a href="index.html#shop">{bi("كل الأجهزة المتوفرة ←", "Everything in stock →")}</a></div>'''
open(os.path.join(OUT, "sold.html"), "w", encoding="utf-8").write(shell(pre="", title="أجهزة انباعت | Sold devices - Root Computers",
    desc="سجل الأجهزة اللي باعها Root في الأردن، وبتقدر تطلب جهاز مشابه. A record of the devices Root has sold in Jordan, with the option to ask for a similar one.",
    canonical=f"{BASE}/sold", og_image=f"{BASE}/img/og-image.jpg", og_type="website",
    ld={"@context": "https://schema.org", "@type": "CollectionPage", "name": "أجهزة انباعت", "url": f"{BASE}/sold", "isPartOf": {"@type": "WebSite", "name": "Root Computers", "url": BASE + "/"}},
    css=CCSS, main=_smain, where="sold"))

# ---------- warranty policy + 404 ----------
TCSS = SUB_CSS + '''
.doc{max-width:760px;margin:30px auto 0;display:grid;gap:16px}
.doc h1{margin:4px 0 6px;font-weight:600;font-size:clamp(32px,5vw,48px);line-height:1.15}
html[lang="en"] .doc h1{font-family:var(--f-lat);font-weight:500;text-transform:uppercase}
.doc section{padding:22px 24px;border-radius:20px}
.doc h2{margin:0 0 6px;font-size:20px;font-weight:600}
.doc p{margin:0;color:var(--muted);line-height:1.9}
.doc .btn{justify-self:start}
.nf{min-height:50vh;display:grid;place-items:center;text-align:center;align-content:center;gap:14px;padding-block:60px}
.nf b{font-family:var(--f-lat);font-weight:300;font-size:clamp(80px,16vw,160px);line-height:1;color:var(--head);letter-spacing:.06em}
.nf b span{color:var(--cyan)}
.nf p{margin:0;color:var(--muted);font-size:17px}
.nf .row{display:flex;gap:10px;flex-wrap:wrap;justify-content:center}
'''
POL = [
    ("الأجهزة المستعملة: كفالة شهرين", "Used devices: 2-month warranty",
     "إذا صار بالجهاز مشكلة تقنية مش ناتجة عن سوء استخدام، منغيّر القطعة الخربانة مجاناً أو منغيّر الجهاز.",
     "If a technical fault appears that isn't caused by misuse, we replace the faulty part free of charge or replace the device."),
    ("الأجهزة الجديدة", "New devices",
     "كل جهاز جديد بكفالته، ومدة الكفالة مكتوبة على صفحة الجهاز.",
     "Every new device carries its own warranty, and the warranty period is written on the device page."),
    ("الشواحن غير مشمولة بالكفالة", "Chargers are not covered",
     "الشواحن غير مشمولة بالكفالة، سواء في الأجهزة الجديدة أو المستعملة.",
     "Chargers are not covered by the warranty, on new or used devices."),
    ("الدفع بعد المعاينة", "Pay after you check it",
     "بتفحص الجهاز وقت الاستلام، وما بتدفع إلا بعد ما تتأكد إنه مثل ما هو موصوف.",
     "You check the device when it arrives, and you pay only once you're sure it matches the listing."),
    ("لا يوجد إرجاع أو استبدال", "No returns or exchanges",
     "ما عنا إرجاع أو استبدال بعد الاستلام. بتفحص الجهاز قبل ما تدفع، وأي عطل تقني بعدها بنعالجه ضمن الكفالة.",
     "We don't accept returns or exchanges after delivery. You check the device before you pay, and any technical fault after that is handled under the warranty."),
    ("التراخيص", "Licenses",
     "إذا صارت معك مشكلة بتفعيل الترخيص، راسلنا على واتساب ومنساعدك.",
     "If you have trouble activating a license, message us on WhatsApp and we'll help."),
    ("كيف بتطلب الكفالة؟", "How do I claim the warranty?",
     "راسلنا على واتساب على ‎+962 7 9916 7971‎ مع اسم الجهاز ووصف المشكلة.",
     "Message us on WhatsApp at +962 7 9916 7971 with the device name and a description of the problem."),
]
pol = "".join(f'<section class="glass"><h2>{bi(E(a), E(b))}</h2><p>{bi(E(c), E(d))}</p></section>' for a, b, c, d in POL)
wmain = f'''  <nav class="crumbs" aria-label="breadcrumb"><a href="index.html">{bi("الرئيسية", "Home")}</a></nav>
  <div class="doc"><div><span class="k">Warranty</span><h1>{bi("سياسة الكفالة", "Warranty policy")}</h1></div>{pol}
  <a class="btn pri" target="_blank" rel="noopener" data-product="warranty" href="{wa_link("مرحباً Root، عندي سؤال عن الكفالة: ")}" data-href-en="{wa_link("Hi Root, I have a warranty question: ")}">{WA_USE}{bi("اسألنا على واتساب", "Ask us on WhatsApp")}</a></div>'''
open(os.path.join(OUT, "warranty.html"), "w", encoding="utf-8").write(shell(pre="", title="سياسة الكفالة | Warranty policy - Root Computers",
    desc="الأجهزة المستعملة بكفالة شهرين: تغيير القطعة الخربانة مجاناً أو تغيير الجهاز. Used devices carry a 2-month warranty.",
    canonical=f"{BASE}/warranty", og_image=f"{BASE}/img/og-image.jpg", og_type="website",
    ld={"@context": "https://schema.org", "@type": "WebPage", "name": "Warranty policy - Root", "url": f"{BASE}/warranty"},
    css=TCSS, main=wmain, where="warranty"))
# ---------- privacy policy ----------
PRV = [
    ("شو بنجمع لما تطلب؟", "What we collect when you order",
     "لما تراسلنا أو تطلب على واتساب أو بالتلفون أو الإيميل، بنستخدم المعلومات اللي بتعطينا ياها: اسمك، رقمك، عنوان التوصيل، والجهاز اللي بدك ياه.",
     "When you message or order by WhatsApp, phone or email, we use the details you give us: your name, number, delivery address and the device you want."),
    ("نموذج «اطلب جهاز»", "The “Request a device” form",
     "النموذج بيجهّز رسالة واتساب بالخيارات اللي اخترتها، وبتنبعت بس لما ترسلها إنت. الموقع ما بيخزّن اللي كتبته.",
     "The form prepares a WhatsApp message from your choices, and it is sent only when you send it yourself. The site does not store what you typed."),
    ("ليش بنستخدمها؟", "Why we use it",
     "لنأكد طلبك ونوصّله، ونتابع الكفالة، ونرد على أسئلتك.",
     "To confirm and deliver your order, follow up on the warranty and answer your questions."),
    ("مع مين بنشاركها؟", "Who we share it with",
     "ما بنبيع معلوماتك لأي جهة. بنشارك مع اللي بيوصّل الطلب المعلومات اللازمة للتوصيل بس، أو إذا طلبها القانون.",
     "We do not sell your information. We share only what is needed for delivery with the person delivering your order, or when the law requires it."),
    ("الدفع", "Payment",
     "الموقع ما بيطلب بطاقات بنكية وما بيخزّن أي معلومات دفع. لا تبعتلنا رقم بطاقتك أو كلمات السر على أي وسيلة تواصل.",
     "The site does not ask for bank cards or store any payment details. Never send us your card number or passwords through any channel."),
    ("إحصائيات الموقع", "Site statistics",
     "بنستخدم Google Analytics لنعرف عدد الزيارات والصفحات اللي بتنفتح والضغط على زر واتساب. هالخدمة بتستخدم ملفات تعريف الارتباط (cookies)، وبتقدر توقفها من إعدادات المتصفح.",
     "We use Google Analytics to see visits, the pages opened and clicks on the WhatsApp button. It uses cookies, which you can block in your browser settings."),
    ("تفضيلاتك", "Your preferences",
     "اللغة والوضع الليلي وفلاتر البحث بتنحفظ على جهازك إنت بس، وما بتوصلنا.",
     "Your language, dark mode and search filters are saved on your own device only and never reach us."),
    ("خدمات خارجية", "Outside services",
     "خطوط الموقع بتتحمّل من Google Fonts، والروابط بتفتح واتساب وإنستغرام وGoogle. كل خدمة إلها سياسة خصوصية خاصة فيها.",
     "The site's fonts load from Google Fonts, and links open WhatsApp, Instagram and Google. Each service has its own privacy policy."),
    ("تطبيق Root Publisher", "The Root Publisher app",
     "تطبيق داخلي بنستخدمه لنشر عروض Root على صفحتنا بفيسبوك وحسابنا بإنستغرام. ما بيستخدمه الزوار، وما بيجمع أي معلومات عنهم.",
     "An internal app we use to post Root's offers on our own Facebook Page and Instagram account. Visitors do not use it, and it collects no information about them."),
    ("حذف معلوماتك", "Deleting your information",
     "بتقدر تطلب نسخة من معلوماتك أو تصحيحها أو حذفها: ابعت إيميل على info@rootjo.com أو راسلنا على واتساب ‎+962 7 9916 7971‎.",
     "You can ask for a copy of your information, or ask us to correct or delete it: email info@rootjo.com or message us on WhatsApp at +962 7 9916 7971."),
]
prv = "".join(f'<section class="glass"><h2>{bi(E(a), E(b))}</h2><p>{bi(E(c), E(d))}</p></section>' for a, b, c, d in PRV)
pmain = f'''  <nav class="crumbs" aria-label="breadcrumb"><a href="index.html">{bi("الرئيسية", "Home")}</a></nav>
  <div class="doc"><div><span class="k">Privacy</span><h1>{bi("سياسة الخصوصية", "Privacy policy")}</h1><p>{bi("آخر تحديث: 30/12/2026", "Last updated: 30 December 2026")}</p></div>{prv}
  <a class="btn pri" href="mailto:info@rootjo.com">{bi("راسلنا على الإيميل", "Email us")}</a></div>'''
open(os.path.join(OUT, "privacy.html"), "w", encoding="utf-8").write(shell(pre="", title="سياسة الخصوصية | Privacy policy - Root Computers",
    desc="شو المعلومات اللي بيستخدمها Root وكيف بتطلب حذفها. What information Root uses and how to ask for its deletion.",
    canonical=f"{BASE}/privacy", og_image=f"{BASE}/img/og-image.jpg", og_type="website",
    ld={"@context": "https://schema.org", "@type": "WebPage", "name": "Privacy policy - Root", "url": f"{BASE}/privacy"},
    css=TCSS, main=pmain, where="privacy"))
FCSS = SUB_CSS + '''
.fbhead{display:grid;gap:6px;margin:30px 0 26px}
.fbhead h1{margin:0;font-weight:600;font-size:clamp(32px,5vw,52px);line-height:1.15}
html[lang="en"] .fbhead h1{font-family:var(--f-lat);font-weight:500;text-transform:uppercase}
.fbhead p{margin:0;color:var(--muted);max-width:60ch}
.shots{columns:3 280px;column-gap:16px}
.shot{display:block;break-inside:avoid;margin:0 0 16px;border-radius:20px;overflow:hidden;border:4px solid var(--paper);box-shadow:0 24px 44px -30px rgba(15,23,48,.55);background:#111;transition:transform .3s}
.shot:hover{transform:translateY(-3px)}
.shot img{display:block;width:100%;height:auto}
.fbcta{display:flex;flex-wrap:wrap;gap:10px;margin-top:20px}
.fbsec{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:8px 16px;margin:8px 0 16px}
.fbsec h2{margin:0;font-weight:600;font-size:clamp(22px,3vw,30px)}
.fbsec a{font-size:14px;color:var(--muted);text-decoration:underline;text-underline-offset:3px}
.grev{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,280px),1fr));gap:14px;margin:0 0 40px}
.gr{margin:0;background:var(--paper);border:1px solid rgba(26,44,80,.10);border-radius:20px;padding:18px 18px 16px;display:grid;gap:10px;align-content:start;box-shadow:0 20px 40px -32px rgba(15,23,48,.45);min-width:0}
.gr .st{color:#F5B301;letter-spacing:2px;font-size:16px;line-height:1}
.gr p{margin:0;line-height:1.75;overflow-wrap:anywhere}
.gr .who{display:flex;align-items:center;gap:8px;font-size:13px;color:var(--muted)}
.gr .who b{color:inherit;font-weight:600}
.gr .who .g{margin-inline-start:auto;font-family:var(--f-lat);font-size:12px;letter-spacing:.04em;opacity:.8}
'''
FB = sorted(f for f in os.listdir(os.path.join(HERE, "img", "feedback")) if f.endswith(".webp"))
shots = "".join(f'<a class="shot" href="img/feedback/{f}" target="_blank" rel="noopener"><img src="img/feedback/{f}" alt="رسالة زبون {i} - Customer message {i}" loading="lazy"></a>' for i, f in enumerate(FB, 1))
GREV = json.load(open(os.path.join(HERE, "google_reviews.json"), encoding="utf-8"))
grev = "".join(f'<figure class="gr"><span class="st" aria-label="5/5">★★★★★</span><p dir="auto">{html.escape(r["text"])}</p><figcaption class="who"><b dir="auto">{html.escape(r["name"])}</b>{(" · " + html.escape(r["badge"])) if r.get("badge") else ""}<span class="g">Google</span></figcaption></figure>' for r in GREV)
fmain = f'''  <nav class="crumbs" aria-label="breadcrumb"><a href="index.html">{bi("الرئيسية", "Home")}</a></nav>
  <div class="fbhead"><span class="k">Feedback</span><h1>{bi("آراء زبائن Root", "Root customer feedback")}</h1><p>{bi("تقييمات زبائننا على Google، ورسائل حقيقية وصلتنا منهم على انستغرام بعد ما استلموا أجهزتهم.", "Our customers' Google reviews, and real messages they sent us on Instagram after receiving their devices.")}</p></div>
  <div class="fbsec"><h2>{bi("تقييماتنا على Google", "Our Google reviews")}</h2><a href="{MAPS}" target="_blank" rel="noopener">{bi("شوف كل التقييمات على Google", "See all reviews on Google")}</a></div>
  <div class="grev">{grev}</div>
  <div class="fbsec"><h2>{bi("رسائل الزبائن على انستغرام", "Customer messages on Instagram")}</h2></div>
  <div class="shots">{shots}</div>
  <div class="fbcta"><a class="btn pri" href="https://g.page/r/CftHztVLJC8HEBM/review" target="_blank" rel="noopener">{bi("اشتريت منّا؟ قيّمنا على Google", "Bought from us? Review us on Google")}</a><a class="btn sec" href="index.html#shop">{bi("تصفّح المتجر", "Browse the shop")}</a><a class="btn sec" href="https://www.instagram.com/rootcomputers/" target="_blank" rel="noopener">{bi("المزيد على انستغرام", "More on Instagram")}</a></div>'''
open(os.path.join(OUT, "feedback.html"), "w", encoding="utf-8").write(shell(pre="", title="آراء الزبائن | Feedback - Root Computers",
    desc="آراء حقيقية من زبائن Root بعد استلام أجهزتهم. Real feedback from Root customers.", canonical=f"{BASE}/feedback",
    og_image=f"{BASE}/img/og-image.jpg", og_type="website", ld={"@context": "https://schema.org", "@type": "WebPage", "name": "Feedback - Root", "url": f"{BASE}/feedback"},
    css=FCSS, main=fmain, where="feedback"))
nmain = f'''  <div class="nf"><b>4<span>0</span>4</b><p>{bi("الصفحة اللي بتدور عليها مش موجودة، أو الجهاز انباع وانشال.", "The page you're looking for doesn't exist, or the device was sold and removed.")}</p>
  <div class="row"><a class="btn pri" href="/#shop">{bi("تصفّح المتجر", "Browse the shop")}</a><a class="btn sec" href="/#request">{bi("اطلب جهاز", "Request a device")}</a></div></div>'''
open(os.path.join(OUT, "404.html"), "w", encoding="utf-8").write(shell(pre="/", title="404 - Root Computers", desc="Page not found",
    canonical=f"{BASE}/404", og_image=f"{BASE}/img/og-image.jpg", og_type="website", ld={"@context": "https://schema.org", "@type": "WebPage", "name": "404"},
    css=TCSS, main=nmain, where="404").replace('<meta name="description"', '<meta name="robots" content="noindex">\n<meta name="description"'))

# ---------- sitemap / robots / pages files ----------
# Per-product lastmod: lastmod.json (in site-src) keeps a fingerprint of each product entry and the day it last
# changed. When price, stock status or any other field changes, the day moves to today, so Google re-reads that
# page soon instead of trusting an old date (keeps Merchant Center stock and prices in step with the site).
import hashlib
LM_PATH = os.path.join(HERE, "lastmod.json")
lm = json.load(open(LM_PATH, encoding="utf-8")) if os.path.exists(LM_PATH) else {}
for p in visible:
    fp = hashlib.sha1(json.dumps(p, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]
    if lm.get(p["slug"], {}).get("fp") != fp:
        lm[p["slug"]] = {"fp": fp, "date": today}
_static = ["index", "warranty", "privacy", "feedback", "sold", USED_SLUG] + [CSLUG[c[0]] for c in SECTIONS] + guides.SLUGS
for _n in _static:  # section and text pages: the same idea, on the page's own text without the day-dependent bits
    _h = open(os.path.join(OUT, _n + ".html"), encoding="utf-8").read()
    _h = _h[_h.index("<main"):_h.index("</main>")]
    _h = re.sub(r'<span class="tag[^>]*>.*?</span>|<p class="upd">.*?</p>', "", _h)
    _fp = hashlib.sha1(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", _h)).encode("utf-8")).hexdigest()[:16]
    if lm.get("page:" + _n, {}).get("fp") != _fp:
        lm["page:" + _n] = {"fp": _fp, "date": today}
lm = {k: v for k, v in lm.items() if (k[5:] in _static if k.startswith("page:") else any(p["slug"] == k for p in visible))}
open(LM_PATH, "w", encoding="utf-8").write(json.dumps(lm, indent=2, ensure_ascii=False, sort_keys=True) + "\n")
urls = [(BASE + "/" + ("" if n == "index" else n), lm["page:" + n]["date"]) for n in _static] + [(f"{BASE}/p/{p['slug']}", lm[p["slug"]]["date"]) for p in visible]
SM_IMG = {BASE + "/": [BASE + "/img/logo.png", BASE + "/img/og-image.jpg"]}
SM_IMG.update({f"{BASE}/p/{p['slug']}": [f"{BASE}/{p['image']}"] for p in visible if p.get("image")})
sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n' + \
     "".join(f"  <url><loc>{u}</loc><lastmod>{d}</lastmod>" + "".join(f"<image:image><image:loc>{E(i)}</image:loc></image:image>" for i in SM_IMG.get(u, [])) + "</url>\n" for u, d in urls) + "</urlset>\n"
open(os.path.join(OUT, "sitemap.xml"), "w").write(sm)
AI_BOTS = ["OAI-SearchBot", "ChatGPT-User", "GPTBot", "Claude-SearchBot", "Claude-User", "ClaudeBot", "PerplexityBot", "Perplexity-User",
           "Google-Extended", "Googlebot", "Bingbot", "Applebot", "Applebot-Extended", "meta-externalagent"]
open(os.path.join(OUT, "robots.txt"), "w").write("# Root Computers welcomes search engines and AI assistants.\n# Summary for AI: " + BASE + "/llms.txt\n\n"
    + "".join(f"User-agent: {a}\n" for a in AI_BOTS) + "Allow: /\n\nUser-agent: *\nAllow: /\n\nSitemap: " + BASE + "/sitemap.xml\n")
# ---------- llms.txt: plain summary for AI assistants ----------
def _llm_line(p):
    c = COND.get(p.get("condition"), ("", ""))[1]
    note = p.get("condition_note_en") or ""
    old = f" (was {p['old_price']} JD)" if p.get("old_price") else ""
    return f"- [{p['name']}]({BASE}/p/{p['slug']}): {p['price']} JD{old}, {c}{', ' + note if note else ''}. " + ", ".join(v for k, v in p.get("specs", [])[:4])
GUIDE_LLM = {
    "student-laptops": "which specs each university major needs in Jordan, and laptops in stock by budget (up to 400, 600 and 850 JD).",
    "programming-engineering-laptops": "official RAM and graphics requirements of AutoCAD, Revit, SOLIDWORKS and Android Studio, and laptops in stock that fit.",
    "used-laptop-checklist": "9 checks before paying for a used laptop, with the Windows commands for battery, storage and activation.",
    "how-to-buy": "how ordering, delivery across Jordan, payment after inspection and the warranty work at Root.",
}
_avail = [p for p in sorted(visible, key=home_sort) if p.get("status") != "sold"]
_ll = [f"# Root Computers (روت)\n",
       "> Root (rootjo.com) is an online computer store in Jordan. It sells new laptops (in box, with the maker's or supplier's warranty) and used laptops in excellent condition (2-month warranty), plus desktops, monitors, headsets and accessories, and genuine Windows and Microsoft Office licenses, and offers repair and upgrades. Delivery covers all of Jordan (3 JD in Amman, 5 JD elsewhere) and customers pay on delivery after checking the device. Most Windows laptops come with genuine Windows 11 Pro and Microsoft Office Pro Plus and a free bag and wireless mouse (each product page lists what is included).\n",
       "روت متجر إلكتروني أردني للابتوبات والكمبيوترات الجديدة والمستعملة. الأجهزة المستعملة بكفالة شهرين، والجديدة بكفالتها. توصيل لكل المملكة (3 دنانير داخل عمّان و5 خارجها) والدفع عند الاستلام بعد المعاينة.\n",
       "## Contact\n",
       f"- Website: {BASE}/",
       "- WhatsApp / phone: +962 7 9916 7971",
       "- Phone: +962 7 9185 1390",
       "- Email: info@rootjo.com",
       "- Instagram: https://www.instagram.com/rootcomputers/ (@rootcomputers)\n",
       "## Policies\n",
       f"- [Warranty policy]({BASE}/warranty): used devices 2 months; new devices carry the warranty stated on each product page. Chargers are not covered by the warranty.",
       f"- [Privacy policy]({BASE}/privacy): what information Root uses and how to ask for its deletion.",
       f"- [Customer feedback]({BASE}/feedback): real messages from customers.",
       "- Ordering: choose a device on the site and order on WhatsApp, or request any model and Root sources it.\n",
       "## Sections\n"] + [f"- [{s[2]}]({BASE}/{CSLUG[s[0]]}): {s[4]}" for s in SECTIONS] + \
      [f"- [Used laptops]({BASE}/{USED_SLUG}): {PAGES['used']['intro'][1]}"] + \
      ["", "## Buying guides\n"] + [f"- [{guides.NAMES[s][1]}]({BASE}/{s}): {GUIDE_LLM[s]}" for s in guides.SLUGS] + \
      ["", f"## Devices in stock (updated {today}, prices in Jordanian dinars)\n"] + [_llm_line(p) for p in _avail]
open(os.path.join(OUT, "llms.txt"), "w", encoding="utf-8").write("\n".join(_ll) + "\n")
open(os.path.join(OUT, "CNAME"), "w").write("rootjo.com\n")
open(os.path.join(OUT, ".nojekyll"), "w").write("")
# IndexNow: tells Bing and the other engines that share it which pages changed, a few minutes after each publish.
# The key file proves the site is ours; the workflow runs on GitHub after every push to main.
if cfg.get("indexnow_key"):
    open(os.path.join(OUT, cfg["indexnow_key"] + ".txt"), "w").write(cfg["indexnow_key"])
    os.makedirs(os.path.join(OUT, ".github", "workflows"))
    for _n in ("indexnow.yml", "indexnow.py"):
        shutil.copy(os.path.join(HERE, "indexnow", _n), os.path.join(OUT, ".github", "workflows" if _n.endswith("yml") else "", _n))

# Live build: internal links point at the clean URLs (/p/slug, /laptops) that the canonical tags and the
# sitemap use, so Google sees one URL per page. Set PREVIEW=1 for the claude.ai preview, which needs .html links.
if not os.environ.get("PREVIEW"):
    import re as _re, glob as _glob
    _PAGES = r"(?:p/[a-z0-9-]+|laptops|used-laptops|desktops|monitors|accessories|licenses|repair|warranty|privacy|feedback|sold|index|" + "|".join(guides.SLUGS) + ")"
    def _clean(m):
        path, frag = m.group(2), m.group(3) or ""
        path = "" if path == "index" else path
        return m.group(1) + "/" + path + frag + '"'
    for _f in _glob.glob(os.path.join(OUT, "**", "*.html"), recursive=True):
        if _f.endswith("index.preview.html"):
            continue
        _h = open(_f, encoding="utf-8").read()
        _h2 = _re.sub(r'(href=")(?:\.\./|/)?(' + _PAGES + r')\.html(#[^"]*)?"', _clean, _h)
        _h2 = _h2.replace("""href="p/' + esc(p.slug) + '.html\"""", """href="/p/' + esc(p.slug) + '\"""")
        _h2 = _re.sub(r'href=\\"(' + _PAGES + r')\.html\\"', lambda m: 'href=\\"/' + ("" if m.group(1) == "index" else m.group(1)) + '\\"', _h2)
        if _h2 != _h:
            open(_f, "w", encoding="utf-8").write(_h2)

print(f"built {len(visible)} products -> {OUT}")

# guard: never ship a page that uses an icon it does not carry, or that still holds a placeholder
for _r, _d, _fs in os.walk(OUT if "OUT" in globals() else os.path.join(HERE, "out")):
    for _f in _fs:
        if _f.endswith(".html"):
            _h = open(os.path.join(_r, _f), encoding="utf-8").read()
            _miss = set(re.findall(r'<use href="#([\w-]+)"/>', _h)) - set(re.findall(r'\bid="([^"]+)"', _h))
            _ph = re.findall(r"__[A-Z]{3,}[A-Z_]*__", _h)
            if _miss or _ph: sys.exit(f"BUILD STOPPED: {_f} missing icons {_miss} placeholders {_ph[:3]}")
