# Curated Resource Search via RAG — Feature Discovery

Status: **Discovery phase — not yet planned or built.** Captures a conversation about
where RAG (retrieval-augmented generation) could fit in this project at all, which
ruled out two larger ideas before landing on this narrower, concrete one.

Related: [`what_interested_you`](../../what_interested_you) (the existing app this
would replace the internals of), the therapist-insights discussion in
[`feature_therapist_patient_insights.md`](feature_therapist_patient_insights.md)
(where the "is RAG the right tool" question first came up, for patient logs — and was
ruled out there; this document is the place RAG actually does fit).

---

## 1. למה בכלל הגענו לכאן

בדיון קודם (`feature_therapist_patient_insights.md`) נשאלה השאלה "איפה RAG מתאים
במיזם שלי בכלל". התשובה: **לא** בהצלבת נתוני מטופל/ת (לוגים מבניים, קטנים, עם
"מה רלוונטי" ידוע מראש — SQL, לא retrieval) — אבל **כן** יכול להתאים במקום שיש בו
תוכן טקסטואלי לא-מבני, עם שאלת "מה רלוונטי" שלא ידועה מראש.

נבדק הקוד בפועל ונמצאה התאמה קונקרטית: אפליקציית `what_interested_you`.

## 2. המצב הקיים (נבדק בקוד)

- **`what_interested_you/forms.py`** — `InquiryForm` עם 3 קטגוריות קבועות בלבד:
  Symptoms / Treatments / Coping Strategies. זה **לא** צ'אטבוט שאלות-ותשובות — זה
  טופס שמחזיר קישורים.
- **`what_interested_you/views.py` + `utils.py`** — כששולחים שאילתה, המערכת קוראת
  ל-**Google Custom Search API** (חיפוש חי באינטרנט הפתוח, לא קורפוס פנימי), ואז
  מסננת תוצאות לפי synonym matching גס (`synonyms` dict + NLTK lemmatization) — לא
  חיפוש סמנטי.
- **`what_interested_you/models.py::SearchableItem`** — קיים מודל עם `title` +
  `description` (TextField) שנראה כאילו נועד בדיוק לקורפוס פנימי — אבל **לא
  מאוזכר בשום מקום מעבר למיגרציה שלו עצמה**. מודל מת, לא מחובר לשום view. ייתכן
  שזה שריד של כוונה קודמת לכיוון הזה שלא הושלמה.
- **`what_interested_you/urls.py`** — `search/` — **ללא `@login_required`**, ו(כפי
  שתועד בסקירת אבטחה קודמת בפרויקט) ללא rate limiting. רלוונטי כי כל שינוי
  במנגנון הזה הוא הזדמנות (לא התחייבות) לטפל גם בזה, אבל זה נשאר נושא נפרד.

## 3. שתי כיוונים גדולים שנשללו, ולמה

### 3.1 "לחפש באינטרנט ולא לדעת בעצמי אילו מסמכים צריך"

זה **ההפך** מהצעת ה-RAG. RAG לא פותר את שאלת "איזה תוכן רפואי נכון להציג" — הוא
פותר רק "איך מוצאים את הקטע הרלוונטי מתוך תוכן שכבר אושר". קורפוס לא-מבוקר
(תוצאות גולמיות מהאינטרנט) הוא בדיוק הסיכון, לא הפתרון — במיוחד באפליקציית בריאות
נפש עם משתמשים אמיתיים ומטפלים מורשים (כמו שכתוב ב-CLAUDE.md).

### 3.2 צ'אטבוט פתוח לשאלות על מחלות/סימפטומים

פרויקט שונה בתכלית, בסיכון גבוה הרבה יותר מההרחבה הנוכחית של `what_interested_you`:
- נוגע ל"מתן מידע רפואי/אבחוני" בלי רופא/ת בתמונה — שאלת responsibility/liability,
  לא רק הנדסה.
- RAG לא "פותר" את הסיכון הזה — גם עם תוכן מאומת, LLM עדיין יכול לנסח תשובה
  גנרית-מדי/שגויה למצב ספציפי של משתמש/ת במצב רגיש.
- אם ירצו לבנות את זה בעתיד, זה טעון דיון אפיון נפרד משל עצמו (כולל שאלת ה-liability
  וליווי קליני), לא הרחבה טבעית של הפיצ'ר הקיים.

## 4. ההיקף המוצע (לדיון, לא סגור)

1. **קורפוס קטן וסגור, מאושר מראש** — כמה עשרות/מאות מסמכים (למשל חומר הסברה רשמי
   על אפילפסיה/תרופות/התמודדות, מגוף בריאות מוכר) שמישהו (בעלת הפרויקט ו/או איש/אשת
   מקצוע קליני/ת) בוחר/ת ומאשר/ת — **חד-פעמי ומבוקר**, לא חיפוש חי.
2. **Chunking + embeddings** — המסמכים מפוצלים לקטעים, כל קטע מקבל embedding.
3. **Vector store** — אפשרות סבירה: `pgvector` על ה-Postgres הקיים (ה-infra שהוקם
   ב-#73), בלי לצטרך שירות/תשתית נפרדת.
4. **שליפה בזמן שאילתה** — כש-המשתמש/ת בוחר/ת קטגוריה (Symptoms/Treatments/Coping,
   כמו היום) וכותב/ת שאילתה, שולפים את ה-chunks הכי קרובים סמנטית **מתוך הקורפוס
   המאושר בלבד** — לא מהאינטרנט הפתוח.
5. **פלט** — קישורים/תקצירים למקור המאומת (כמו היום, רק ממוקד יותר), או סיכום קצר
   ע"י GPT **שמחויב להישען רק על הקטעים שנשלפו**, לא על "ידע כללי" של המודל — כדי
   לא לחצות בטעות לכיוון 3.2.

## 5. מה עדיין פתוח (לדיון מאוחר יותר)

1. מי מאשר/מתחזק את הקורפוס באופן מתמשך (לא רק חד-פעמי) — תהליך curation שוטף?
2. היכן בדיוק חי הקורפוס — `pgvector` כמו שהוצע, או אחסון אחר?
3. איזה embedding model — דרך `ai_microservice`/OpenAI הקיים (יש כבר `OPENAI_API_KEY`),
   או מודל embeddings נפרד/מקומי?
4. זה **מחליף** את קריאת ה-Google Search הקיימת לגמרי, או רץ לצידה (fallback אם
   הקורפוס הפנימי לא מכיל תשובה)?
5. הפלט הסופי — קישורים/תקצירים בלבד, או גם ניסוח GPT מעל הממצאים (עם הסיכון שזה
   מתקרב לכיוון 3.2 אם לא נשמר קפדנית "רק על בסיס הקטעים שנשלפו")?
6. מה עושים עם `SearchableItem` הקיים — להשתמש בו כבסיס לטבלת הקורפוס, או שהוא
   לא רלוונטי ולבנות מודל חדש?
7. ה-endpoint הזה כרגע לא מאומת (`login_required`) ולא rate-limited — האם הרחבה
   כזו (עם קריאות embedding/LLM בעלות) היא ההזדמנות לטפל גם בזה, או נושא נפרד
   לגמרי?

---

**אין עדיין תכנון טכני** — זה מסמך אפיון ראשוני בלבד, לחזור אליו כש-תהיה מוכנה.
