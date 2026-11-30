# Coping & Navigation Chatbot (RAG-grounded) — Feature Discovery

Status: **Discovery phase — not yet planned or built.**

Related: [`docs/features/feature_rag_resource_search.md`](../docs/features/feature_rag_resource_search.md)
(הקורפוס המאושר שהצ'אטבוט הזה ישאב ממנו תשובות — תלות ישירה, ראו §4).
**שונה ושייך ל-app נפרד** מהצ'אט האנונימי בין משתמשים (`chat` app —
[`docs/features/feature_family_user_chat.md`](../docs/features/feature_family_user_chat.md),
[`docs/features/feature_chat_moderation_safety.md`](../docs/features/feature_chat_moderation_safety.md))
— ראו §3, אל תתבלבלו בין השניים.

---

## 1. הרעיון

צ'אטבוט תמיכה כללית/ניווט (coping & navigation) שעונה **רק** מתוך הקורפוס המאושר
שתואר ב-`feature_rag_resource_search.md` — למשל "איך מתמודדים עם חוסר שינה", "מה
המשמעות של עמידה בתרופות" — **לא** שאלות דיאגנוסטיות על מחלות/סימפטומים ספציפיים
(זה הכיוון שנשלל במפורש ב-§3.2 של אותו מסמך, מטעמי liability/אחריות קלינית).

## 2. המצב הקיים בקוד — app `chatbot`

בדיקת הקוד העלתה ש**יש כבר שלד חצי-בנוי**, לא תיקייה ריקה:

- **`chatbot/urls.py`** — שני routes כבר מחוברים: `/chatbot/` (עמוד, `chatbot_page`)
  ו-`/chatbot/api/chat/` (API, `chatbot_response`), שניהם מחוברים ב-`urls.py` הראשי
  תחת `path("chatbot/", include("chatbot.urls"))`.
- **`chatbot/views.py::chatbot_response`** — מוגן ב-`@login_required` (יתרון: לא
  חשוף אנונימית, בשונה מ-`what_interested_you/search/`). קורא ל-
  `chatbot.services.chatbot_service.get_ai_chat_response`.
- **`chatbot/services/chatbot_service.py` — זה ה-bug המרכזי: זה mock, לא קריאה
  אמיתית.** יש בקובץ פונקציה מקומית `generate_ai_response` שמחזירה טקסט מזויף
  (`f"AI response to: {user_input}"`) — עם הערה בקוד שאומרת זאת במפורש
  (`# In real code, call the model here (mocked for now)`). שום קריאת OpenAI
  לא קורית בפועל בנתיב הזה.
- **`chatbot/ai_chatbot.py` — קוד מת, לא מחובר.** מכיל קריאה אמיתית ל-OpenAI, אבל
  ל-API ישן ומוצא משימוש (`openai.Completion.create(engine="text-davinci-003", ...)`
  — לא Chat Completions). `views.py` מייבא את `generate_ai_response` מהקובץ הזה
  אבל בפועל קורא לפונקציה **בעלת שם זהה** שמוגדרת מקומית ב-`chatbot_service.py` —
  collision שמות שגורם לקוד האמיתי (אם כי המיושן) להישאר תמיד לא-מופעל.
- **`chatbot/models.py`** — ריק לגמרי (רק ה-boilerplate של Django). **אין היסטוריית
  שיחה נשמרת בכלל** — כל הודעה היא stateless היום.

**מסקנה:** זו לא בנייה מאפס. זו השלמה/תיקון של שלד קיים — ה-routing וה-UI כבר שם,
הבקאנד צריך להיבנות מחדש (לא רק "לתקן" — גם קוד ה-OpenAI הקיים ב-`ai_chatbot.py`
משתמש ב-API מיושן ולא מחובר לכל רעיון ה-RAG/grounding שרצינו).

## 3. יחס לאפליקציית `chat` — **אפליקציה נפרדת לגמרי, אל תתבלבלו**

נבדק בקוד: `chat/` (עם `encryption.py`, `moderation.py`, `services.py`, `tasks.py`)
הוא ה-app של הצ'אט האנונימי בין משתמשים (patient/family peer chat), מתועד ב-
`feature_family_user_chat.md` ו-`feature_chat_moderation_safety.md`. זה **לא** קשור
לפיצ'ר הזה — `chatbot/` הוא app נפרד, ריק ממודלים, ייעודו צ'אט מול AI (bot), לא
מול משתמש אחר. אין לערבב קוד/תכנון בין השניים.

## 4. תלות ב-RAG (`feature_rag_resource_search.md`)

הפיצ'ר הזה **חסום** בפועל עד שהקורפוס המאושר + מנגנון השליפה הסמנטית (§4 שם)
קיימים: בלי grounding בתוכן מאושר, הצ'אטבוט עלול לייצר תשובות מ"ידע כללי" של המודל
— בדיוק הסיכון שנשלל ב-§3.2 של אותו מסמך. סדר הבנייה הסביר: קודם הקורפוס/שליפה,
ואז הצ'אטבוט מעליו — לא במקביל.

## 5. סיכונים/גבולות שצריך לטפל בהם במפורש (לא "לקוות" שלא יישאלו)

- מה קורה כשמשתמש/ת שואל/ת שאלה דיאגנוסטית ("יש לי X תסמינים, מה זה?") — צריך
  מנגנון סירוב מפורש (system prompt + אולי בדיקה נוספת), לא הסתמכות על זה שהמשתמש/ת
  "ישאל/תשאל רק מה שמותר".
- התשובה חייבת להיות מחויבת לקטעים שנשלפו מהקורפוס בלבד, לא "ידע כללי" של ה-LLM —
  דורש ניסוח prompt קפדני (וייתכן בדיקה/validation שהתשובה בפועל מתבססת על ההקשר
  שנשלף).

## 6. שאלות פתוחות

1. היסטוריית שיחה — stateless (כל הודעה בנפרד, כמו היום) או multi-turn עם context
   שנשמר (ידרוש מודל חדש ב-`chatbot/models.py`, שהיום ריק)?
2. מנגנון הסירוב לשאלות מחוץ לתחום — keyword/heuristic, או שה-LLM עצמו מתבקש
   לסרב (ואיך מאמתים שזה אכן קורה בפועל)?
3. האם התשובות יכללו ציטוט/הפניה למקור הקורפוס, או רק טקסט מנוסח?
4. עומס/עלות — כל הודעה היא קריאת AI; יש כבר rate limiting בפרויקט (`django-ratelimit`,
   נראה ב-imports אחרים) — צריך להחליט אם זה חל גם כאן.
5. ארכיטקטורה: לבנות את קריאת ה-AI בתוך `chatbot` app עצמו (כמו ה-mock הקיים), או
   לעבור לדפוס הקיים בפרויקט (`ai_microservice` עם retries/circuit breaker, כמו
   ש-`insights`/`insights_service` עושים) — כדי לא לשכפל תשתית ולקבל את אותה
   אמינות production?
6. מה לעשות עם `chatbot/ai_chatbot.py` — למחוק (קוד מת, API מיושן), או שיש בו משהו
   שרוצים לשמר?

---

**אין עדיין תכנון טכני** — זה מסמך אפיון ראשוני, תלוי ב-`feature_rag_resource_search.md`
וחוזר אליו כש-יהיה רלוונטי.
