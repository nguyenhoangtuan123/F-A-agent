# Changelog

## 2026-12-22

- Added “Trợ lý dòng tiền” (`tro-ly-dong-tien.bat`), a separate five-step Vietnamese page for non-technical users: 13-week cash forecast from the team Excel template, three customer-payment cases, payment options, allocation by priority, and draft reminders. Nothing is sent or paid by the app.
- Added `web/index.html`, a redesigned single-page version of the cash assistant that runs in the browser without Python. Entered data stays in that browser; Excel import and export need a network connection the first time.
- Added the “Đọc hóa đơn” page to the Streamlit version: an agent reads invoice images and PDFs, checks them against rules and the existing entries, and queues them for a person to approve before they reach the forecast. The Streamlit version now opens on this page, shows the original next to the extracted fields with a rule checklist, keeps an approval log, and exports results to Excel. Navigation is down to three tabs; the cash actions are reached from the forecast page. Needs `GEMINI_API_KEY` or `ANTHROPIC_API_KEY` in Streamlit secrets (Gemini is used when both are set); `MA_TRUY_CAP` optionally limits it to links ending in `?ma=…`. Clean documents take one AI call. For flagged ones the agent chooses its own tools, then proposes to add, skip, or wait for a reply, with evidence and a draft letter; it cannot send, pay, or post anything, and only the ledger entries it looks up are sent to the AI. Documents are sent to the chosen AI service; Google may use free-tier Gemini content to improve its products.
- Amount fields in `web/index.html` accept a typed “+” (and “-” for payments), and each invalid field says what to fix. The 13-week table can also be viewed as weekly money-in/money-out bars or as a summary of what the business has and owes.
- Example data and the user's own data are now two separate sets, switched from the top bar. Loading a workbook writes only to the user's set, so the example is never lost. Added a filled-in sample workbook.
- Users can load the files they already have (Excel or CSV in any layout, Word, PDF, photos). Code recognises the columns and converts dates and amounts; AI is used only for unknown columns or to transcribe documents without a table. Every load, the built-in template included, goes through a review screen where the user chooses to add to or replace their rows.
- Added a second, independent invoice agent that re-reads each document without seeing the first agent's result. Python compares both readings and sends differences to the reviewer. Evidence in a proposal must now name its source, and amounts or dates that no tool returned are rejected.
- Fixed logic gaps in the invoice agent: it can no longer change amounts without re-reading the document, conclude before seeing tool results, or skip an invoice whose number matches but amount differs. It is told what remains after each turn, and unread invoices are always reported.
- Redesigned `web/index.html` as a financial dashboard: sidebar and mobile bottom bar, key figures with formulas, an interactive weekly/daily chart (range, crosshair, fullscreen, PNG), 13-week table with CSV export, spending mix, sortable entries, Ctrl+K search, hidden-amounts mode, and light/dark themes. The forecast code is unchanged.
- Added a “Tổng kết quý” page: net cash, collected and paid totals compared with the previous quarter, monthly money-in/money-out columns, collection and savings rings, spending by group, observations, and latest entries. It adds up only recorded entries by due date; the example set gains fictional past months that are not in its ledger.
- `web/index.html` now opens on a welcome page and has a “Giới thiệu” page. New F logo, Be Vietnam Pro typeface, brand colours in light and dark, bolder sidebar. The forecast and quarterly pages export to Excel and to PDF through the print dialog. A message window opens a pre-filled email to the team; nothing is sent until the user sends it. Added background, chart and count-up motion, switched off when the system asks for reduced motion.
- Added a receivables-to-cash flow to `web/index.html`: “Công nợ” (what each customer and supplier owes, by age), “Duyệt chi” (approve, reschedule, or reject each payment while comparing the lowest balance if paid today, on time, or 14 days later), and “Thu chi” (dated receipts and payments, partial amounts allowed, cancellable). Recording cash updates the entry, the available balance, the forecast, and the quarterly page, which now uses voucher dates when present. A payment must be approved first and cannot exceed usable cash. The app moves no money, and approval is a single-browser record, not multi-user authorisation. The overview page shows the flow with open work at each step.
- `web/index.html` now has three separate screens: a product introduction page with its own menu for visitors, the example company, and “Trang của tôi” after signing up or signing in. This is demo-only sign-in: accounts and figures stay in the visitor's browser, passwords are stored only as salted PBKDF2 hashes, and it is not a security boundary for shared devices. Visitors can try every page on the example; loading or typing their own data asks them to sign up. The first account created in a browser keeps data entered there earlier.
- Fixed `web/index.html` layout and consistency: every page now uses the same content width, entries are listed by date, overdue totals and approval counts agree across pages, empty-page links open the data screen instead of the introduction, the message button is a chat bubble in the bottom-right corner of every page with sample questions and prewritten answers (no AI call), buttons and headings no longer wrap or overlap in narrow windows, and the invoice page explains when AI reading is off instead of showing disabled buttons.
- Recoloured `web/index.html` in green: pastel gradient background, dark green balance panel, and bright lime for selected items, with raised pill buttons and soft layered shadows. Text is larger throughout. The page now opens in the light theme unless the user picks dark.
- The interface, Copilot answers, briefs, PDF, Excel reports, and Guide are in Vietnamese by default, with an English switch in the sidebar (`FPA_LANGUAGE` sets the default). Calculations, stored plans, templates, and backups are unchanged.
- Ledger and planning uploads accept Vietnamese column names.
- Copilot no longer inherits the previous question's filters because a name merely contains “it” (for example Facilities or IT Ops).
- “Which department is over budget” now nets each group's total instead of listing every group with any overspent row.
- “Compare June and July” compares the two months, and monthly trends are listed in calendar order in answers and workbooks.
- The actuals template can be uploaded as downloaded: blank amounts are ignored. First-of-month Excel date cells are accepted as planning periods.
- A zero net variance is described as neutral rather than unfavorable in the management brief.
- Fixed the Guide page and repository check on Windows systems whose default encoding is not UTF-8.
- Both Copilots read common Vietnamese questions (with or without accents) locally, show the interpreted question, and refuse wording or names they do not recognize.
- Naming the Marketing Campaigns account no longer limits the answer to the Marketing department.
- Added “which department/account/month spent the most/least”. Accented department and account names are matched exactly.
- PDF briefs embed an installed Unicode font, so Vietnamese text prints correctly; `###` headings are formatted.
- CSV uploads accept Excel's UTF-16 exports, explain unsupported encodings, and keep names such as “NA”.
- Added `start.bat` for one-click Windows startup and a GitHub Actions workflow.
- Restored `.gitignore`, `.dockerignore`, and `.env.example`, which the documentation relies on.

## 2026-09-30

- Fixed natural-language budget/forecast what-ifs, including “increase Marketing budget by 8% for next month”, with explicit date resolution and protected closed periods.
- Added before/after amounts, profit and variance impacts, cash timing, and a separate illustrative forecast case for budget changes. No revenue uplift is assumed from higher spend.
- Added what-if period follow-ups and Excel exports containing proposed inputs, both impact cases, and calculation assumptions.
- Kept proposals reviewable without saving, enforced target-specific locks in the UI, and added calculation, scope, cash, export, and application regressions.
- Updated the in-app guides and public documentation with a worked example and clear budget-versus-forecast explanations.

## 2026-09-23

- Added visible top navigation for Reporting, Planning, Budgeting, Forecasting, Business drivers, Cash planning, Plan review, and Guide; moved reporting tabs above the cards.
- Added planning Copilot to every planning page with validated report scopes, follow-ups, history, Excel exports, bounded optional intent routing, and full-width reading. Saved changes invalidate old chat context; proposals still require explicit application.
- Added unified in-app user guides and refreshed navigation documentation/screenshots.


## Unreleased — FP&A planning workspace

- Added full-width budgeting, forecast/scenario, business-driver, cash, review/version, and planning-assistant screens.
- Added monthly budget inputs, annual weighted allocation, price × volume revenue, workforce timing/benefits/raises, and capital depreciation models.
- Added forecast baselines, actual/forecast splicing, rolling cross-year horizons, version comparisons, and past-only historical baseline evaluation.
- Added SQLite persistence, atomic revision snapshots, stale-edit protection, approved-version locks, and new-draft backup restoration.
- Added reviewable planning-assistant proposals and FP&A workbooks with financial/model detail.
- Added synthetic planning inputs, a user guide, application screenshots, and planning calculation/storage/UI regressions.

## Earlier — actuals workflow and repository preparation

- Contained wide Copilot tables and long text inside replies; tightened chat spacing, header sizing, and message styling.

- Improved Copilot reading with a naturally sized latest reply, collapsible history, a composer above replies, and full-width chat that preserves session context.

- Added reporting-year/cutoff and currency controls, reconciled dashboard views, and clearer empty-data handling.
- Added a material-variance review register, ownership and explanation validation, ledger-bound JSON backup/restore, and a styled month-end reporting pack.
- Strengthened CSV/XLSX validation, zero-budget treatment, duplicate-header checks, numeric bounds, and formula-safe exports.
- Hardened Copilot source/entity/period scope, follow-up history, tool schemas, call budgets, provider failures, and external-rate validation.
- Added offline regression and Streamlit interaction coverage, a pinned environment snapshot, CI configuration, and a non-root container definition.
- Rebuilt the README with actual screenshots, a synthetic SGD scenario, architecture, deployment boundaries, validation evidence, and user and technical documentation.

Live-provider evaluation, hosted CI, and production deployment acceptance remain separate verification steps.
