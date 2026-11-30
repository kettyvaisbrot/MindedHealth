# Password-Reset Email — Move Off the Request/Response Cycle

Status: **Discovery phase — proposal only, not yet planned or built.** Smallest of
three Celery-use-case proposals from the same conversation; see also
[`feature_insights_async_delivery.md`](feature_insights_async_delivery.md) and the
Celery note added to
[`feature_chat_moderation_safety.md`](feature_chat_moderation_safety.md).

Related: [`MindedHealth/settings.py`](../../MindedHealth/settings.py) (`EMAIL_BACKEND`),
[`MindedHealth/urls.py`](../../MindedHealth/urls.py) (`PasswordResetView` wiring).

---

## 1. המצב הקיים (נבדק בקוד)

`EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'`
(`settings.py`), מול `smtp.gmail.com`. `PasswordResetView` (מחובר ב-`urls.py`)
שולח את מייל האיפוס **בתוך בקשת ה-HTTP** — חיבור SMTP סינכרוני אמיתי לכל בקשת
איפוס סיסמה. אם Gmail איטי/לא מגיב, המשתמש/ת מחכה/ת.

## 2. ההצעה

להעביר את השליחה בפועל ל-Celery task (`send_password_reset_email.delay(...)`),
באותו תור שכבר רץ בפרודקשן לצד `end_chat_day`. ה-view מחזיר תשובה מיידית
("אם קיים חשבון, נשלח מייל"), והשליחה עצמה קורית ברקע.

## 3. היקף

זה שינוי קטן וממוקד — אין כאן decision גדולה, בעיקר implementation. המועמד הכי
פשוט מבין השלושה שהועלו (לצד תובנות ה-AI והצ'אט).

## 4. שאלות פתוחות

1. האם יש עוד מיילים נשלחים synchronous במקום אחר בקוד שכדאי לכלול באותה הזדמנות
   (לא נבדק מעבר ל-`PasswordResetView`)?
2. retry policy אם השליחה נכשלת (Celery תומך retry מובנה — לא הוכרע אם רלוונטי
   כאן).

---

**אין עדיין תכנון טכני** — זו הצעה ראשונית בלבד.
