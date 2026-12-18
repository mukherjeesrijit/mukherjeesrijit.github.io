#!/usr/bin/env python3
"""Build the EE 350 feedback section from the feedback sheet's CSV export.

    python3 scripts/build_ee350_feedback.py <responses.csv>

Writes _includes/ee350-feedback.html and assets/img/teaching/ee350-feedback-*.jpg.
The CSV holds names and emails and is NEVER copied into the repo; only the ratings,
the chosen verbatim comments and the charts are written. Needs Pillow.
"""
import csv, re, sys, os, textwrap
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(ROOT, "assets/img/teaching")
Q1, Q2, MOST, CHAL, TAHELP = 3, 4, 7, 8, 10
QTEXT = {5: "Why this rating for the welcoming and inclusive environment",
         7: "What has been the most helpful for your learning in this course",
         8: "Challenges, and what support would help",
         10: "What your TA has done to help you improve your learning"}
# (response number from the sheet, column) - verbatim; the TA's name becomes [the TA]
PICKS = [(5, 7), (8, 7), (25, 5), (36, 5), (39, 5), (34, 5), (10, 5), (31, 10), (13, 5)]
ASKED = [(14, 8), (37, 8), (11, 8)]

def fix(t):
    t = re.sub(r"\bSrijit( Mukherjee)?\b", "[the TA]", t.strip())
    return t[:1].upper() + t[1:] if t.startswith("[the TA]") is False and False else t

rows = list(csv.reader(open(sys.argv[1], newline="", encoding="utf-8")))
hdr, data = rows[0], rows[1:]
n = len(data)
r1 = [int(r[Q1]) for r in data]; r2 = [int(r[Q2]) for r in data]
avg1, avg2 = sum(r1) / n, sum(r2) / n
allavg = (sum(r1) + sum(r2)) / (2 * n)
dates = sorted(datetime.strptime(r[0].split()[0], "%m/%d/%Y") for r in data)
span = f"{dates[0].day}–{dates[-1].day} {dates[-1].strftime('%B %Y')}" if dates[0].month == dates[-1].month else \
       f"{dates[0].strftime('%d %B')} – {dates[-1].strftime('%d %B %Y')}"
contact = sum(1 for r in data if r[6].strip().lower() == "yes")

def bars(vals, label):
    out = [f'<figure class="fb-chart"><figcaption>{label}</figcaption>']
    for s in (5, 4, 3, 2, 1):
        c = vals.count(s); pct = 100 * c / n
        out.append(f'<div class="fb-row"><span class="fb-s">{s}</span><span class="fb-track"><i style="width:{pct:.1f}%"></i></span>'
                   f'<span class="fb-c">{c}</span></div>')
    out.append("</figure>"); return "\n".join(out)

CATS = [("The TA’s website and recitation notes", r"website|recitation|recitiation|review session|worked examples"),
        ("Practice problems and exams", r"practice|exam|problem set"),
        ("Lectures and lecture notes", r"lecture"),
        ("Homework and assignments", r"homework|assignment")]
cat_rows = []
for name, rx in CATS:
    c = sum(1 for r in data if re.search(rx, r[MOST], re.I))
    cat_rows.append((name, c))
cat_rows.sort(key=lambda x: -x[1])
cats_html = ['<figure class="fb-chart cats"><figcaption>What students said helped most (a response can mention several)</figcaption>']
for name, c in cat_rows:
    pct = 100 * c / n
    cats_html.append(f'<div class="fb-row wide"><span class="fb-l">{name}</span><span class="fb-track"><i style="width:{pct:.1f}%"></i></span><span class="fb-c">{pct:.0f}%</span></div>')
cats_html.append("</figure>")

# ---- comment cards (image with a blurred header; the text is also the image's alt) ----
def font(sz, bold=False):
    for p, i in (("/System/Library/Fonts/HelveticaNeue.ttc", 1 if bold else 0), ("/System/Library/Fonts/Helvetica.ttc", 1 if bold else 0)):
        try: return ImageFont.truetype(p, sz, index=i)
        except Exception: pass
    return ImageFont.load_default()

def card(i, num, col):
    r = data[num - 1]; q = fix(r[col]); W = 1000; pad = 44
    ft, fq, fs = font(34), font(26), font(24, True)
    lines = textwrap.wrap(q, 52)
    h = pad + 70 + 28 + 36 + len(lines) * 48 + 28 + 60 + pad
    im = Image.new("RGB", (W, h), "#ffffff"); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0.5, 0.5, W - 1.5, h - 1.5], 22, outline="#e6e6e8", width=2, fill="#ffffff")
    # blurred identity header: generic placeholder shapes, never real names
    hd = Image.new("RGB", (W, 100), "#ffffff"); dd = ImageDraw.Draw(hd)
    dd.ellipse([pad, 14, pad + 56, 70], fill="#9a9ca3")
    dd.rounded_rectangle([pad + 76, 18, pad + 330, 38], 8, fill="#6b6e76")
    dd.rounded_rectangle([pad + 76, 48, pad + 470, 64], 8, fill="#b4b6bc")
    hd = hd.filter(ImageFilter.GaussianBlur(7)); im.paste(hd.crop((6, 0, W - 6, 100)), (6, pad - 6))
    d = ImageDraw.Draw(im)
    chip = f"Welcoming & inclusive  {r[Q2]}/5"; cw = d.textlength(chip, font=fs) + 36
    d.rounded_rectangle([W - pad - cw, pad + 8, W - pad, pad + 54], 23, fill="#fff1e8")
    d.text((W - pad - cw + 18, pad + 17), chip, font=fs, fill="#e8590c")
    y = pad + 70 + 28
    d.text((pad, y), QTEXT[col].upper(), font=font(20, True), fill="#8a8d94"); y += 36
    for ln in lines:
        d.text((pad, y), ln, font=fq if False else ImageFont.truetype("/System/Library/Fonts/HelveticaNeue.ttc", 32, index=0) if os.path.exists("/System/Library/Fonts/HelveticaNeue.ttc") else fq, fill="#0b0b0c"); y += 48
    d.text((pad, h - pad - 20), "Anonymous student  ·  EE 350, mid-semester feedback", font=font(21), fill="#8a8d94")
    fn = f"ee350-feedback-{i}.jpg"; im.save(os.path.join(IMG, fn), quality=88, optimize=True)
    return fn, q

os.makedirs(IMG, exist_ok=True)
for f in os.listdir(IMG):
    if f.startswith("ee350-feedback-"): os.remove(os.path.join(IMG, f))
cards = []
for i, (num, col) in enumerate(PICKS, 1):
    fn, q = card(i, num, col)
    alt = q.replace('"', "&quot;")
    cards.append(f'<figure class="fb-card"><img src="/assets/img/teaching/{fn}" alt="Anonymous student comment: {alt}" loading="lazy" width="1000"></figure>')
asked = "\n".join(f"<li>{fix(data[n_-1][c]).replace('<','&lt;')}</li>" for n_, c in ASKED)

html = f"""<section id="feedback" class="fb">
<style>
.fb{{margin:3em 0 1em}} .fb h2{{margin-top:0}}
.fb-hero{{display:flex;flex-wrap:wrap;gap:14px;margin:18px 0 8px}}
.fb-tile{{flex:1 1 150px;border:1.5px solid var(--line);border-radius:16px;padding:16px 18px;background:var(--soft)}}
.fb-tile.big{{background:var(--accent-soft);border-color:transparent}}
.fb-tile b{{display:block;font-size:42px;line-height:1.05;letter-spacing:-.02em}}
.fb-tile.big b{{color:var(--accent)}} .fb-tile b small{{font-size:19px;color:var(--muted);font-weight:600}}
.fb-tile span{{display:block;margin-top:6px;font-size:15px;color:var(--muted);line-height:1.35}}
.fb-note{{font-size:15px;color:var(--muted);margin:0 0 1.2em}}
.fb-charts{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:22px;margin:18px 0 8px}}
.fb figure{{margin:0;text-align:left}} .fb-chart.cats{{grid-column:1/-1}}
.fb-chart figcaption{{font-size:15px;font-weight:600;margin-bottom:10px;line-height:1.35;text-align:left}}
.fb-row{{display:flex;align-items:center;gap:10px;margin:5px 0;font-size:15px}}
.fb-s,.fb-c{{width:22px;color:var(--muted);font-variant-numeric:tabular-nums}} .fb-c{{text-align:right;width:44px;white-space:nowrap}}
.fb-l{{width:42%;line-height:1.25}} .fb-row.wide .fb-track{{flex:1}}
.fb-track{{flex:1;height:14px;background:var(--soft);border-radius:7px;overflow:hidden}}
.fb-track i{{display:block;height:100%;background:var(--accent);border-radius:7px}}
.fb-cards{{display:grid;grid-template-columns:1fr;gap:16px;margin:18px 0}}
.fb-card img{{width:100%;height:auto;display:block;border-radius:14px;margin:0}}
.fb h3{{margin-top:1.8em}} .fb ul{{margin-top:.4em}}
</style>
<h2>What students said</h2>
<div class="fb-hero">
<div class="fb-tile big"><b>{allavg:.1f}<small> / 5</small></b><span>average rating, {n} students</span></div>
<div class="fb-tile"><b>{avg2:.1f}<small> / 5</small></b><span>The TA creates a welcoming and inclusive environment</span></div>
<div class="fb-tile"><b>{avg1:.1f}<small> / 5</small></b><span>I understand what I am expected to learn in this course</span></div>
<div class="fb-tile"><b>{100*contact//n}<small>%</small></b><span>know how to contact their TA</span></div>
</div>
<p class="fb-note">Mid-semester feedback form, {span}, {n} responses (1 = strongly disagree, 5 = strongly agree). Comments are quoted as written, without names.</p>
<div class="fb-charts">
{bars(r2, "The TA creates a welcoming and inclusive environment")}
{bars(r1, "I understand what I am expected to learn")}
{chr(10).join(cats_html)}
</div>
<h3>In their words</h3>
<div class="fb-cards">
{chr(10).join(cards)}
</div>
<h3>What students asked for next</h3>
<ul>
{asked}
</ul>
</section>
"""
open(os.path.join(ROOT, "_includes/ee350-feedback.html"), "w").write(html)
open(os.path.join(ROOT, "_includes/ee350-rating.html"), "w").write(
    f'<p class="fb-line"><a href="#feedback"><b>{allavg:.1f} / 5</b> average rating from {n} students</a>. See what they said below.</p>\n')
print(f"n={n} avg_all={allavg:.2f} Q1={avg1:.2f} Q2={avg2:.2f} contact={contact}/{n} span={span}")
print("categories:", [(a, b) for a, b in cat_rows])
print("images:", sorted(f for f in os.listdir(IMG) if f.startswith("ee350-feedback-")))
