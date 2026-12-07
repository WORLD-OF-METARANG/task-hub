# 🤖 راهنمای نصب و اتصال WORLD-OF-METARANG Governance App

1. وارد `https://github.com/organizations/WORLD-OF-METARANG/settings/apps/new` شوید.
2. **GitHub App name:** `WORLD-OF-METARANG Governance App`
3. **Homepage URL:** `https://github.com/WORLD-OF-METARANG/task-hub`
4. **Webhook URL:** `https://<your-worker-url>/api/github-webhook` + یک رمز تصادفی برای **Webhook secret**.
5. **Repository permissions:**
   - `Administration`: **Read and write** *(جهت تنظیم خودکار Branch Protection و Auto-Merge)*
   - `Contents`: **Read and write** *(کامیت اسکیما، آرشیو، `metarang-core.yml` و رزومه‌ها)*
   - `Issues`: **Read and write** *(ثبت و انتقال `transferIssue`)*
   - `Pull requests`: **Read and write** *(باز کردن و Auto-Merge کردن PRهای تمپلیت)*
   - `Workflows`: **Read and write** *(تزریق خودکار `metarang-core.yml`)*
   - `Checks` & `Metadata`: **Read-only**
6. **Subscribe to events:** تیک‌های `Repository`, `Issues`, `Issue comment`, `Pull request`, `Pull request review` را بزنید.
7. پس از ساخت، یک **Private key (.pem)** تولید کنید و با دستور زیر به فرمت PKCS#8 استاندارد Web Crypto تبدیل نمایید:
   ```bash
   openssl pkcs8 -topk8 -inform PEM -outform PEM -nocrypt -in downloaded-key.pem -out app-pkcs8.pem
   ```
8. App را روی کل ارگانیزیشن `WORLD-OF-METARANG` (گزینه **All repositories**) نصب کنید و `App ID`، `Installation ID` و محتوای `app-pkcs8.pem` را با `npx wrangler secret put` در Worker ثبت کنید.
