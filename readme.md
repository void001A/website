# EduThink — Persian RTL educational platform

An existing Persian e-learning HTML template being adapted to a Python/Django demonstration platform. The frontend's original styling, images, Persian fonts and bundled JavaScript libraries are retained.

**Current status: initial Django scaffold, with the reported template-rendering error fixed. Broader implementation remains unfinished.**

The complete brief arrived after an initial scaffold had already been added and explicitly requires approval before implementation. The owner subsequently authorized running the scaffold and fixing the reported rendering error; broader implementation remains paused. Original HTML files and the sibling `orginal/` folder remain unchanged. Read [architecture.md](architecture.md) for the full inspection, architecture, file inventory, known defects and remaining phases.

## What this project is intended to demonstrate

- Featured courses, categories, instructor profiles and clearly fictional testimonials.
- Searchable/filterable course listings with consistent prices and individual slug URLs.
- Educational bundles and a clearly labeled no-payment enrollment workflow.
- Temporary demo accounts, personal enrollments and lesson progress.
- Server-validated contact forms with an in-memory management inbox.
- A Persian RTL administration dashboard for courses, packages, categories, instructors, prices, enrollments and site content.

These are the intended deliverables. The scaffold contains draft code for many of them, but they have not yet been completed and accepted.

## No database

The design uses Python dictionaries and lists only. It does not configure SQLite, PostgreSQL, MySQL, MongoDB or any other database; it defines no Django ORM models or migrations.

Runtime edits and submitted records are held in the memory of one server process. Stopping, restarting or auto-reloading that process clears accounts, login tokens, management edits, enrollments, progress and submitted messages. Initial seed content comes from `academy/data.py` in the current draft.

No real payment is processed, no email/newsletter is sent and no real certificate is issued. Instructor identities, ratings and other promotional content must be presented as fictional. The supplied template contains no complete lesson-video files.

## Requirements

- Python 3.12 or later; the initial configuration check used Python 3.12.
- A terminal such as Windows PowerShell.
- Internet access for installing Django the first time.
- No Node.js, frontend build step, database server or payment account is required.

## Local setup and run instructions

**The commands below start the current development scaffold, not a finished application.** The reported home/catalog/detail template parsing error has been repaired, and public-page rendering checks pass. Full workflow acceptance still requires the approved integration/testing phases.

Open PowerShell in this `persian/` directory. From the parent project directory, use:

```powershell
cd .\persian
```

Create an isolated environment if it does not already exist:

```powershell
python -m venv .venv
```

Install the project dependencies and check Django configuration:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000 --noreload
```

Optionally enable the demo administrator before starting the process. This prompts for a password without placing the password literal in shell history. Choose at least 12 characters:

```powershell
$env:EDUTHINK_ADMIN_EMAIL = 'admin@eduthink.test'
$demoAdminSecret = Read-Host 'Choose a demo admin password (at least 12 characters)' -AsSecureString
$env:EDUTHINK_ADMIN_PASSWORD = [System.Net.NetworkCredential]::new('', $demoAdminSecret).Password
Remove-Variable demoAdminSecret
```

If the administrator password is absent or shorter than 12 characters, the draft does not create an admin account. Public registration does not create administrators.

Start one local process, without automatic reloading:

```powershell
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000 --noreload
```

Open [the local homepage](http://127.0.0.1:8000/) in your browser. Press `Ctrl+C` in the server terminal to stop it. After changing Python/template code, stop and start it again; this also resets all temporary state.

Do **not** run `migrate`, `makemigrations` or `createsuperuser`. This project does not use Django's database-backed admin site or persistent user model.

The virtual environment already created during this session can be reused. Activation is optional because the commands explicitly call its Python interpreter. Opening an original `.html` file directly will show the old static template, not the Django application.

## Draft route guide

These routes describe the provisional code and are not a statement that all workflows have passed testing.

| Address | Purpose |
| --- | --- |
| `/`, `/index-2.html`, `/index-3.html` | Home variations; page rendering verified. |
| `/course-grid.html`, `/course-list.html`, `/course-video.html` | Course layouts; page rendering verified. |
| `/courses/python-foundations/` | Example course detail URL; page rendering verified. |
| `/pricing-plans.html` | Educational package listing draft. |
| `/instructors.html` | Instructor listing draft. |
| `/blog.html` | Article listing draft. |
| `/contact-us.html` | Contact form draft; no external delivery. |
| `/register.html`, `/login.html` | Temporary account forms. Use fictional information only. |
| `/account/` | Signed-in user's draft learning area. |
| `/manage/` | Custom demo administration interface. Sign in with the configured admin email/password. |
| `/faqs.html`, `/about-us.html`, `/testimonials.html` | Information pages. |

The forgotten-password screen explains the absence of real recovery/email delivery. Restarting clears public accounts; the configured admin is recreated at startup.

## Verification and known limits

Completed before the pause:

- Original template inspection: 21 HTML pages and 230 supplied files.
- Confirmed absence of an existing administration panel.
- Django configuration check passed without issues.
- Initial page-render smoke check identified a template-conversion bug: a Django `>` comparison became the HTML entity `&gt;`.
- On the owner's fix request, both affected course-card templates were corrected. The conversion helper now restores entities only within Django template expressions, preserving ordinary HTML escaping.
- All 35 templates compile; 41 public-page render checks and two missing-page/404 checks pass. Live requests to the homepage, grid/list catalogs and a course detail page return HTTP 200.

Still required after approval:

- Validate every public/admin workflow beyond the completed public-page render checks.
- Separate the provisional combined application into focused modules/apps.
- Finish shared navbar/footer includes and Django static references.
- Meet the complete product schema and the 1,000,000–5,000,000-toman demo price range.
- Complete price-range filtering and popularity sorting.
- Validate all management, enrollment, authentication, CSRF and ownership flows.
- Check responsiveness, original animations/sliders, images, fonts, links and 404 behavior in a browser.

Latest local run, 2026-11-03: after the authorized rendering fix, the development server was restarted at `http://127.0.0.1:8000/` with `--noreload`. The homepage and checked course pages return HTTP 200. The server was left running in the task's background terminal. Restarting clears any temporary demo accounts and records.

No automated end-to-end test suite or browser validation has been completed. This local demonstration is not ready for public deployment, multiple worker processes, persistent accounts or real transactions.

## Configuration

The draft reads these environment variables at process startup:

| Variable | Current meaning |
| --- | --- |
| `EDUTHINK_ADMIN_EMAIL` | Admin email; defaults to `admin@eduthink.test` when admin is enabled. |
| `EDUTHINK_ADMIN_PASSWORD` | Admin password, minimum 12 characters; absent means admin disabled. |
| `DJANGO_SECRET_KEY` | Optional stable signing secret. When absent, a random process-local secret is generated. Never commit a real secret. |
| `DJANGO_DEBUG` | Defaults to `1` for local development. Setting `0` enables secure cookies and requires a properly configured HTTPS environment. |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated allowed hosts; defaults to loopback/local hostnames. |

These options do not make the memory-only scaffold suitable for production. Keep it bound to `127.0.0.1` for the intended local presentation.

## Assets and source preservation

`assets/` contains the supplied frontend resources. The 21 top-level HTML files remain reference originals; Django reads `templates/`. Added integration styling and behavior are in `assets/css/demo.css` and `assets/js/demo.js`.

`tools/build_templates.py` was used once to adapt the supplied markup. It requires Beautiful Soup in the interpreter used to run it, and is not part of normal setup or startup. It rewrites generated templates; do not rerun it as a repair step or after manual edits without reviewing its behavior.

Existing template assets keep their original licensing. The next approved content phase must verify the relevance and licensing of any additional educational images.
