# Root ad template: "الغلاف" (cover). Adopted by the owner on Dec 27, 2026 for every device
Older studio-scene template: `_template` (kept, no longer the default). Canvas 1080x1440. shot.js uses $CHROME or the newest /opt/pw-browsers build.

    cp -r _template-cover build && cd build        # from this branch's root, or from /mnt/project-files/ads
    npm i @fontsource/cairo @fontsource/poppins @fontsource/montserrat playwright-core   # once, here or in a parent
    python3 scene.py <photo> [flags]     # open scene_check.png
    # edit data.json
    python3 make.py && node shot.js      # out/ad.png (1080x1440) + caption.txt; must print "ok", FAIL names the problem

scene.py flags: tower seen from the corner `--corner`; monitor `--refl 0 --stand`; laptop and software box none; `--seg` for a photo with a baked glow.
Tools (cutout.py, studio_shadow.py): `_tools` beside the build folder is found by itself; elsewhere set ROOT_TOOLS to its path. Python: rembg pymatting scipy opencv-python-headless.

## data.json
| key | what |
|---|---|
| brand, brand_bg | brand badge, copy from an older ad's data.json (`"none"` for two-chip gaming badges) |
| line | small name beside the badge, optional: ExpertCenter, Latitude, TUF Gaming |
| cover | the giant word: P500, 7430, F16, Vivobook 15. Up to about 15 characters. line + cover together must be the full model name |
| big | exactly three: v value, u unit (GB, TB, Hz), s small line. Laptop/desktop: CPU, RAM, storage; gaming: CPU, RAM or storage, GPU; monitor: resolution, Hz, response; license: devices, activation, original |
| more | 2 to 4 short specs for the single line under them |
| cond, war | جديد بالكرتونة / مستعمل / مستعمل بحالة الجديد ; كفالة سنة / كفالة شهرين (monitors: جديدة) |
| perks, gift | shown beside a tall device or on one line under a laptop, and in the caption. Windows devices: ["Windows 11 Pro", "Office Pro Plus"]; Apple: ["نظام macOS الأصلي"], never Windows or Office. Gift: laptop شنطة + ماوس لاسلكي ; desktop هدية ماوس لاسلكي. Monitor: leave both out. Write `gift` in full Arabic for the caption: the image turns it into Bag and Mouse by itself, and macOS the same way (owner's edit, Dec 27, 2026) |
| perks_line | normally leave out: the line shows by itself on every laptop with Windows, Office or macOS in `perks` (the owner chose it on Dec 27, 2026) and never on monitors and licenses. false hides it, only if the owner asks |
| offer | optional red pill: آخر جهاز, or with a date, عرض لغاية 31/12/2026 (plain text, slashes: a date with dashes turns around inside Arabic). On a laptop it sits on the top right corner of the screen, found in the photo by itself at any angle; on other devices on the top edge of the navy bar (owner's edit, Dec 27, 2026) |
| laptop | normally leave out: a wide device with the bag in `gift` counts as a laptop. true/false overrides it |
| price, old | JD |
| specs | full spec list for the caption |
| name, emoji, tags, caption_extra | caption only. License: caption_extra replaces the delivery line |
| layout | optional: scale, cx, floor, shape (tall/wide), cover_w |

On laptops the three big specs are 76px (units 34px), about 15% under the 90px (40px) of the other devices, so the ad is easier on the eye (owner's edit, Dec 27, 2026).

Rows under the device sit at fixed heights and the navy bar is 176px high (slimmed from 232 on the owner's word, so the laptop stays large). Don't add rows.

The image leaves out delivery, payment after inspection, the website, the e-mail and the smaller specs: caption.txt carries them, always send it with the image.

## Light glass touches (owner's choice, 2026-12-30)
Every ad gets them by itself: a lit cyan edge on the price bar, a thin glass panel around the specs, faint code signs beside the device
(signs that would touch the device or a word are left out). He refused a colour glow behind the device: don't add it. Nothing else in the layout moved.

`touch`: [x, y] draws a small tap icon with its fingertip at that point of the ad: for touchscreen laptops, instead of a "touch screen" badge (owner, 2027-01-01; he refused a photo of a hand).
