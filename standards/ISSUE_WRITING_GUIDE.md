# 📘 دستورالعمل استاندارد ایشونویسی و چرخه اجرای تسک در WORLD-OF-METARANG (`v2.1.0`)

## ۱. استاندارد نام‌گذاری عنوان
```text
[TASK_UID] عنوان دقیق و فنی تسک | رزومه بین الملل متن باز
```

## ۲. تفکیک فیلدهای Mandatory و Optional
- **فیلدهای Mandatory:** توسط **Gemini AI Spec Hard Gate** روی PR بررسی می‌شوند؛ عدم پوشش حتی یک مورد، دکمه مرج را قفل می‌کند.
- **فیلدهای Optional:** مرج را مسدود نمی‌کنند اما پوشش آن‌ها امتیاز کیفیت (`Q_exec`) مجری را تا سقف `1.25` افزایش می‌دهد.

## ۳. دستورات چرخه مشارکت
- درخواست اجرا: `/apply @github_username HM-xxxxxxx`
- تخصیص توسط لید: `/assign @github_username`
- ثبت PR: درج دقیق `Task-UID`، `Citizen-ID: HM-xxxxxxx` و `Closes #<issue>` + تیک DCO/License.
