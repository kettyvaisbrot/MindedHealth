# AI Insights — Move Generation Off the Request/Response Cycle

Status: **Discovery phase — proposal only, not yet planned or built.** Captures a
Celery use-case that came up discussing where else the project's existing async
task queue (`MindedHealth/celery.py`, currently running one task —
`chat/tasks.py::end_chat_day`) could be used.

Related: [`insights/views.py`](../../insights/views.py),
[`insights/services/log_fetcher.py`](../../insights/services/log_fetcher.py),
[`insights_service/app/services/insights_engine.py`](../../insights_service/app/services/insights_engine.py)
(the existing synchronous pipeline this proposes changing).

---

## 1. המצב הקיים (נבדק בקוד)

`insights/views.py::AIInsightsAPIView.get()` היום עושה את כל השרשרת **בתוך בקשת
HTTP אחת, סינכרונית**:

1. שליפת לוגים מה-DB (`fetch_user_logs`).
2. קריאה HTTP ל-`insights_service` (`requests.post(..., timeout=30)`).
3. `insights_service` מחשב metrics+correlations, ובמקרה של cache miss — קורא ל-
   `ai_microservice`, שקורא בפועל ל-OpenAI.
4. התשובה חוזרת כל הדרך ל-Django, ומוחזרת ל-client.

כל זה קורה בתוך worker אחד של Django, שתפוס עד 30 שניות (`timeout=30`) על בקשה
אחת אם יש cache miss וה-AI לוקח זמן.

**מה שכן קיים וטוב:** יש caching ב-Redis (`insights_engine.py`) עם `data_hash` —
לא רק TTL של 24 שעות, אלא גם invalidation לפי שינוי בפועל בדאטה. זה אומר שרוב
הבקשות (cache hit) כבר מהירות — הבעיה היא ספציפית ל-cache miss.

## 2. ההצעה

להעביר את שלב 2-3 (הקריאה ל-`insights_service`/`ai_microservice`) ל-Celery task,
באותו תור שכבר רץ בפרודקשן (`celery-worker`), לצד `end_chat_day`:

1. `AIInsightsAPIView.get()` מחזיר תשובה מיידית: אם יש cache hit — התוכן עצמו; אם
   יש cache miss — סטטוס "מחשב..." + מזהה בקשה.
2. Celery task מריץ את הקריאה ל-`insights_service` ברקע, שומר את התוצאה ב-Redis
   (כמו היום).
3. ה-frontend עושה polling קצר (או מקבל עדכון) עד שהתוצאה מוכנה.

## 3. למה זה שימוש טוב לתור שכבר קיים (לא תשתית חדשה)

התור (`MindedHealth/celery.py`, Redis broker, `celery-worker` container) כבר רץ
בפרודקשן. זה ניצול שלו, לא בניית משהו חדש — ה-task השני בפרויקט (אחרי
`end_chat_day`), באותו app.

## 4. שאלות פתוחות (לא הוכרעו)

1. Polling מצד ה-frontend, או מנגנון push (למשל Channels, שכבר קיים בפרויקט
   לצ'אט) להודיע כש-התובנה מוכנה?
2. מה חווית המשתמש/ת בזמן ההמתנה — spinner, הודעת "מחשב/ת"?
3. מה קורה אם ה-task נכשל (OpenAI למטה) — הודעת שגיאה ברורה, או fallback לטקסט
   גנרי (כמו ה-fallback הקיים ב-`views.py` ל-`RequestException`)?
4. האם שווה בכלל, בהתחשב שרוב הבקשות הן cache hit ומהירות היום — או שזה פתרון
   לבעיה נדירה (cache miss) שלא שווה את המורכבות הנוספת?

---

**אין עדיין תכנון טכני** — זו הצעה ראשונית בלבד.
