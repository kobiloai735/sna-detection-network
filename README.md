# The Geography of Collaboration in Open Source
### A network analysis of cybersecurity detection-content engineers

Final project, **Social Network Analysis** course · M.Sc. in Software Engineering, SCE – Shamoon College of Engineering
Kobi Loya · Lecturer: Hadassa Daltrophe · December 2026

[עברית למטה](#עברית)

---

## What this is

A collaboration network of open-source developers who write cybersecurity detection rules, built from the Git history of five public GitHub repositories (January 2021 – 9 November 2026):

| Repository | Content |
| --- | --- |
| [Azure/Azure-Sentinel](https://github.com/Azure/Azure-Sentinel) | Detection rules for Microsoft's SIEM |
| [projectdiscovery/nuclei-templates](https://github.com/projectdiscovery/nuclei-templates) | Vulnerability-scanning templates |
| [SigmaHQ/sigma](https://github.com/SigmaHQ/sigma) | Open, generic rule language |
| [elastic/detection-rules](https://github.com/elastic/detection-rules) | Elastic's detection rules |
| [splunk/security\_content](https://github.com/splunk/security_content) | Splunk's detection rules |

- **Node** = developer (identities merged; bots, `ghost` and placeholder e-mails removed).
- **Colour** = region from the modal commit time zone: Americas (≤ UTC−2), EMEA (UTC−1 … +4), APAC (≥ UTC+5). Developers whose commits are all at exactly UTC+0 (634) are dropped.
- **Edge** = the two developers edited at least one common file (commits touching > 50 files ignored); weight = number of shared files.

## Main results

| | |
| --- | --- |
| Giant component | 2,842 developers, 33,681 edges |
| Small world | L = 3.72, C = 0.727, σ = 64.9 (vs G(n,m)) and 1.43 (vs configuration model) |
| Degree distribution | heavy-tailed, β = 1.68; lognormal fits better than a power law |
| H1 geographic homophily | r = 0.045 (z = 14.6), but within each project DC-SBM ω = 0.97–1.03 → **rejected** |
| H2 stratification | APAC = 27.9% of developers but 22 of the top 27 by degree (p = 1.1×10⁻⁸) → supported |
| H3 fragility | removing 10 brokers leaves 85.9% vs 99.6% for 10 random; collapse to 35.5% at the 55th broker → supported |
| H4 diffusion | Independent Cascade reach equivalent across source regions: largest gap 2.3 pp, TOST within ±5 pp in all 9 comparisons (p ≤ 0.004) → supported |

**In one sentence:** remote work has removed the effect of distance on the choice of collaborators, but not the stratification at the core of the network.

## Repository layout

| Path | Content |
| --- | --- |
| `run_all.py` | Runs everything end to end (download → analysis → check); works on Windows, macOS and Linux |
| `run_all.sh` | The same for bash (macOS / Linux) |
| `INSTALL.md` | Step-by-step installation guide (Hebrew) |
| `scripts/01_extract.py` | Extracts commits from the cloned repositories |
| `scripts/02_build_graph.py` | Cleaning, identity merging, region colour, co-editing graph |
| `scripts/03_part1_analysis.py` | Basic properties, small world, centrality, degree distribution |
| `scripts/04_part2_models.py` | Assortativity, permutation tests, DC-SBM, robustness, diffusion |
| `scripts/08_equivalence.py` | Equivalence test (TOST) for hypothesis 4: cascade reach by source region |
| `scripts/05_feedback.py` | Data facts, per-region networks, maxima per measure, case study |
| `scripts/06_poster.py` | Poster figures |
| `scripts/07_course_extras.py` | Freeman centralization, G(n,p) comparison, strong/weak ties |
| `scripts/check_results.py` | Compares 24 key numbers with the thesis |
| `data/` | The network (`graph.graphml`, `nodes.csv`, `edges.csv`) and every computed number (`*.json`) |
| `fig/` | All figures |
| `docs/` | The thesis (Hebrew and English) and the presentation |
| `video/` | A recording of the full pipeline run, from download to results |

## How to reproduce

Requirements: `git` and Python 3.10+. Full step-by-step guide: [INSTALL.md](INSTALL.md).

```bash
git clone https://github.com/kobiloai735/sna-detection-network
cd sna-detection-network
python run_all.py        # Windows / macOS / Linux  (or ./run_all.sh on macOS / Linux)
```

The script installs the Python packages, downloads the history of the five repositories (about 300 MB, no file contents), extracts the commits, and runs steps 2–7. It ends with `check_results.py`, which compares 24 numbers with the thesis. The run takes about 10–20 minutes, mostly the download and the permutation and diffusion simulations.

**Two modes.** The history on GitHub keeps changing after the snapshot: branches are added and removed, so the same date window gives slightly different commits today (on 5 Dec 2026: 3,077 nodes instead of 3,060). Therefore:

- `python run_all.py` (or `./run_all.sh`) downloads and extracts everything, prints how today's extraction differs from the snapshot, and then analyses the frozen snapshot of 9 Nov 2026 (`data/commits_snapshot_2026-11-09.jsonl.gz`). Result: all 24 checks match the thesis.
- `python run_all.py --fresh` analyses the history as it is on GitHub today. The numbers will differ slightly from the thesis.

The window end can be changed with `SNA_UNTIL`, for example `SNA_UNTIL=2026-12-31T23:59:59Z ./run_all.sh --fresh`.

**Privacy.** The frozen snapshot contains author names and e-mail addresses from public Git history, so **this repository must stay private**. The derived files in `data/` contain no e-mail addresses: developers without a display name appear as `anon-<id>`. The extracted commit log (`data/commits.jsonl`) and the identity map (`data/pid_map.json`) are re-created locally and are not committed.

**Academic integrity.** The collection, analysis and figure code was written with the help of Claude (Anthropic). The data comes from public `git clone` of the repositories above.

---

<a id="עברית"></a>
<div dir="rtl">

## עברית

**הגאוגרפיה של שיתוף הפעולה בקוד פתוח: ניתוח רשת של מהנדסי תוכן זיהוי בסייבר.** פרויקט מסכם בקורס ניתוח רשתות חברתיות, תואר שני בהנדסת תוכנה, SCE. מגיש: קובי לויה.

### מה יש כאן

רשת שיתוף פעולה של מפתחים שכותבים חוקי זיהוי לסייבר בקוד פתוח. הרשת נבנתה מהיסטוריית ה־Git של חמישה מאגרים ציבוריים ב־GitHub, מינואר 2021 ועד 9 בנובמבר 2026. צומת הוא מפתח. הצבע הוא האזור (Americas, EMEA או APAC) לפי אזור הזמן השכיח ב־commits שלו. קשת מחברת שני מפתחים שערכו לפחות קובץ אחד משותף, והמשקל שלה הוא מספר הקבצים המשותפים.

### הממצאים העיקריים

- **הרכיב הענק:** 2,842 מפתחים ו־33,681 קשתות.
- **עולם קטן:** L = 3.72 ו־C = 0.727. σ = 64.9 מול גרף אקראי ו־1.43 מול מודל הקונפיגורציה.
- **התפלגות הדרגות:** כבדת זנב עם β = 1.68, אבל ההתפלגות הלוג־נורמלית מתאימה יותר.
- **השערה 1 נדחתה:** r = 0.045, אבל בתוך כל פרויקט ω בין 0.97 ל־1.03.
- **השערה 2 נתמכה:** APAC הם 27.9% מהמפתחים, ו־22 מתוך 27 בעלי הדרגה הגבוהה ביותר.
- **השערה 3 נתמכה:** הסרת 10 מתווכים משאירה 85.9% ברכיב, לעומת 99.6% בהסרה אקראית.
- **השערה 4 נתמכה:** מידע מגיע לכל האזורים כמעט באותה מידה מכל אזור מקור.

**במשפט אחד:** העבודה מרחוק ביטלה את השפעת המרחק על הבחירה עם מי לעבוד, אבל לא את הריבוד במרכז הרשת.

### איך מריצים

מדריך התקנה מלא, צעד אחרי צעד: [INSTALL.md](INSTALL.md).

```bash
git clone https://github.com/kobiloai735/sna-detection-network
cd sna-detection-network
python run_all.py
```

הסקריפט מתקין את החבילות, מוריד את ההיסטוריה של חמשת המאגרים (כ־300MB, בלי תוכן הקבצים), שולף את ה־commits ומריץ את שלבים 2 עד 7. בסוף הוא מריץ את `check_results.py`, שמשווה 24 מספרים מרכזיים למספרים בתזה. ההרצה לוקחת בערך 10 עד 20 דקות. בתיקייה `video/` יש סרטון של הרצה מלאה, מההורדה ועד התוצאות.

**שני מצבי הרצה.** ההיסטוריה ב־GitHub ממשיכה להשתנות אחרי יום האיסוף (ענפים נוספים ונמחקים), ולכן אותו חלון תאריכים נותן היום commits מעט שונים (ב־5.12.2026: 3,077 צמתים במקום 3,060).

- `python run_all.py` מוריד ושולף הכול, מראה במה השליפה של היום שונה מתמונת המצב, ואז מנתח את תמונת המצב הקפואה מ־9.11.2026. התוצאה: כל 24 הבדיקות תואמות לתזה.
- `python run_all.py --fresh` מנתח את ההיסטוריה כפי שהיא היום. המספרים יהיו שונים מעט מהתזה.

### מה יש בכל תיקייה

- **`docs/`:** התזה בעברית ובאנגלית, והמצגת.
- **`data/`:** הרשת וכל המספרים שחושבו.
- **`fig/`:** כל האיורים.
- **`scripts/`:** הקוד, שלב אחרי שלב.

**פרטיות:** תמונת המצב הקפואה מכילה שמות וכתובות מייל מהיסטוריית Git ציבורית, ולכן **המאגר חייב להישאר פרטי**. הקבצים המעובדים ב־`data/` לא מכילים כתובות מייל, ומפתחים בלי שם תצוגה מופיעים כ־`anon-<id>`.

**יושרה אקדמית:** קוד האיסוף, הניתוח והאיורים נכתב בעזרת Claude מבית Anthropic. הנתונים נלקחו מ־clone ציבורי של המאגרים.

</div>
