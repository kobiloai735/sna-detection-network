<div dir="rtl">

# מדריך התקנה והרצה

המדריך מסביר מה צריך להתקין, איך מורידים את הפרויקט ואיך מריצים אותו. בסוף יש הסבר מה עושה כל שלב ומה הוא צריך.

## מה צריך

| דרישה | למה | איך בודקים |
| --- | --- | --- |
| **Git** | להוריד את הפרויקט ואת חמשת המאגרים | `git --version` |
| **Python 3.10 ומעלה** | להריץ את הסקריפטים | `python --version` (ב־Mac/Linux: `python3 --version`) |
| **גישה למאגר ב־GitHub** | המאגר פרטי | כניסה לחשבון kobiloai735 |
| **חיבור לאינטרנט** | הורדה של כ־320MB | |
| **מקום בדיסק** | כ־1GB (מאגרים, נתונים ואיורים) | |
| **זיכרון** | 4GB RAM מספיקים | |

## שלב 1: התקנת הכלים

**Windows**
1. Git: מורידים מ־https://git-scm.com/download/win ומתקינים עם ברירות המחדל. ההתקנה כוללת את Git Credential Manager, שפותח דפדפן לכניסה ל־GitHub בפעם הראשונה.
2. Python: מורידים מ־https://www.python.org/downloads/ . במסך הראשון של ההתקנה מסמנים **Add python.exe to PATH**.
3. פותחים **PowerShell** חדש ובודקים: `git --version` ו־`python --version`.

**macOS**
1. בטרמינל: `xcode-select --install` (מתקין את Git).
2. Python: מ־https://www.python.org/downloads/ או `brew install python`.
3. בודקים: `git --version` ו־`python3 --version`.

**Linux (Ubuntu)**
```bash
sudo apt install git python3 python3-venv python3-pip
```

## שלב 2: הורדת הפרויקט

```bash
git clone https://github.com/kobiloai735/sna-detection-network
cd sna-detection-network
```

המאגר פרטי, ולכן בפעם הראשונה Git יבקש להתחבר ל־GitHub. ב־Windows ייפתח חלון דפדפן. ב־Mac אפשר להתחבר דרך `gh auth login` (GitHub CLI) או דרך GitHub Desktop.

## שלב 3: סביבה וירטואלית (מומלץ)

סביבה וירטואלית מתקינה את הספריות בתוך תיקיית הפרויקט בלבד, בלי לגעת בשאר המחשב.

**Windows (PowerShell)**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```
אם מופיעה שגיאה על הרשאות הרצה: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, ואז שוב את השורה השנייה.

**macOS / Linux**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

כשהסביבה פעילה, השורה בטרמינל מתחילה ב־`(.venv)`. מכאן הפקודה היא `python` בכל מערכות ההפעלה.

## שלב 4: הרצה

```bash
python run_all.py
```

הסקריפט מתקין את הספריות מ־`requirements.txt`, ומריץ את כל השלבים. ההרצה לוקחת 5 עד 15 דקות, תלוי במחשב ובמהירות האינטרנט. בסוף מופיעה טבלה של 24 בדיקות מול התזה, והשורה `24/24 checks match the thesis`.

**אפשרויות נוספות:**
- `python run_all.py --fresh`: מנתח את הנתונים כפי שהם ב־GitHub היום. המספרים יהיו שונים מעט מהתזה.
- `python run_all.py --from 3`: מתחיל משלב 3. שימושי כשהמאגרים כבר הורדו והנתונים כבר נשלפו.
- ב־Mac/Linux אפשר גם `./run_all.sh`, שעושה בדיוק אותו דבר.

## מה עושה כל שלב ומה הוא צריך

| שלב | סקריפט | קלט | פלט | זמן בערך |
| --- | --- | --- | --- | --- |
| 0 | `pip install -r requirements.txt` | אינטרנט | networkx, pandas, numpy, scipy, matplotlib, powerlaw | דקה |
| 1 | `git clone --bare --filter=blob:none` | אינטרנט | `repos/*.git`: ההיסטוריה של 5 המאגרים, בלי תוכן הקבצים (כ־320MB) | 1 עד 3 דקות |
| 2 | `scripts/01_extract.py` | `repos/` | `data/commits.jsonl`: commit אחד בכל שורה, עם מחבר, תאריך, אזור זמן ורשימת קבצים | חצי דקה |
| 2 | `scripts/compare_snapshot.py` | השליפה של היום ותמונת המצב | טבלת הבדלים. בלי `--fresh` הניתוח ממשיך על תמונת המצב הקפואה | שניות |
| 3 | `scripts/02_build_graph.py` | `data/commits.jsonl` | `data/graph.graphml`, `nodes.csv`, `edges.csv`: ניקוי בוטים, איחוד זהויות, צבע לפי אזור זמן, קשתות לפי קבצים משותפים | שניות |
| 4 | `scripts/03_part1_analysis.py` | הגרף | `data/part1.json`, `centrality.csv`, איורים f1 עד f7: סעיפים 1ד עד 1ח | 2 עד 4 דקות (חישוב התיווך והמרחקים) |
| 5 | `scripts/04_part2_models.py` | הגרף | `data/part2.json`, איורים f8 עד f11: ההשערות, מבחני ערבוב, DC-SBM, חוסן והפצה | חצי דקה |
| 6 | `scripts/05_feedback.py` | commits וגרף | `data/feedback.json`, איורי g1 עד g7 | חצי דקה |
| 7 | `scripts/07_course_extras.py`, `06_poster.py` | הגרף | `data/course_extra.json`, איור g8 ואיורי הפוסטר | שניות |
| 8 | `scripts/check_results.py` | קובצי ה־JSON | טבלת PASS/FAIL מול התזה | שניות |

אפשר גם להריץ כל סקריפט בנפרד, מתיקיית הפרויקט, באותו סדר. למשל: `python scripts/02_build_graph.py`.

## בעיות נפוצות

| הודעה | מה עושים |
| --- | --- |
| `git is not installed or not on PATH` | מתקינים Git ופותחים טרמינל חדש |
| `python` לא מזוהה ב־Windows | מתקינים מחדש את Python עם **Add to PATH**, או משתמשים ב־`py run_all.py` |
| `Repository not found` ב־clone | המאגר פרטי: צריך להתחבר לחשבון שיש לו גישה |
| `pip` נכשל בהתקנה | מוודאים שהסביבה הווירטואלית פעילה (`(.venv)` בתחילת השורה) |
| שלב 4 נראה תקוע | זה נורמלי: חישוב התיווך על 2,842 צמתים לוקח כמה דקות |
| `FAIL` בבדיקות אחרי `--fresh` | צפוי: הנתונים ב־GitHub השתנו מאז 9.11.2026. בלי `--fresh` הכול צריך לעבור |

</div>
