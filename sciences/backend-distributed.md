# سیستم‌های توزیع‌شده، میکروسرویس و مهندسی بک‌اند
**Distributed Systems, Microservices & Backend Engineering**

**پشته فناوری مرجع:** `Go 1.26` · `gRPC` · `PHP 8.4` · `Laravel 13` · `Redis` · `Express` · `Docker` · `i18n V3`

## مخازن رسمی این شاخه در WORLD-OF-METARANG

| مخزن | نام سابق (`iranpsc`) | پشته فناوری واقعی | موج | لایسنس هدف | تیم‌های مالک |
| :--- | :--- | :--- | :---: | :---: | :--- |
| [core-microservices](https://github.com/WORLD-OF-METARANG/core-microservices) | `Metaverse-Rang-Microservice` | Docker, Go (1.25.13), Go (1.26.0), gRPC, Redis | 1 | `AGPL-3.0` | `backend-microservices` |
| [sso-core](https://github.com/WORLD-OF-METARANG/sso-core) | `SSO-Paradise-Supply-Chain-Go` | Docker, Go (1.26.10), Redis | 2 | `AGPL-3.0` | `backend-microservices`, `security-red-team` |
| [admin-panel](https://github.com/WORLD-OF-METARANG/admin-panel) | `Metaverse-Rang-Microservice-Admin-Panel` | PHP (^8.4), Laravel (^13.0), Laravel Sanctum (^4.3), Redis (^2.2), Docker | 2 | `AGPL-3.0` | `backend-microservices`, `frontend-engineering` |
| [shop-3d-api](https://github.com/WORLD-OF-METARANG/shop-3d-api) | `3DMeta-Shop-Object-3D` | Docker, PHP (^8.3), Laravel (^13.0), Laravel Sanctum (^4.0), Redis (^2.2) | 2 | `AGPL-3.0` | `backend-microservices` |
| [faqhub-api](https://github.com/WORLD-OF-METARANG/faqhub-api) | `FaqHub-Backend` | Docker, PHP (^8.4), Laravel (^13.0), Laravel Sanctum (^4.3), Vite (^6.2.4) | 2 | `AGPL-3.0` | `backend-microservices` |
| [i18n-engine](https://github.com/WORLD-OF-METARANG/i18n-engine) | `Metaverse-Rang-language-translator` | نامشخص | 3 | `AGPL-3.0` | `backend-microservices`, `content-social-media` |
| [map-api](https://github.com/WORLD-OF-METARANG/map-api) | `Metaverse-Rang-MAP-backend` | Docker, Express (^4.18.2) | 3 | `AGPL-3.0` | `backend-microservices`, `smart-city-development` |

## تسک‌های ثبت‌شده در صف این شاخه

| شناسه تسک | اپیک | مخزن مقصد | سطح | امتیاز پایه | نسخه تمپلیت | وضعیت |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: |
| `EP-01-SPEC` | `EP-01` | `core-microservices` | `L3-advanced` | **775** | `v2.1.0` | `blocked` |
| `EP-01-BE` | `EP-01` | `core-microservices` | `L3-advanced` | **875** | `v2.1.0` | `blocked` |
| `EP-02` | `EP-02` | `task-hub` | `L4-architect` | **1900** | `2.1.0` | `scheduled` |
| `EP-02-CONTRACTS` | `EP-02` | `shared-contracts` | `L4-architect` | **1750** | `2.1.0` | `completed` |
| `MR-ALN-06-MARKET` | `EP-ALN-00` | `shop-3d-api` | `L3-advanced` | **875** | `v2.3.0` | `blocked` |
| `MR-ALN-07-CORE` | `EP-ALN-00` | `core-microservices` | `L4-architect` | **1900** | `v2.3.0` | `blocked` |
| `MR-ALN-08-ADMIN` | `EP-ALN-00` | `admin-panel` | `L3-advanced` | **700** | `v2.3.0` | `blocked` |
| `MR-ALN-11-MAP` | `EP-ALN-00` | `map-api` | `L3-advanced` | **875** | `v2.3.0` | `blocked` |
| `MR-ALN-13-KNOWLEDGE` | `EP-ALN-00` | `faqhub-api` | `L2-standard` | **438** | `v2.3.0` | `blocked` |
| `MR-CAL-01-I18N` | `EP-CAL-00` | `i18n-engine` | `L3-advanced` | **875** | `v2.3.0` | `blocked` |
| `MR-CAL-02-HUB-SYNC` | `EP-CAL-00` | `core-microservices` | `L3-advanced` | **900** | `v2.3.0` | `blocked` |
| `MR-ENTRY-02-CORE` | `EP-ENTRY-00` | `core-microservices` | `L4-architect` | **1900** | `v2.3.0` | `blocked` |
| `MR-ENTRY-05-MON` | `EP-ENTRY-00` | `core-microservices` | `L3-advanced` | **900** | `v2.3.0` | `blocked` |
| `MR-SSO-SEC-01` | `MR-AUDIT-REM-02` | `sso-core` | `L4-architect` | **1600** | `v2.3.0` | `completed` |
| `EP-MFL-CORE-00` | `EP-MFL-CORE-00` | `multiverse-foundation` | `L4-architect` | **2000** | `2.2.0` | `backlog` |
| `MR-FIX-SHOP3D-SEC-S3A-07` | `EP-ORG-AUDIT-00` | `shop-3d-api` | `L2-standard` | **350** | `v2.3.0` | `dispatched` |
| `MR-FIX-SHOP3D-SEC-S3A-02` | `EP-ORG-AUDIT-00` | `shop-3d-api` | `L4-architect` | **1000** | `v2.3.0` | `dispatched` |
| `MR-FIX-SHOP3D-SEC-S3A-04` | `EP-ORG-AUDIT-00` | `shop-3d-api` | `L4-architect` | **1000** | `v2.3.0` | `dispatched` |
| `MR-FIX-FAQHUB-SEC-FHA-03` | `EP-ORG-AUDIT-00` | `faqhub-api` | `L3-advanced` | **700** | `v2.3.0` | `dispatched` |
| `MR-FIX-FAQHUB-SEC-FHA-01` | `EP-ORG-AUDIT-00` | `faqhub-api` | `L4-architect` | **1000** | `v2.3.0` | `dispatched` |
| `MR-FIX-FAQHUB-SEC-FHA-05` | `EP-ORG-AUDIT-00` | `faqhub-api` | `L3-advanced` | **700** | `v2.3.0` | `dispatched` |
| `MR-FIX-FAQHUB-SEC-FHA-06` | `EP-ORG-AUDIT-00` | `faqhub-api` | `L3-advanced` | **700** | `v2.3.0` | `dispatched` |
| `MR-FIX-FAQHUB-SEC-FHA-04` | `EP-ORG-AUDIT-00` | `faqhub-api` | `L3-advanced` | **700** | `v2.3.0` | `dispatched` |
| `MR-FIX-COREMI-SEC-CORE-01` | `EP-ORG-AUDIT-00` | `core-microservices` | `L4-architect` | **1000** | `v2.3.0` | `dispatched` |
| `MR-FIX-COREMI-SEC-CORE-02` | `EP-ORG-AUDIT-00` | `core-microservices` | `L4-architect` | **1000** | `v2.3.0` | `dispatched` |
| `MR-FIX-COREMI-SEC-CORE-03` | `EP-ORG-AUDIT-00` | `core-microservices` | `L4-architect` | **1000** | `v2.3.0` | `dispatched` |
| `MR-FIX-COREMI-SEC-CORE-04` | `EP-ORG-AUDIT-00` | `core-microservices` | `L4-architect` | **1000** | `v2.3.0` | `dispatched` |
| `MR-FIX-FAQHUB-SEC-FHA-02` | `EP-ORG-AUDIT-00` | `faqhub-api` | `L4-architect` | **1000** | `v2.3.0` | `dispatched` |
| `MR-FIX-ADMINP-SEC-AP-01` | `EP-ORG-AUDIT-00` | `admin-panel` | `L3-advanced` | **700** | `v2.3.0` | `dispatched` |
| `MR-FIX-ADMINP-SEC-AP-02` | `EP-ORG-AUDIT-00` | `admin-panel` | `L3-advanced` | **700** | `v2.3.0` | `dispatched` |
| `MR-FIX-ADMINP-SEC-AP-04` | `EP-ORG-AUDIT-00` | `admin-panel` | `L2-standard` | **350** | `v2.3.0` | `dispatched` |
| `MR-FIX-ADMINP-SEC-AP-05` | `EP-ORG-AUDIT-00` | `admin-panel` | `L2-standard` | **350** | `v2.3.0` | `dispatched` |
| `MR-FIX-COREMI-SEC-CORE-06` | `EP-ORG-AUDIT-00` | `core-microservices` | `L3-advanced` | **700** | `v2.3.0` | `dispatched` |
| `MR-FIX-SHOP3D-SEC-S3A-01` | `EP-ORG-AUDIT-00` | `shop-3d-api` | `L4-architect` | **1000** | `v2.3.0` | `dispatched` |
| `MR-FIX-SHOP3D-SEC-S3A-03` | `EP-ORG-AUDIT-00` | `shop-3d-api` | `L4-architect` | **1000** | `v2.3.0` | `dispatched` |
| `MR-FIX-SHOP3D-SEC-S3A-05` | `EP-ORG-AUDIT-00` | `shop-3d-api` | `L3-advanced` | **700** | `v2.3.0` | `dispatched` |
| `MR-FIX-SHOP3D-SEC-S3A-06` | `EP-ORG-AUDIT-00` | `shop-3d-api` | `L3-advanced` | **700** | `v2.3.0` | `dispatched` |
| `MR-FIX-FAQHUB-SEC-FHA-07` | `EP-ORG-AUDIT-00` | `faqhub-api` | `L2-standard` | **350** | `v2.3.0` | `dispatched` |
| `MR-FIX-SSOCOR-SEC-SSO-02` | `EP-ORG-AUDIT-00` | `sso-core` | `L3-advanced` | **700** | `v2.3.0` | `dispatched` |
| `MR-FIX-SSOCOR-SEC-SSO-03` | `EP-ORG-AUDIT-00` | `sso-core` | `L3-advanced` | **700** | `v2.3.0` | `dispatched` |
| `MR-FIX-SSOCOR-SEC-SSO-04` | `EP-ORG-AUDIT-00` | `sso-core` | `L3-advanced` | **700** | `v2.3.0` | `dispatched` |
| `MR-FIX-SSOCOR-SEC-SSO-06` | `EP-ORG-AUDIT-00` | `sso-core` | `L2-standard` | **350** | `v2.3.0` | `dispatched` |
| `MR-FIX-MAPAPI-SEC-MA-01` | `EP-ORG-AUDIT-00` | `map-api` | `L4-architect` | **1000** | `v2.3.0` | `dispatched` |
| `MR-FIX-MAPAPI-SEC-MA-02` | `EP-ORG-AUDIT-00` | `map-api` | `L3-advanced` | **700** | `v2.3.0` | `dispatched` |
| `MR-FIX-MAPAPI-SEC-MA-03` | `EP-ORG-AUDIT-00` | `map-api` | `L3-advanced` | **700** | `v2.3.0` | `dispatched` |
| `MR-FIX-I18NEN-SEC-I18N-01` | `EP-ORG-AUDIT-00` | `i18n-engine` | `L3-advanced` | **700** | `v2.3.0` | `dispatched` |
| `MR-FIX-I18NEN-SEC-I18N-03` | `EP-ORG-AUDIT-00` | `i18n-engine` | `L3-advanced` | **700** | `v2.3.0` | `dispatched` |
| `MR-FIX-SSOCOR-SEC-SSO-01` | `EP-ORG-AUDIT-00` | `sso-core` | `L4-architect` | **1000** | `v2.3.0` | `completed` |
| `MR-FIX-SSOCOR-SEC-SSO-05` | `EP-ORG-AUDIT-00` | `sso-core` | `L3-advanced` | **700** | `v2.3.0` | `completed` |
| `MR-FIX-ADMINP-SEC-AP-03` | `EP-ORG-AUDIT-00` | `admin-panel` | `L3-advanced` | **700** | `v2.3.0` | `dispatched` |
| `MR-FIX-COREMI-SEC-CORE-05` | `EP-ORG-AUDIT-00` | `core-microservices` | `L3-advanced` | **700** | `v2.3.0` | `dispatched` |
| `MR-FIX-COREMI-SEC-CORE-07` | `EP-ORG-AUDIT-00` | `core-microservices` | `L2-standard` | **350** | `v2.3.0` | `dispatched` |
| `MR-FIX-MAPAPI-SEC-MA-04` | `EP-ORG-AUDIT-00` | `map-api` | `L2-standard` | **350** | `v2.3.0` | `dispatched` |
| `MR-FIX-I18NEN-SEC-I18N-02` | `EP-ORG-AUDIT-00` | `i18n-engine` | `L3-advanced` | **700** | `v2.3.0` | `completed` |
| `MR-FIX-I18NEN-SEC-I18N-04` | `EP-ORG-AUDIT-00` | `i18n-engine` | `L2-standard` | **350** | `v2.3.0` | `dispatched` |
| `MR-FIX-I18NEN-SEC-I18N-05` | `EP-ORG-AUDIT-00` | `i18n-engine` | `L2-standard` | **350** | `v2.3.0` | `dispatched` |
| `MR-FIX-I18NEN-SEC-I18N-06` | `EP-ORG-AUDIT-00` | `i18n-engine` | `L2-standard` | **350** | `v2.3.0` | `dispatched` |
| `MR-RCA-CORE-MICROSERVICES-183` | `EP-INFRA-00` | `core-microservices` | `L3-advanced` | **700** | `2.2.0` | `in-progress` |
| `MR-RCA-I18N-ENGINE-36` | `EP-INFRA-00` | `i18n-engine` | `L3-advanced` | **625** | `2.2.0` | `in-progress` |
| `MR-AUTH-OAUTH-REDIRECT-AND-SEC-HARDENING-242` | `EP-INFRA-00` | `core-microservices` | `L3-advanced` | **1200** | `v2.4.0` | `in-progress` |
| `MR-RCA-CORE-MICROSERVICES-272` | `EP-INFRA-00` | `core-microservices` | `L3-advanced` | **625** | `2.2.0` | `in-progress` |
| `MR-FIX-AP-REMOVE-DEPENDABOT-01` | `` | `admin-panel` | `L4-architect` | **1250** | `2.2.0` | `completed` |
| `MR-FIX-CM-PR271-SETUP-DB-AND-DATA14-01` | `EP-ORG-AUDIT-00` | `core-microservices` | `L3-advanced` | **850** | `v2.3.0` | `scheduled` |

## برترین مجریان تأییدشده این شاخه

| رتبه | شناسه شهروندی | گیت‌هاب | تراز خالص شاخه | رزومه |
| :---: | :--- | :--- | :---: | :--- |
| 1 | 🆔 Roster Verified · Pending Claim | @abbasajorlou1371 | $\color{#16a34a}{\textbf{+164,739.7\ XP}}$ | [مشاهده رزومه](../contributors/profiles/abbasajorlou1371.md) |
| 2 | `HM-2000007` | @theAwmin | $\color{#16a34a}{\textbf{+31,261.5\ XP}}$ | [مشاهده رزومه](../contributors/profiles/HM-2000007.md) |
| 3 | `HM-2000001` | @hosseinqadiri | $\color{#16a34a}{\textbf{+20,544.0\ XP}}$ | [مشاهده رزومه](../contributors/profiles/HM-2000001.md) |
| 4 | 🆔 Internal Team · Pending HM | @mraura-dev | $\color{#16a34a}{\textbf{+9,508.5\ XP}}$ | [مشاهده رزومه](../contributors/profiles/mraura-dev.md) |
| 5 | 🆔 Open-Source Contributor | @loveumom | $\color{#16a34a}{\textbf{+3,000.0\ XP}}$ | [مشاهده رزومه](../contributors/profiles/loveumom.md) |
| 6 | 🆔 Open-Source Contributor | @git-abbas-ajorloo | $\color{#16a34a}{\textbf{+2,650.0\ XP}}$ | [مشاهده رزومه](../contributors/profiles/git-abbas-ajorloo.md) |
| 7 | 🆔 Roster Verified · Pending Claim | @AmirHosseinAminiDev | $\color{#16a34a}{\textbf{+1,450.0\ XP}}$ | [مشاهده رزومه](../contributors/profiles/AmirHosseinAminiDev.md) |
| 8 | 🆔 Roster Verified · Pending Claim | @parhamaminloo | $\color{#16a34a}{\textbf{+1,100.0\ XP}}$ | [مشاهده رزومه](../contributors/profiles/parhamaminloo.md) |
| 9 | 🆔 Roster Verified · Pending Claim | @parsabr80 | $\color{#16a34a}{\textbf{+950.0\ XP}}$ | [مشاهده رزومه](../contributors/profiles/parsabr80.md) |
| 10 | 🆔 Open-Source Contributor | @git-root | $\color{#16a34a}{\textbf{+350.0\ XP}}$ | [مشاهده رزومه](../contributors/profiles/git-root.md) |
| 11 | 🆔 Roster Verified · Pending Claim | @Ali0011k | $\color{#16a34a}{\textbf{+75.0\ XP}}$ | [مشاهده رزومه](../contributors/profiles/Ali0011k.md) |
