# מעבר ה-UI לעברית — תכנון טכני

Status: **מוכן לביצוע.** ההחלטות העקרוניות כבר התקבלו בדיון; זהו מסמך התכנון שמפרט
את ההיקף, הסדר, והגבולות לפני תחילת העבודה בפועל.

קשור: [`docs/features/feature_chat_moderation_safety.md`](../docs/features/feature_chat_moderation_safety.md)
(תלות עקיפה — רשימת מילים גסות ומילות מפתח למשבר יזדקקו לתוכן עברי, ראו §6),
[`insights_service/app/services/prompt_builder.py`](../insights_service/app/services/prompt_builder.py),
[`ai_microservice/main.py`](../ai_microservice/main.py).

---

## 0. ההחלטות שכבר התקבלו

| # | החלטה | נימוק |
|---|---|---|
| 1 | **מעבר חד-כיווני לעברית**, לא תשתית i18n דו-לשונית (אין `gettext`/`.po`/`LocaleMiddleware`) | פחות תשתית, מהיר יותר; כל המשתמשים קוראים עברית בלבד, אין צורך בהחלפת שפה |
| 2 | **שמות תרופות נשארים באנגלית תמיד** | כך תרופות נכתבות גם בישראל בפועל (שם מסחרי לטיני) |
| 3 | כלל כללי יותר הנגזר מ-#2: **כל תוכן שהמשתמש/ת הזינ/ה בעצמו/ה (medication name, הודעות צ'אט, טקסט חופשי ב-`FeltOffLog.description` וכו') נשאר כפי שהוקלד** | לא מתרגמים דאטה של משתמשים, רק את ה-UI (labels/buttons/הודעות מערכת) |
| 4 | **גופן: Arial — נשאר כמו שהוא, בלי שינוי** | הושוו 6 אפשרויות (Arial, Heebo, Rubik, Assistant, Noto Sans Hebrew, Frank Ruhl Libre) בארטיפקט ייעודי; נבחר Arial. עלות מעבר אפסית — אין צורך לטעון Google Fonts או לשנות `font-family` ב-`base.html` |
| 5 | **את/ה מספקת את נוסח התרגום העברי בעצמך לכל שורה — לא Claude** | תפקיד Claude מוגבל לאיתור כל מחרוזת אנגלית (file:line + הקשר) והטמעה טכנית בקוד **אחרי** שהתרגום אושר. Claude לא ממציא ניסוח עברי באופן עצמאי |

### 0.1 מה החלטה #5 משנה בפועל בתהליך העבודה

לכל PR (§7): לפני כל שינוי קוד, Claude מפיק **רשימת מחרוזות** — כל טקסט אנגלי
שמוצג למשתמש/ת באותו PR, עם מיקום מדויק (`file:line`) והקשר (איזה מסך/איזה
מצב). הרשימה עוברת אלייך, את ממלאת את הנוסח העברי לכל שורה, ורק אחרי אישור
Claude מטמיע את זה בקוד. שום טקסט לא מתורגם "מהראש" בלי שעבר דרך הרשימה הזו.

## 1. ממצאי בדיקת הקוד (המצב היום)

- `MindedHealth/settings.py`: `USE_I18N=True`, **אין** `LocaleMiddleware` ב-`MIDDLEWARE`, `LANGUAGE_CODE='en-us'`.
- `templates/base.html`: `<html lang="en">`, **בלי** `dir="rtl"`.
- 34 קבצי template, **אפס** שימוש ב-`{% trans %}`/`{% blocktrans %}`/`gettext` — כל טקסט קשיח באנגלית.
- CSS: `<style>` inline בכל template, תכונות **פיזיות** (`margin-left`, `text-align:left`, `flex-direction:row`) — לא logical properties.
- `ai_microservice/main.py` שורה 62: system prompt ל-OpenAI — `"You are a compassionate mental health assistant."` — **אין הנחיית שפת פלט**.
- `insights_service/app/services/prompt_builder.py`: בונה את תוכן ה-prompt (המידע שמוזן ל-GPT) באנגלית — זה קלט פנימי ל-GPT, לא תצוגה למשתמש/ת.
- `CHAT_PROFANITY_WORDS` (`settings.py`): נשלף כ-env var משטוח (Secrets Manager) — תוכן, לא קוד.
- `chat/moderation.py`: regex לזיהוי אימייל/טלפון/ת.ז. — agnostic לשפה (ספרות/סימנים בלבד), לא מושפע.
- Django Admin: ממשק פנימי, לא פונה למטופלים/מטפלים.

## 2. היקף העבודה לפי שכבה

| שכבה | פעולה | סיכון/הערה |
|---|---|---|
| `base.html` | `lang="he" dir="rtl"` | **שלב ראשון, לפני הכול** — הכל תלוי בזה |
| CSS בכל ה-templates | מעבר ל-logical properties (`margin-inline-start/end`, `text-align:start/end`) במקום מיפוי ידני שמאל↔ימין | נקבע פעם אחת ב-`base.html`/הקובץ המשותף, לא צריך לשכפל ב-34 קבצים אם ה-CSS המשותף עובר ראשון |
| 34 templates (טקסט תצוגה) | תרגום labels/כותרות/כפתורים/flash messages, לפי role (therapist/patient/family) | לחלק ל-PRs לפי role, לא קובץ-קובץ |
| `users/forms/user_forms.py`, `what_interested_you/forms.py` | תרגום **רק** את תווית התצוגה ב-`choices` tuples (`("breakfast", "Breakfast")` → `("breakfast", "ארוחת בוקר")`) | **קריטי:** לא לגעת באיבר הראשון (הערך הנשמר ב-DB) |
| Views — flash messages (`messages.error/success`) | סריקה מלאה בכל קובצי ה-views (לא רק `users/`, `dashboard/` שנבדקו חלקית) | לפני תחילת העבודה, לא תוך כדי |
| DRF serializers — הודעות מותאמות אישית | לתרגם רק את מה שאת כתבת בעצמך | הודעות ברירת המחדל של Django/DRF עצמן **יתורגמו אוטומטית** ברגע ש-`LANGUAGE_CODE='he'` (יש להן תרגום עברי מובנה ב-Django, גם בלי `LocaleMiddleware`) |
| `dashboard/views.py` — תגובות JSON ישירות (`Response({"error": "Invalid category."})`, `{"message": "Log already exists"}` וכו') | לתרגם | **ממצא חדש מהסריקה המלאה** — אלה הודעות שחוזרות ללקוח ישירות מ-API, לא דרך template |
| `dashboard/views.py` שורה 91: `fields.append({"label": field.verbose_name.title(), ...})` | labels נגזרים **אוטומטית** משמות שדות המודל (`field.verbose_name`), לא מוקלדים בקוד | **נקודה עדינה:** אם לא מוגדר `verbose_name=` מפורש במודל, Django גוזר אותו משם השדה (למשל `breakfast_ate` → "Breakfast Ate"). צריך להוסיף `verbose_name` בעברית לשדות הרלוונטיים במודלים עצמם, לא רק ב-templates |
| `templates/password_reset_email.html` | תרגום תוכן המייל | כבר override מותאם אישית, לא ברירת מחדל |
| WebSocket צ'אט (`MindedHealth/consumers.py`, `templates/chat/room.html`) | לבדוק אילו הודעות מערכת (כמו `day_ended`) נשלחות ללקוח ולתרגם | נקודה שלא נבדקה לעומק עדיין |
| Django Admin | **מחוץ לתחום** | לא פונה למשתמשי הקצה |

## 3. GPT / AI Insights

| מיקום | שינוי |
|---|---|
| `ai_microservice/main.py`, system prompt | הוספת הנחיה מפורשת לפלט בעברית (למשל: "Respond only in Hebrew") |
| `insights_service/app/services/prompt_builder.py` | **ללא שינוי** — זה טקסט מבני פנימי שמוזן ל-GPT כקלט, לא מוצג למשתמש/ת; הנחיית שפת הפלט ב-system prompt מספיקה |
| פיצ'רים עתידיים (צ'אטבוט, זיהוי משבר בצ'אט) | כשייבנו — אותו עיקרון (system prompt מפורש בעברית) יורש אליהם, אין צורך בהחלטה חדשה |

## 4. תוכן שצריך עדכון בלי קוד (קונפיגורציה בלבד)

- `CHAT_PROFANITY_WORDS` ב-Secrets Manager — להחליף לרשימת מילים גסות בעברית.
- רשימת מילות מפתח למשבר (כשתיבנה, לפי `feature_chat_moderation_safety.md`) — צריכה להיות מלכתחילה בעברית, לא תרגום מאוחר.

## 5. סדר עבודה מוצע

1. `base.html` — `lang="he" dir="rtl"` + מעבר ה-CSS המשותף ל-logical properties. **לפני כל השאר.**
2. סריקה מלאה (לא חלקית) של כל מחרוזת user-facing: templates, forms, views, serializers.
3. PRs נפרדים לפי אזור (לא PR ענק אחד): (א) מסך מטפל, (ב) מסך מטופל/daashboard היומי, (ג) מסך משפחה, (ד) forms+validation, (ה) GPT system prompt, (ו) מייל איפוס סיסמה.
4. בדיקה ויזואלית אחרי כל PR לפי role — גלישות טקסט, כיווניות אייקונים, יישור RTL.
5. עדכון תוכן ה-Secrets (§4) בנפרד, לא תלוי בקוד.

כל שלב דרך branch+PR רגיל, לא ישירות ל-main.

## 6. שאלות פתוחות — נבדקו, תוצאות

### ✅ 1. סריקת views/serializers — בוצעה

ראו שורות חדשות ב-§2: נמצאו תגובות JSON ישירות ב-`dashboard/views.py` שחוזרות ללקוח
בלי לעבור template (`{"error": "Invalid category."}` וכו'), וממצא עדין יותר —
labels הנגזרים אוטומטית מ-`field.verbose_name` של המודל, לא מוקלדים בקוד בכלל.
שני אלה נוספו להיקף העבודה.

### ✅ 2. תוכן אנגלי שכבר שמור ב-DB בפועל — נבדק

`PatientAlert`, `ModerationLog`, `MuteBan` — כולם ריקים (0 רשומות) בפרודקשן, מה
שמאשש שוב שהפיצ'רים האלה עדיין לא פעילים בקוד.

**אבל:** נמצא בפועל English placeholder חוזר ב-`FeltOffLog.description`
("Felt anxious and disconnected") — **זה לא דאטה אמיתי של מטופל/ת**, זו דוגמת
ה-demo שאני הזנתי בעצמי בסבב הקודם כדי שתוכלי לבדוק את מסך המטפל.
**הוכרע ובוצע:** הוחלף ב-6 רשומות ל-6 ניסוחים עבריים שונים (production, `patient_demo`).

### ✅ 3. גופן — הוכרע: Arial, ללא שינוי

הושוו 6 אפשרויות בארטיפקט ייעודי (Arial, Heebo, Rubik, Assistant, Noto Sans
Hebrew, Frank Ruhl Libre) — אותו משפט בדיוק בכל גופן, כולל שילוב עם שם תרופה
באנגלית (`Lorivan`). **נבחר Arial** — הגופן הקיים היום. משמעות: **אין צורך
לטעון Google Fonts ואין צורך לשנות את `font-family` ב-`base.html` בכלל** — זה
כבר הערך שקיים שם היום. ראו החלטה #4 ב-§0.

---

## 7. פירוט PR־ים — לפי `render()` בפועל בקוד

כל ה-templates מופו למי שבאמת קורא אותם (לא לפי ניחוש — נבדק מול `render()` בכל
ה-views). זה מחליף את הרשימה הכללית ב-§5 שלב 3 בפירוק קונקרטי:

| PR | קבצים | הערות |
|---|---|---|
| **PR1 — יסוד** | `base.html` (`lang="he" dir="rtl"`) + CSS משותף ל-logical properties | בלי טקסט חדש — רק תשתית. גופן נשאר Arial, לא נוגעים |
| **PR2 — דפי כניסה/שיתוף** | `home.html`, `about.html`, `features.html`, `login.html`, `register.html`, `password_reset*.html` (5 קבצים), `base.html` (navbar/footer בלבד — טקסט, לא תשתית) + `users/forms/user_forms.py` (`label=`, `help_text=`) | ✅ **מומש בקוד** — PR https://github.com/kettyvaisbrot/MindedHealth/pull/77 (לתוך ברנץ' האפי `feature/hebrew-localization`). נמצאה ותורגמה מחרוזת נוספת שלא הייתה בגיליון המקורי (`register.html` — "Already registered? Click here to login") |
| **PR3 — מסך מטפל** | `therapist_page.html`, `users/therapist_dashboard.html`, `users/patient_detail.html`, `therapist_portal/patient_documentation.html`, `therapist_portal/patient_seizures.html`, `therapist_portal/patient_medications.html` | |
| **PR4 — מסך מטופל (יומן יומי)** | `dashboard/dashboard.html`, `dashboard/category_edit.html`, `dashboard/category_exists.html`, `dashboard/chat.html`, `dashboard/log_category.html`, `dashboard/medication_edit.html`, `medications/medications_page.html`, `medications/medications.html`, `medications/confirm_delete.html`, `insights/insights.html`, `my_statistics/statistics.html` + `dashboard/views.py` (הודעות JSON + `verbose_name` על שדות המודלים) + `what_interested_you/forms.py` | ה-PR הכי גדול — יש מקום לפצל אם ירצה |
| **PR5 — מסך משפחה** | `users/family_dashboard.html`, `family_member_page.html` | מסכים כמעט ריקים היום — PR קטן |
| **PR6 — צ'אט אנונימי** | `chat/room.html` + בדיקת הודעות מערכת ב-`MindedHealth/consumers.py` (כמו `day_ended`) | `dashboard/chat.html` **הוא לא** אותו דבר — זה חלק מ-PR4 (ממשק השאלון היומי, לא הצ'אט בין משתמשים) |
| **PR7 — GPT** | `ai_microservice/main.py`, system prompt בלבד | `prompt_builder.py` נשאר ללא שינוי (§3) |
| — (לא PR, קונפיגורציה) | `CHAT_PROFANITY_WORDS` ב-Secrets Manager | ראו §4 |

**במכוון לא נכלל:** `chatbot/chat.html` — הצ'אטבוט עצמו לא פונקציונלי היום (mock,
ראו `technical-planning-output/chatbot-feature-discovery.md`) — לתרגם ממשק
שלא עובד זה מאמץ מבוזבז; יחכה עד שהפיצ'ר ייבנה בפועל.

---

## 8. PR2 — תרגום מלא ומאושר (97 שורות)

כל התרגומים הבאים מולאו ע"י המשתמשת בעצמה בגיליון (לפי החלטה #5), ואושרו.
Claude הוסיף בסוף כל תרגום את האימוג'י שהופיע במחרוזת האנגלית המקורית, במקומות
שבהם היה אימוג'י (ראו הערה בסוף הטבלה). שום ניסוח עברי כאן לא הומצא ע"י Claude.

גיליון המקור (לתיעוד/היסטוריה): https://claude.ai/artifact/WjspwBDmhSrH5iJDe5iSUn

| # | אנגלית (מקור) | קובץ:שורה | הקשר | תרגום לעברית (מאושר) |
|---|---|---|---|---|
| 1 | MindedHealth | base.html:6 | fallback browser-tab title | *(ללא תרגום — שם המוצר נשאר באנגלית, החלטה #2/#3)* |
| 2 | Home | base.html:111 | קישור בתפריט העליון | עמוד הבית |
| 3 | About | base.html:112 | קישור בתפריט העליון | אודות |
| 4 | Features | base.html:113 | קישור בתפריט העליון | פיצ'רים |
| 5 | Logout | base.html:117 | כפתור בתפריט (רק כשמחובר/ת) | התנתקות |
| 6 | Login | base.html:120 | קישור בתפריט (רק כשלא מחובר/ת) | התחברות |
| 7 | Register | base.html:121 | קישור בתפריט (רק כשלא מחובר/ת) | הרשמה |
| 8 | © 2025 MindedHealth. All rights reserved. | base.html:129 | פוטר, מופיע בכל עמוד | © 2023 MindedHealth. כל הזכויות שמורות *(שינוי השנה הוא בכוונה, אושר ע"י המשתמשת)* |
| 9 | Home - MindedHealth | home.html:3 | browser-tab title | עמוד הבית - MindedHealth |
| 10 | Welcome, {{ user.username }}! | home.html:56 | כותרת לפטיינט מחובר (שם המשתמש/ת מוזרק אוטומטית) | ברוך הבא, {{ user.username }}! |
| 11 | What would you like to do today? | home.html:57 | | מה תרצה לעשות היום? |
| 12 | Document | home.html:59 | כפתור | תיעוד |
| 13 | See Insights | home.html:60 | כפתור | לראות תובנות |
| 14 | Manage Medications | home.html:61 | כפתור | ניהול תרופות |
| 15 | Chat | home.html:62 | כפתור | צ'אט |
| 16 | What interests you? | home.html:63 | כפתור שפותח טופס חיפוש | מה מעניין אותך? |
| 17 | Search mental health topics | home.html:68 | placeholder בתוך תיבת חיפוש | חפש נושאים בבריאות הנפש |
| 18 | Search | home.html:69 | כפתור שליחה | חיפוש |
| 19 | Welcome to MindedHealth, a safe and supportive space where you can track your mental well-being, gain valuable insights, and take small steps toward a healthier, more balanced life. | home.html:86-88 | פסקת פתיחה למי שלא מחובר/ת | ברוכים הבאים ל-MindedHealth, מקום בטוח ותומך שנמצא כאן בשבילכם, ללוות אתכם יום-יום: להקשיב לרגשות שלכם, לגלות תובנות שעוזרות, ולעשות צעד קטן בכל פעם לקראת איזון ורוגע |
| 20 | To understand more about our work and how MindedHealth can help you, please [click here] to visit our About page. | home.html:89-90 | אותה פסקה, [click here] הוא קישור | כדי להבין יותר על העבודה שלנו ואיך MindedHealth יכולה לעזור לכם, [לחצו כאן] לכניסה לעמוד אודות |
| 21 | About Us - MindedHealth | about.html:3 | browser-tab title | אודותינו - MindedHealth |
| 22 | About MindedHealth | about.html:21 | כותרת עמוד | אודות MindedHealth |
| 23 | At MindedHealth, we believe mental well-being should be accessible, understandable, and supported. | about.html:23 | | ב-MindedHealth אנחנו מאמינים שבריאות נפשית צריכה להיות נגישה, פשוטה להבנה ומלווה בתמיכה |
| 24 | Our platform helps users track daily habits, gain insights, and provides a supportive space for families and therapists. | about.html:26 | | הפלטפורמה שלנו מסייעת למשתמשים לעקוב אחרי הרגלים יומיומיים, לקבל תובנות, ומציעה מרחב תומך למשפחות ולמטפלים |
| 25 | Our Mission | about.html:29 | כותרת משנה | המשימה שלנו |
| 26 | To empower individuals and families to take control of their mental well-being with tools, insights, and a supportive community. | about.html:31 | | להעצים כל אחת ואחד, ואת משפחותיהם, לקחת שליטה בבריאות הנפשית שלהם — באמצעות כלים, תובנות וקהילה תומכת |
| 27 | Our Vision | about.html:34 | כותרת משנה | החזון שלנו |
| 28 | A world where mental health is treated with the same care, attention, and innovation as physical health. | about.html:36 | | עולם שבו הבריאות הנפשית מקבלת את אותה תשומת לב, דאגה וחדשנות שמקבלת הבריאות הגופנית |
| 29 | Key Features | about.html:39 | כותרת משנה | פיצ'רים |
| 30 | Some of the tools available on MindedHealth include: | about.html:40 | | בין הכלים שתוכלו למצוא ב-MindedHealth: |
| 31 | 📊 Dashboard | about.html:43 | פריט ברשימה | תיעוד יומי 📊 |
| 32 | 🤖 AI Insights | about.html:44 | פריט ברשימה | תובנות מותאמות אישית 🤖 |
| 33 | 💊 Manage Medications | about.html:45 | פריט ברשימה | ניהול התרופות שלי 💊 |
| 34 | 🔍 Tips & Information | about.html:46 | פריט ברשימה | טיפים ומידע 🔍 |
| 35 | 📝 Family Documentation | about.html:47 | פריט ברשימה | תיעוד יומי בן משפחה 📝 |
| 36 | 💬 Family & Therapist Chat | about.html:48 | פריט ברשימה | צ'אט בני משפחה ומטפלים 💬 |
| 37 | 📈 Activity & Statistics for Therapists | about.html:49 | פריט ברשימה | פעילות וסטטיסטיקות למטפלים 📈 |
| 38 | 🧩 Personalized Recommendations for Therapists | about.html:50 | פריט ברשימה | תובנות למטפלים 🧩 |
| 39 | 🤝 Family Collaboration | about.html:51 | פריט ברשימה | שיתוף בני משפחה 🤝 |
| 40 | You can check the current available features [here]. | about.html:55 | [here] הוא קישור לעמוד Features | תוכל לראות את הפיצ'רים הנוכחיים מכאן |
| 41 | Features - MindedHealth | features.html:3 | browser-tab title | פיצ'רים - MindedHealth |
| 42 | Features | features.html:7 | כותרת | פיצ'רים |
| 43 | MindedHealth provides a variety of tools to support users, family members, and therapists in a safe and accessible way. | features.html:8 | | MindedHealth מציעה מגוון כלים לתמיכה במשתמשים, במשפחות ובמטפלים — בצורה בטוחה ונגישה |
| 44 | For Users | features.html:10 | כותרת משנה | למשתמשים |
| 45 | Dashboard: Track daily activities like sleep, exercise, nutrition, and other habits. | features.html:12 | יש אימוג'י 📊 במקור בתבנית (לא נכלל בעמודת האנגלית המקורית בגיליון) | המעקב היומי שלך: הכיר/י את השינה, הפעילות הגופנית, התזונה וההרגלים שלך, יום אחר יום 📊 |
| 46 | AI Insights: Receive gentle, personalized recommendations to improve well-being and notice patterns in your routine. | features.html:13 | יש אימוג'י 🤖 במקור | קבל/י המלצות מותאמות אישית שעוזרות להכיר את עצמך טוב יותר, ולזהות דפוסים בשגרה שלך 🤖 |
| 47 | Manage Medications: Keep an organized record of medications and reminders. | features.html:14 | יש אימוג'י 💊 במקור | ניהול תרופות: תעד/י את התרופות שלקחת, ונהל/י את התזכורות שלך. 💊 |
| 48 | Tips & Information: Explore helpful advice and strategies for coping with stress, anxiety, or mood changes in a supportive way. | features.html:15 | יש אימוג'י 🔍 במקור | טיפים ומידע: גלו עצות ודרכי התמודדות עם מתח, חרדה או שינויים במצב הרוח בדרך הנוחה לכם 🔍 |
| 49 | For Family Members | features.html:18 | כותרת משנה | לבני משפחה |
| 50 | Document Your Perspective: Share observations and support your loved one's mental health journey safely. | features.html:20 | יש אימוג'י 📝 במקור | תיעוד הנקודת מבט שלך: שתפו תובנות ותמכו ביקירכם בדרך שהם עוברים — בצורה בטוחה ורגישה 📝 |
| 51 | Connect & Share: Chat with other family members and therapists for guidance, advice, and community support. | features.html:21 | יש אימוג'י 💬 במקור | התחברות ושיתוף: צ'אט עם בני משפחה אחרים ומטפלים, לקבלת הכוונה, עצה ותמיכה קהילתית 💬 |
| 52 | For Therapists | features.html:24 | כותרת משנה | למטפלים |
| 53 | Activity & Statistics: View users' daily activities, trends, and detected behavioral patterns. | features.html:26 | יש אימוג'י 📈 במקור | פעילות וסטטיסטיקות: צפייה בפעילות היומית של המשתמשים, במגמות, ובדפוסי התנהגות שהתגלו 📈 |
| 54 | Personalized Recommendations: Suggest tailored interventions and treatment adjustments based on data insights. | features.html:27 | יש אימוג'י 🧩 במקור; §6 — הובהר שזה מתאר פעולה של המטפל, לא פנייה למטופל | הצעות טיפוליות מותאמות אישית ושינויים בתוכנית הטיפול, בהתבסס על תובנות מהנתונים. 🧩 |
| 55 | Family Collaboration: Communicate with families to provide coordinated support for users. | features.html:28 | יש אימוג'י 🤝 במקור | שיתוף פעולה משפחתי: תקשורת עם המשפחה כדי לספק תמיכה מתואמת למשתמשים 🤝 |
| 56 | Login - MindedHealth | login.html:3 | browser-tab title | התחברות - MindedHealth |
| 57 | Login | login.html:58 | כותרת העמוד | התחברות |
| 58 | Username: | login.html:61 | label בשדה | שם משתמש: |
| 59 | Password: | login.html:67 | label בשדה | סיסמה: |
| 60 | Login | login.html:73 | כפתור שליחה | התחברות |
| 61 | Forgot Password? | login.html:77 | | שכחת סיסמה? |
| 62 | Still not registered? [Click here] | login.html:80 | | עוד לא נרשמת? [לחץ כאן] |
| 63 | Register - MindedHealth | register.html:3 | browser-tab title | הרשמה - MindedHealth |
| 64 | Register | register.html:58 | כותרת העמוד | הרשמה |
| 65 | Username: | register.html:70 | label | שם משתמש: |
| 66 | Email: | register.html:76 | label | אימייל: |
| 67 | Password: | register.html:82 | label | סיסמה: |
| 68 | Confirm Password: | register.html:88 | label | אימות סיסמה: |
| 69 | Role: | register.html:94 | label | סוג משתמש |
| 70 | Patient's Email: | register.html:101 | label (מופיע רק אם נבחר role=family) | אימייל המטופל |
| 71 | Register | register.html:108 | כפתור שליחה | הרשמה |
| 97 | Already registered? Click here to login | register.html:113 | **נמצא בפועול בקוד, לא היה בגיליון המקורי** — מקביל ל-#62 (login.html) | כבר נרשמת? [לחץ כאן להתחברות] |

> ⚠️ **אזהרה (מהגיליון):** `password_reset*.html` — 4 עמודים עצמאיים (`<html>` מלא, לא `extends base.html`). צריך `lang`/`dir` משלהם בנפרד — **PR1 לא מכסה אותם**, חובה לטפל בזה בתוך PR2.

| # | אנגלית (מקור) | קובץ:שורה | הקשר | תרגום לעברית (מאושר) |
|---|---|---|---|---|
| 72 | Reset Password | password_reset.html:5 | `<title>` עצמאי | איפוס סיסמה |
| 73 | Reset Password | password_reset.html:56 | כותרת h2 | איפוס סיסמה |
| 74 | Enter your email to receive a password reset link: | password_reset.html:57 | | הכנס את כתובת המייל שלך לקבלת לינק האיפוס |
| 75 | Email | password_reset.html:60 | placeholder | אימייל |
| 76 | Send Reset Link | password_reset.html:64 | כפתור | שליחת לינק האיפוס |
| 77 | Back to Login | password_reset.html:67 | כפתור | חזרה להתחברות |
| 78 | Reset Link Sent | password_reset_done.html:5 | `<title>` | לינק איפוס נשלח |
| 79 | Check Your Email | password_reset_done.html:9 | כותרת h2 | תבדוק את המייל שלך |
| 80 | We've sent instructions to reset your password. Please check your inbox. | password_reset_done.html:10 | | שלחנו הוראות לאיפוס הסיסמה שלך, תוכל לבדוק את תיבת המייל הנכנס שלך להמשך התהליך |
| 81 | Set New Password | password_reset_confirm.html:5 | `<title>` | בחר סיסמה חדשה |
| 82 | Set New Password | password_reset_confirm.html:9 | כותרת h2 | בחר סיסמה חדשה |
| 83 | Reset Password | password_reset_confirm.html:16 | כפתור (שתי ה-labels של השדות עצמן מגיעות מ-Django אוטומטית עם `LANGUAGE_CODE=he`) | איפוס סיסמה |
| 84 | Password Reset Complete | password_reset_complete.html:5 | `<title>` | איפוס הסיסמה הסתיים |
| 85 | Password Reset Successful | password_reset_complete.html:9 | כותרת h2 | הסיסמה אופסה בהצלחה |
| 86 | Your password has been reset. You can now [login] with your new password. | password_reset_complete.html:10 | `[login]` הוא קישור | הסיסמה שלך אופסה בהצלחה. תוכל כעת להתחבר עם הסיסמה החדשה שבחרת |
| 87 | Hi | password_reset_email.html:1 | פתיחת מייל איפוס סיסמה | היי :-) |
| 88 | You requested a password reset for your account. Click the link below to reset your password: | password_reset_email.html:2 | | ביקשת איפוס סיסמה עבור חשבון המשתמש שלך, תלחץ על הלינק למטה לאיפוס הסיסמה שלך |
| 89 | Reset Password | password_reset_email.html:4 | טקסט הקישור במייל | איפוס סיסמה |
| 90 | If you did not request this, you can ignore this email. | password_reset_email.html:6 | | אם לא ביקשת איפוס סיסמה, ניתן להתעלם ממייל זה |
| 91 | Patient | user_forms.py:9 | תווית תצוגה ל-role בהרשמה (ערך שמושמר `'patient'` ב-DB) | מטופל |
| 92 | Therapist | user_forms.py:10 | תווית תצוגה | מטפל |
| 93 | Family Member | user_forms.py:11 | תווית תצוגה | בני משפחה |
| 94 | Required if registering as a family member. | user_forms.py:17 | `help_text` תחת שדה האימייל | נדרש אם מתחברים כמשתמש בן משפחה |
| 95 | Patient email is required for family members. | user_forms.py:30 | הודעת שגיאה מותאמת אישית (לא ברירת מחדל של Django) | האימייל של המטופל נדרש לבני משפחה |
| 96 | Username or Email | user_forms.py:37 | label שדה בטופס ההתחברות | שם משתמש או אימייל |

**הערות טכניות על הטבלה:**
- שורות 31–39 (`about.html`): האימוג'י היה כבר חלק מהמחרוזת האנגלית המקורית שחולצה לגיליון (לדוגמה `"📊 Dashboard"`), ולכן הוא מופיע גם בתחילת האנגלית וגם בסוף התרגום.
- שורות 45–55 (`features.html`): האימוג'י קיים בפועל בתבנית (`templates/features.html` שורות 12–28), אך "נפל" בזמן החילוץ הראשוני למחרוזת האנגלית בגיליון. נוסף בסוף התרגום בהתאם להנחיה.
- שורה 8: השנה בתרגום (2023) שונה בכוונה מהאנגלית המקורית (2025) — **אושר ע"י המשתמשת**, לא טעות.

---

**מצב:** PR1 ו-PR2 מומשו בקוד ונפתחו כ-PRs נפרדים (#76, #77) שמוזגים לברנץ'
האפי `feature/hebrew-localization` (לא ישירות ל-main — main יקבל PR אחד
מה-epic branch בסוף כל התהליך). PR3 ואילך טרם עברו את שלב איתור
המחרוזות/תרגום.
