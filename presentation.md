# EduThink — Full Project Guide, Architecture and Presentation Script

This document explains what was built in the `persian/` folder, how the frontend and the
Python/Django backend work together, how every core logic is implemented, how the admin
area works, and how the comment view counter behaves. It ends with a page-by-page script
you can follow while presenting the running site.

Everything described here exists in the code in this folder. Where something is a demo
limitation (no database, no payment, no email), the limitation is stated explicitly.

---

## 1. Project in one paragraph

EduThink is a Persian (RTL) e-learning website. The visual design, fonts, images and
JavaScript libraries come from an existing 21-page HTML template. Those pages were
converted into Django templates and driven by Python data instead of hardcoded text.
Instead of a database, all content lives in Python dictionaries/lists and in the memory
of one running server process. The site has a public catalog, course/article pages,
a demo enrollment flow, demo accounts, an in-memory comment system, and a custom
Persian admin panel under `/manage/` that can add, edit and delete content and prices.

The point of the project is to demonstrate server-side rendering, routing, form
validation, permissions, CSRF protection and a complete CRUD interface **without** a
database.

---

## 2. Technology stack

| Layer | Technology |
| --- | --- |
| Backend framework | Django 5.2 (`requirements.txt`) |
| Language | Python 3.12 |
| Data layer | Python dicts/lists + a thread-safe in-memory store (`academy/store.py`) |
| Database | None. `DATABASES = {}`, no models, no migrations |
| Templates | Django Templates (server-side rendering) |
| Frontend | Original HTML/CSS + jQuery / Bootstrap 5 / Swiper / GSAP / WOW bundled in the template |
| Styling | `assets/css/styles.css` (original design system) + `assets/css/demo.css` (integration styles) |
| Fonts | Vazir + IRANSans (local files, Persian) |
| Direction | RTL (`<html lang="fa" dir="rtl">`) |
| Sessions | Django signed-cookie sessions + an in-memory token map |
| Static files | Django `staticfiles` with `assets/` as `STATICFILES_DIRS` |

---

## 3. Architecture

### 3.1 The request lifecycle

```text
Browser (Persian RTL page, jQuery/Bootstrap already loaded)
   │  GET /courses/python-foundations/        or   POST + CSRF token
   ▼
config/urls.py
   │  matches a named route, e.g. name="course"
   ▼
academy/views.py
   │  1. reads the record through academy/store.py
   │  2. validates POSTed data with academy/forms.py
   │  3. mutates memory through store.save() / store.enroll() / ...
   ▼
academy/store.py  ──►  academy/data.py
   │  deep-copies seed data at startup, then everything is runtime memory
   ▼
templates/…  +  assets/ (CSS, JS, images)
   │  Django renders HTML and the Persian number/price filters
   ▼
HTTP response (HTML, 302 redirect after a successful POST, or 404)
```

### 3.2 Layers and responsibilities

| Directory | Responsibility |
| --- | --- |
| `config/settings.py` | Settings: no database, installed apps, middleware, sessions, templates, static files |
| `config/urls.py` | Every public and admin URL; `handler404` |
| `config/wsgi.py` | WSGI entry point |
| `academy/data.py` | Seed content: categories, instructors, courses, packages, posts, site settings, testimonials, FAQs |
| `academy/store.py` | `MemoryStore`: lock, deep copies, validation, referential integrity, enrollment, progress, comment views |
| `academy/forms.py` | All Django Forms (public + admin) and the `MANAGEMENT` table registry |
| `academy/views.py` | All request handlers: public pages, auth, account, enrollment, admin |
| `academy/auth.py` | `DemoUser`, `MemoryIdentity`, `MemoryBackend`, sign in/out, `require_user`, `require_staff` |
| `academy/context.py` | Context processor: site settings, nav categories, one-shot flash message |
| `academy/templatetags/persian.py` | `fa` (Persian digits) and `toman` (price formatting) filters |
| `templates/` | Django templates, inherited from `base.html`, plus `partials/` and `manage/` |
| `assets/` | Original CSS/JS/fonts/images, plus `demo.css`, `demo.js` |
| `tools/build_templates.py` | One-time helper that converted the original HTML into templates; not used at runtime |
| `*.html` (top level) | The 21 original template files, kept as reference |

### 3.3 Why the URLs still end in `.html`

The original template links point to `course-grid.html`, `about-us.html`, etc. The URL
configuration keeps those paths so the original markup keeps working, and maps each one
to a Django view. Dynamic pages use their own clean routes:

- `/courses/<slug>/` — course detail
- `/lessons/<course-slug>/<lesson-id>/` — text lesson
- `/instructors/<slug>/`, `/packages/<slug>/`, `/blog/<slug>/`, `/search/`

Legacy detail files such as `/courses-details.html` do not render a static page; they
redirect to the first published record (or to `?id=<slug>`), so no dead links remain.

### 3.4 No database — what that changes

`config/settings.py` sets `DATABASES = {}` and only `django.contrib.staticfiles` is
installed. There is no `models.py`, no migration and no `createsuperuser`.

Consequences, and they are intentional:

- Seed content is copied from `data.py` into memory when the process starts.
- Comments, accounts, enrollments, contact messages and price edits live only in RAM.
- Stopping or restarting the server (including auto-reload) resets everything.
- Run with `--noreload`, otherwise editing a file wipes the demo state mid-presentation.
- A single process is required; multiple workers would each have their own copy of the data.

---

## 4. Backend in detail

### 4.1 Settings (`config/settings.py`)

The important decisions, line by line:

- `SECRET_KEY` comes from `DJANGO_SECRET_KEY` or a random per-process value.
- `DEBUG` defaults to `1`; `DJANGO_ALLOWED_HOSTS` defaults to loopback names.
- `INSTALLED_APPS = ['django.contrib.staticfiles']` — no `auth`, `admin`, `contenttypes`.
- `DATABASES = {}`.
- `MIDDLEWARE` order: Security → Session → Common → CSRF → **`academy.auth.DemoAuthenticationMiddleware`** → X-Frame-Options.
- `TEMPLATES`: `DIRS = [BASE_DIR / 'templates']`, `APP_DIRS = False`, `builtins = ['academy.templatetags.persian']`, so `|fa` and `|toman` are available in every template without `{% load %}`.
- Static files: `STATIC_URL = '/static/'`, `STATICFILES_DIRS = [BASE_DIR / 'assets']`.
- Sessions: `SESSION_ENGINE = signed_cookies`, cookie name `eduthink_demo`, `HttpOnly`, `SameSite=Lax`, 2-hour age, expires on browser close, `Secure` when `DEBUG=0`.
- `AUTHENTICATION_BACKENDS = ['academy.auth.MemoryBackend']` — a custom backend, because Django's `ModelBackend` needs the ORM.
- `LANGUAGE_CODE = 'fa-ir'`, `TIME_ZONE = 'Asia/Tehran'`.

### 4.2 The data layer (`academy/data.py` + `academy/store.py`)

`data.py` defines plain Python structures:

- `CATEGORIES` — 5 categories, each `{id, title, description}`
- `INSTRUCTORS` — 6 instructors `{id, name, specialty, bio, image}`
- `COURSES` — published courses built by the `course()` helper, with
  `{id, title, category_id, instructor_id, price, original_price, hours, image, level, summary, description, project, lessons, published}`
- `PACKAGES` — bundles with `course_ids`, `price`, `original_price`
- `POSTS` — blog articles
- `CONTENT` — site settings used by the context processor
- `TESTIMONIALS`, `FAQS` — static page content

Every lesson inside a course is `{id, title, minutes, body, exercise}`. The `id` is a
string number (`"1"`, `"2"`, …), which is why lesson URLs look like
`/lessons/python-foundations/1/`.

`MemoryStore` wraps these tables:

```python
store = MemoryStore()

store.all(table)            # deep copy of every row
store.get(table, key)       # deep copy of one row by id, or None
store.save(table, values)   # insert (generates uuid4 id)
store.save(table, values, key)  # update in place, merging fields
store.delete(table, key)    # delete with dependency checks
store.enroll(user, kind, key, expected_price)
store.enrolled(user_id, course_id)
store.complete(user_id, course_id, lesson_id)
store.count_comment_views(table, field, parent_id)
```

The logic behind each piece:

- **Thread safety** — one `RLock` guards every public method, so concurrent requests
  cannot corrupt a list mid-iteration.
- **Deep copies on read** — `all()` and `get()` return `deepcopy`, so a template can
  never mutate the stored record by accident. Writes go through `save()` only.
- **Capacity bound** — an insert fails with a Persian `ValueError` once a table reaches
  1000 rows; the error is shown on the form instead of crashing.
- **Referential integrity** — `_validate_references()` rejects a course whose
  `category_id`/`instructor_id` does not exist, and a package containing an unknown
  course id.
- **Partial updates** — when editing with a key, `current.update(values)` keeps fields
  the form does not contain (for example a lesson `body`), which is why editing a course
  in the admin panel does not erase lesson text.
- **Delete guards** — a category used by a course, an instructor used by a course, a
  course inside a package or tied to an enrollment, and any package with an enrollment
  cannot be deleted. `content` is never deletable.
- **Enrollment** — `enroll()` re-reads the price from memory, compares it with the price
  the browser confirmed (`quoted_price`), refuses unpublished items, re-activates a
  cancelled enrollment, and otherwise stores a `demo` row. Nothing is charged.
- **Progress** — `complete()` appends `"<course_id>:<lesson_id>"` to the enrollment's
  `completed` list, so progress is per user and per lesson, and survives only until restart.

### 4.3 Routing (`config/urls.py`)

| URL | View | What it does |
| --- | --- | --- |
| `/`, `/index.html` | `home` | Homepage variant 1 |
| `/index-2.html` | `home(variant=2)` | AI/data homepage |
| `/index-3.html` | `home(variant=3)` | Business homepage |
| `/course-grid.html` | `catalog(layout='grid')` | Filterable catalog |
| `/course-list.html` | `catalog(layout='list')` | Same data, list card partial |
| `/course-video.html` | `catalog(layout='video')` | Video-style layout with an honest notice that no video files exist |
| `/courses/<slug>/` | `course_detail` | Course page, comments, related courses |
| `/courses-details.html` | `legacy_detail` | Redirects to a real course |
| `/lessons/<course>/<lesson>/` | `lesson` | Text lesson, first lesson free |
| `/instructors.html`, `/instructors/<slug>/` | `instructor_list`, `instructor_detail` | Instructor pages |
| `/pricing-plans.html` | `packages` | Bundle list |
| `/packages/<slug>/` | `package_detail` | Bundle detail |
| `/search/` | `search` | Searches courses and packages |
| `/blog.html`, `/blog-sidebar.html` | `blog` | Article list |
| `/blog/<slug>/` | `article` | Article + comments |
| `/contact-us.html` | `contact` | Validated contact form, memory inbox |
| `/about-us.html`, `/faqs.html`, `/testimonials.html`, `/error-404.html` | `information` | Static info pages; the 404 page returns HTTP 404 |
| `/login.html`, `/register.html`, `/forgot-password.html` | `login`, `register`, `forgot_password` | Demo auth screens |
| `POST /logout/` | `logout` | Revokes the token and flushes the session |
| `POST /newsletter/` | `subscribe` | Adds an email to the demo list |
| `/account/` | `account` | Signed-in user's enrollments |
| `/enroll/<kind>/<slug>/` | `enroll` | Demo enrollment confirmation |
| `/manage/` | `dashboard` | Admin overview |
| `/manage/prices/` | `prices` | Price editor |
| `/manage/comments/` | `comments` | Add/list/delete course comments |
| `/manage/<table>/` | `manage_list` | Generic list with search |
| `/manage/<table>/new/`, `/manage/<table>/<id>/edit/` | `manage_edit` | Create/edit any manageable table |
| `/manage/<table>/<id>/delete/` | `manage_delete` | Delete with dependency checks |

`handler404 = 'academy.views.not_found'` renders the branded Persian 404 template.

### 4.4 Homepage logic (`home`)

```python
featured = courses if variant == 1 else [
    c for c in courses
    if c['category_id'] in (('data',) if variant == 2 else ('business', 'office', 'design'))
]
```

Variant 1 shows every published course; variant 2 filters to the `data` category;
variant 3 filters to `business`, `office` and `design`. All variants pass the same
counts, instructors, latest posts, testimonials and FAQs, so the three visual homepages
are genuinely different views of one data set, not three copies of content.

### 4.5 Catalog, filtering, sorting and pagination (`catalog`)

```python
rows = published_courses()                       # only published===True
if query:    rows = [c for c in rows if normalized(query) in normalized(...)]
if category: rows = [c for c in rows if c['category_id'] == category]
if level:    rows = [c for c in rows if c['level'] == level]
if price in ('free','paid'):
    rows = [c for c in rows if (c['price'] == 0) == (price == 'free')]
```

`normalized()` folds Persian spelling variants before comparing: `ي → ی`, `ك → ک`,
zero-width non-joiner → space, then `casefold()` and `strip()`. That means a search for
"پايتون" (Arabic yeh) still finds "پایتون" (Persian yeh).

Sorting accepts `new` (reverse insertion order), `price`, `price_desc`, `title`.
`Paginator(rows, 6)` produces `page`, and the template renders the page links with the
current filter values appended (`query_string` from `urlencode`), so pagination never
drops the filters.

The same view serves the grid, list and video layouts by switching the card partial and
the column classes in `catalog.html`.

### 4.6 Course detail and comments (`course_detail`)

1. `get_record('courses', identifier, True)` raises `Http404` for unknown or unpublished
   courses.
2. If the visitor is signed in, `store.enrolled(user.id, identifier)` decides whether the
   sidebar button says "ثبت‌نام نمایشی" or "ثبت‌نام نمایشی فعال".
3. A `CommentForm` is bound to `request.POST or None`.
4. On a valid POST, the comment is stored, a flash notice is queued, and the view
   redirects back to the same URL (POST → Redirect → GET). This prevents a refresh from
   posting the same comment twice.
5. On GET, comment view counters are incremented (see section 8).
6. Related courses are the same category, excluding the current one, capped at 3.

### 4.7 Articles (`article`)

Same pattern as courses: the post is fetched by slug, `CommentForm` validates the POST,
the comment is appended to the `comments` table with `post_id`, and the page renders the
article body plus the discussion. A signed-out visitor can still comment; the form only
asks for a display name and the text.

### 4.8 Search (`search`)

`/search/` searches two datasets:

- every published course's title, summary, description, level, instructor and category;
- every available package's title, summary and the titles of the courses inside it.

An available package is one whose entire `course_ids` list is published, so a bundle is
never offered with a hidden course. Results are rendered as the same course/package
cards used elsewhere.

### 4.9 Lessons and progress (`lesson`)

- `lessons/<course>/<lesson>/` looks up the lesson by id inside the course.
- The **first lesson** is a free preview; any other lesson redirects a visitor without an
  enrollment to `/enroll/course/<slug>/`.
- An enrollment for the course counts even if it was bought through a package;
  `store.enrolled()` expands package enrollments to their courses.
- A POST marks the lesson complete and redirects, so the button is safe to refresh.
- The template shows the lesson body, the exercise and which lessons are already done.

### 4.10 Forms and validation (`academy/forms.py`)

All forms extend `StyledForm`, which gives every widget the template's `form-control`
class and sets textarea rows — that is why the forms look native without hand-written
HTML per field.

Public forms:

| Form | Rules |
| --- | --- |
| `LoginForm` | email/username + password |
| `RegisterForm` | email, name 2–80, password ≥10 chars and not all digits, password confirmation |
| `ContactForm` | name 2–80, valid email, subject 3–150, message 10–3000 |
| `NewsletterForm` | valid email |
| `CommentForm` | display name 2–80, message 10–1500 |
| `CourseCommentForm` | comment + a course choice (used by the admin panel) |

Admin forms:

| Form | Notable validation |
| --- | --- |
| `CourseForm` | price limits, `original_price >= price`, lessons parsed from `عنوان، دقیقه، تمرین` (pipe-separated), 1–50 lessons, minutes 1–300, existing image only |
| `PackageForm` | at least one course, price rules |
| `CategoryForm`, `InstructorForm`, `PostForm` | lengths and an image chosen from the existing `assets/images/**` folders |
| `EnrollmentForm`, `ContactStatusForm` | status choices |
| `ContentForm` | site title, hero copy, about, contact email/address |
| `PriceForm` | product chosen as `table:id`, price bounds, `original_price >= price` |

The `image_field(folder)` helper lists real `.webp` files from `assets/images/<folder>`,
so an admin can only pick an image that physically exists; arbitrary paths are impossible.

`MANAGEMENT` is the registry that ties a table name to its label and form:

```python
MANAGEMENT = {
    'courses': ('دوره‌ها', CourseForm), 'packages': ('بسته‌های آموزشی', PackageForm),
    'categories': ('دسته‌بندی‌ها', CategoryForm), 'instructors': ('مدرسان', InstructorForm),
    'enrollments': ('ثبت‌نام‌های نمایشی', EnrollmentForm), 'contacts': ('پیام‌های تماس', ContactStatusForm),
    'content': ('محتوای سایت', ContentForm), 'posts': ('مقالات', PostForm),
}
```

The admin list, edit and delete views are generic and read this registry, so adding a new
manageable table is a matter of adding one entry and one form.

### 4.11 Authentication and permissions (`academy/auth.py`)

Django's `User`, `Permission` and `admin` apps need the ORM, so they are not installed.
The project implements the same ideas directly:

- `DemoUser` — `id, email, name, password (hashed), is_staff, username`, with
  `is_authenticated` and `has_perm()`.
- `MemoryIdentity` — dictionaries of users, tokens and failed attempts. On startup it
  creates the demo administrator: username `admin`, password `123456` (override with
  `EDUTHINK_ADMIN_PASSWORD`; the email comes from `EDUTHINK_ADMIN_EMAIL`).
- `MemoryBackend.authenticate()` — finds the user by email or username, verifies with
  Django's `check_password`, and always hashes a dummy password when the user does not
  exist so response timing does not reveal valid accounts.
- **Rate limiting** — more than 12 failed attempts from one `REMOTE_ADDR` inside a
  5-minute window blocks further attempts, even if the attacker rotates email addresses.
- `sign_in()` — creates a random token, stores `token → (user_id, expiry)` in memory,
  writes only the token into the session cookie, and rotates the CSRF token.
- `sign_out()` — removes the token from the memory map and flushes the session. Because
  the mapping is server-side, logout genuinely revokes access; the cookie alone is useless.
- `DemoAuthenticationMiddleware` — sets `request.user` on every request from the session
  token and marks authenticated/account responses `Cache-Control: no-store`.
- `require_user` — redirects to `/login.html?next=<current path>`.
- `require_staff(permission)` — returns 403 unless the user is staff and holds the
  requested permission (`manage.courses`, `manage.comments`, `manage.prices`, …).

Registration never grants staff rights, and the public forms cannot create administrators.

### 4.12 Template filters (`academy/templatetags/persian.py`)

```python
@register.filter
def fa(value):  # 1234 -> ۱۲۳۴

@register.filter
def toman(value):  # 890000 -> ۸۹۰٬۰۰۰ تومان, 0 -> رایگان
```

They are registered as template `builtins`, so `{{ course.price|toman }}` works in every
template, including partials, with no `{% load %}`.

### 4.13 Context processor (`academy/context.py`)

```python
return {
    'site': store.get('content', 'site'),
    'nav_categories': store.all('categories'),
    'flash_notice': request.session.pop('notice', ''),
}
```

- `site` feeds the footer address/email from the editable content record.
- `nav_categories` feeds the footer category links.
- `flash_notice` turns `views.notice()` into a one-time green alert in `base.html`;
  reading it with `pop()` means the message disappears on the next page load.

---

## 5. The admin panel (`/manage/`)

### 5.1 How it is built

There is no Django admin site. `templates/manage/base.html` extends the public
`base.html` and adds a right-hand Persian sidebar with links from `MANAGEMENT`, plus
"نظرهای دوره‌ها", "قیمت‌ها" and "مشاهده سایت". Every management view is decorated with
`@require_staff(...)`, so permissions are checked on the server, not hidden with CSS.

### 5.2 Signing in

1. Open `/login.html`.
2. Sign in with **admin / 123456** (or the password from `EDUTHINK_ADMIN_PASSWORD`).
3. The header now shows "مدیریت"; open `/manage/`.

A normal registered user gets 403 on management URLs even if they type the URL directly.

### 5.3 Dashboard (`/manage/`)

Counts of courses, packages, demo enrollments and contact messages, the number of
newsletter emails, the last five enrollments, and a permanent warning that all changes
are temporary.

### 5.4 Generic list / create / edit / delete

- `/manage/<table>/` — searchable table (`q` matches title, name, email, subject,
  summary). "افزودن مورد" is hidden for `enrollments`, `contacts` and `content`,
  because those records are created by the site itself or must always exist.
- `/manage/<table>/new/` and `/manage/<table>/<id>/edit/` — one `manage/edit.html`
  template that renders the form from the registry. Validation errors appear inline.
- `/manage/<table>/<id>/delete/` — confirmation page; a dependency error (for example a
  category still used by a course) is displayed instead of deleting.
- Every mutation is POST-only with `{% csrf_token %}`.

Course editing deserves a note: lessons are edited as text lines
`عنوان | دقیقه | تمرین`, and on save the view re-attaches the existing lesson `body`,
so editing the outline does not silently erase lesson content.

### 5.5 Comments screen (`/manage/comments/`)

- Left: a form (`CourseCommentForm`) to add a comment to any course.
- Right: every course comment, newest first, with its author, course link, timestamp and
  a delete button.
- Deleting posts to `/manage/comments/<id>/delete/` and redirects back.
- This screen never changes view counters; counting happens only on public pages.

### 5.6 Prices screen (`/manage/prices/`)

One form chooses a product (`courses:<id>` or `packages:<id>`) and sets the current and
previous price. Saving updates the record in memory, and every public page instantly
shows the new price and discount because all templates read the same store. Validation
keeps `original_price >= price`.

### 5.7 Safe behavior

- All management routes re-check permissions on every request, including direct
  edit/delete URLs.
- Content is escaped by Django's template engine; submitted text is never marked safe.
- Uploaded files are not accepted — only existing template images can be selected.
- Capacity limits (1000 rows per table, 2000 tokens) bound memory use.

---

## 6. Frontend in detail

### 6.1 Template inheritance

```text
templates/base.html          header, navigation, flash alert, <main>, footer, scripts
├── home1/2/3.html           the three homepages
├── catalog.html             filters + grid/list/video layouts + pagination
├── course_detail.html       course info, lessons, comments
├── lesson.html, account.html, enroll.html, auth.html
├── article.html, blog.html, search.html, packages.html, package_detail.html
├── instructors.html, instructor_detail.html, contact.html, information pages
├── partials/                banner, course_card, course_list_card, blog_card,
│                            instructor, faq, testimonials, form
└── manage/                  base (sidebar), dashboard, list, edit, delete, comments, prices
```

`base.html` is the only place with the header/footer markup; every page fills the single
`{% block content %}`. Shared form rendering is one partial:

```django
{{ form.non_field_errors }}{% for field in form %}
  <div class="form-group"><label for="{{ field.id_for_label }}">{{ field.label }}</label>
  {{ field }}{{ field.errors }}</div>
{% endfor %}
```

### 6.2 Styling and RTL

- `styles.css` is the original 26k-line design system: green/yellow palette, cards,
  buttons, forms, responsive rules and RTL overrides.
- `demo.css` holds integration styles: panels, admin sidebar, comment blocks, lesson
  list, and the comment view counter.
- Persian fonts are local (`Vazir`, `IRANSans`); the document is `dir="rtl"` and
  `lang="fa"`, so padding, arrows and form layout are mirrored by the stylesheet.
- All static references use `/static/...`, served from `assets/` by Django.

### 6.3 JavaScript

Scripts load deferred at the end of `base.html`, in dependency order:

1. `libs/global/global.min.js` — jQuery 3.7, Bootstrap 5.3, Swiper 11, GSAP 3.12,
   WOW, Nice Select, Lenis, hover effects, Three.js helpers.
2. `magnific-popup`, `imagesloaded`.
3. `js/slider.js` — testimonial, logo, marquee and video sliders.
4. `js/functions.js` — mobile menu, sticky header, smooth scroll, counters, accordions,
   hover effects, pricing toggles.
5. `js/demo.js` — small integration layer written for Django.

`demo.js` does two things and nothing more:

```js
// mark the current page in the navigation for assistive tech and styling
// disable the submit button once a real POST is in flight (prevents double submit)
```

It deliberately does **not** fake success messages or intercept forms with AJAX. Every
form works with JavaScript disabled, because the server is the source of truth.

### 6.4 How the frontend talks to the backend

| Interaction | Mechanism |
| --- | --- |
| Catalog search/filter/sort | `GET` form to `catalog`, values echoed back into the inputs |
| Pagination | `GET ?q=…&page=N`, filters preserved through `query_string` |
| Login/register/contact/comment/enroll/lesson | Normal `POST` + `{% csrf_token %}`, then a 302 redirect |
| Newsletter | `POST` to `/newsletter/` from the footer |
| Logout | `POST` to `/logout/` (never a GET link) |
| Admin create/edit/delete | `POST` forms with CSRF; list/search use `GET` |

Because the server renders after each action, the success alert, validation errors and
the new counter values are always in the returned HTML — no client-side state to sync.

### 6.5 The three homepages

`home1.html`, `home2.html`, `home3.html` keep their distinct hero and section ordering
but read the same `featured`, `courses`, `instructors`, `posts`, `testimonials` and
`faqs` context. The presentation can show all three as "the same data, three designs".

---

## 7. Feature-by-feature: where each core logic lives

| Feature | Frontend file(s) | Backend logic |
| --- | --- | --- |
| Home variants | `home1/2/3.html`, `partials/*` | `views.home` filters `published_courses()` per variant |
| Catalog filters | `catalog.html` GET form | `views.catalog`: normalize, filter, sort, paginate |
| Search | `search.html`, header search form | `views.search`: courses + available packages |
| Course page | `course_detail.html` | `views.course_detail`, `store.get`, `store.enrolled` |
| Lesson | `lesson.html` | `views.lesson`, first-lesson preview rule, `store.complete` |
| Enrollment | `enroll.html` | `views.enroll` + `store.enroll` (price re-check, no payment) |
| Accounts | `auth.html`, `account.html` | `auth.identity`, `MemoryBackend`, `sign_in/out`, `require_user` |
| Comments | `course_detail.html`, `article.html` | `store` comments tables, `CommentForm` |
| Comment views | eye SVG + `.comment-views` | `store.count_comment_views` on GET |
| Contact | `contact.html` | `ContactForm`, `store.save('contacts', …)` |
| Newsletter | footer form in `base.html` | `views.subscribe`, duplicate check |
| Admin CRUD | `manage/*.html` | `views.dashboard/manage_*`, `MANAGEMENT`, `store` guards |
| Prices | `manage/prices.html` | `PriceForm`, `views.prices` |
| Permissions | sidebar links | `has_perm` + `require_staff` on every view |
| Formatting | all templates | `fa` / `toman` filters |

---

## 8. Comments and the view counter

### 8.1 Storage

Comments are two lists in `MemoryStore`:

- `course_comments` — `{id, name, message, course_id, views, created}`
- `comments` — `{id, name, message, post_id, views}`

`id` is a generated `uuid4` hex string, `created` is a local ISO timestamp, `views`
starts at `0` on creation (public form or admin panel).

### 8.2 Display

- Course page: `.demo-panel#course-comments` lists the course's comments and the form.
- Article page: the "دیدگاه‌های نمایشی" section lists the post's comments and the form.
- Admin panel: `/manage/comments/` lists every course comment newest-first.

Public text is rendered with `{{ comment.message|linebreaks }}`, which escapes HTML
first and then converts newlines to paragraphs — a comment cannot inject markup.

### 8.3 The view counter logic

Each comment ends with an eye icon and its view count:

```django
<span class="comment-views" title="تعداد بازدید این نظر">
  <svg class="comment-view-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false">
    <path d="M2.062 12.348a1 1 0 0 1 0-.696 10.75 10.75 0 0 1 19.876 0 1 1 0 0 1 0 .696 10.75 10.75 0 0 1-19.876 0"/>
    <circle cx="12" cy="12" r="3"/>
  </svg>
  {{ comment.views|default:0|fa }}
  <span class="visually-hidden">بازدید</span>
</span>
```

The increment is server-side, in `MemoryStore`:

```python
def count_comment_views(self, table, field, parent_id):
    """Add one view to every comment rendered on one public page."""
    with self.lock:
        for row in self.tables[table]:
            if row[field] == parent_id:
                row['views'] = row.get('views', 0) + 1
```

and it is called only on a **GET** of the public page:

```python
# course_detail
if request.method == 'GET':
    store.count_comment_views('course_comments', 'course_id', identifier)
comments = [c for c in store.all('course_comments') if c['course_id'] == identifier]

# article
if request.method == 'GET':
    store.count_comment_views('comments', 'post_id', identifier)
```

Why this shape:

- **GET only** — a successful comment POST redirects, and that redirect would otherwise
  add a second view for the person who just wrote the comment. Restricting to GET means
  "the comment list was actually shown".
- **Per comment, per page view** — opening a course page adds 1 to every comment shown
  on that page, because the whole list is rendered in that one response.
- **Locked loop** — the increment runs under the same `RLock` as writes, so two
  simultaneous visitors cannot lose a count.
- **Admin excluded** — `/manage/comments/` displays comments but never calls
  `count_comment_views`, so management browsing does not inflate public numbers.
- **Persian digits** — `|fa` renders `۳` instead of `3`; `|default:0` covers any record
  created before the field existed.

Verified behavior with Django's test client: a new comment starts at `0`, the first page
load reads `1`, the second reads `2`, an article comment goes `0 → 1`, and an
admin-created comment stays at `0` until a public visitor opens the course.

Known semantics (state them honestly in the presentation):

- It counts **page views of the comment section**, not unique people; refreshing the page
  increments again.
- It resets to zero when the server restarts, like every other runtime record.
- It is disabled for a page whose comment list is empty (nothing to increment).

If unique visitors are wanted later, guard the call with a session marker instead of
calling it on every GET:

```python
seen = request.session.setdefault('seen_comment_pages', [])
key = 'course:' + identifier
if key not in seen:
    store.count_comment_views('course_comments', 'course_id', identifier)
    seen.append(key)
```

### 8.4 Comment moderation

Comments appear immediately; there is no approval queue. The admin panel can add a
comment on a user's behalf and delete any comment. That is the whole moderation model.

---

## 9. Running the site

From the parent folder:

```bash
cd persian
./.venv/Scripts/python.exe manage.py runserver 127.0.0.1:8000 --noreload
```

Open <http://127.0.0.1:8000/>. On macOS/Linux use `./.venv/bin/python`.

First-time setup only:

```bash
python -m venv .venv
./.venv/Scripts/python.exe -m pip install -r requirements.txt
```

Never run `migrate`, `makemigrations` or `createsuperuser` — there is no database.
Keep `--noreload`; a reload restarts the process and clears all demo state.

Optional environment variables:

| Variable | Effect |
| --- | --- |
| `EDUTHINK_ADMIN_PASSWORD` | Admin password (default `123456`) |
| `EDUTHINK_ADMIN_EMAIL` | Admin email (default `admin@eduthink.test`) |
| `DJANGO_SECRET_KEY` | Stable signing secret; random per process otherwise |
| `DJANGO_DEBUG` | `1` local; `0` enables secure cookies (requires HTTPS) |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated hosts; defaults to loopback |

---

## 10. Presentation script (what to say, page by page)

Open the site on the host and follow this order. Each step names the URL, what to click,
and the logic to explain.

**1. Homepage — `/`**
Say: "This is the first of three homepage designs. All three are rendered by one Django
view; the only difference is which category is featured. The course cards, instructor
list and article teasers come from Python lists in `data.py`, not from hardcoded HTML."

**2. Second and third homepages — `/index-2.html`, `/index-3.html`**
Say: "Same data, different visual variant: variant 2 filters the data/AI category, variant
3 filters business, office and design."

**3. Catalog — `/course-grid.html`**
Say: "This page is fully server-rendered. The filter form is a GET form; the view
normalizes Persian spelling (Arabic yeh and kaf, half-space), filters by category, level
and price, sorts, and paginates six per page. Pagination keeps the filters because the
query string is rebuilt with `urlencode`."

Type "پايتون" with an Arabic yeh to show the normalization, then switch to
`/course-list.html` and `/course-video.html` to show the layout switch.

**4. Course page — click a course (e.g. `/courses/python-foundations/`)**
Say: "The slug identifies the course. Unknown or unpublished slugs return 404. The
sidebar shows the price through the `toman` filter, the instructor comes from the
instructor table by id, and the lesson list comes from the course record. If the visitor
is enrolled, the button label changes."

**5. Lesson — open the first lesson**
Say: "The first lesson is a free preview. Any other lesson requires a demo enrollment;
the view checks `store.enrolled()`, which also counts package purchases. Completing a
lesson appends `course:lesson` to the enrollment's completed list."

**6. Comments and the view counter (still on the course page)**
Say: "Any visitor can leave a comment. On a valid POST the comment is stored, a one-time
flash message is queued, and the view redirects, so refreshing cannot double-post. Each
comment ends with an eye icon: the count is the number of times this comment section has
been rendered. The increment happens only on GET, under the store's lock, so the author's
own redirect and the admin panel never inflate it."

Add a comment, show the flash alert, reload the page and point at the count going up.

**7. Article — `/blog.html` then an article**
Say: "The same comment logic is reused for articles, with its own table and its own
counter."

**8. Enrollment — click "ثبت‌نام نمایشی"**
Say: "This is a payment simulation. The form posts the price the browser saw; the server
re-reads the price from memory and refuses if it changed, which prevents a stale price
from being accepted. No money moves and no invoice exists."

**9. Account — `/account/`**
Say: "After signing in, this page lists only this user's enrollments. A package
enrollment expands into its courses. Everything is held in the memory of this process."

**10. Registration and login — `/register.html`, `/login.html`**
Say: "Accounts are plain Python objects, not Django ORM users. Passwords are hashed with
Django's hasher, login issues a random token stored server-side, and the session cookie
carries only that token. Failed logins are rate-limited per IP: more than 12 in five
minutes blocks the address. Logout revokes the token."

**11. Contact and newsletter**
Say: "Both are validated Django forms. Messages and emails are kept in memory and shown
in the admin panel; nothing is emailed."

**12. Admin — `/login.html` with admin / 123456, then `/manage/`**
Say: "There is no Django admin. This is a custom RTL panel. Every view is protected by a
server-side permission check, so typing the URL as a normal user returns 403."

**13. Admin comments — `/manage/comments/`**
Say: "An administrator can add a comment for any course or delete one. The comment
appears immediately on the public page. Note that the admin screen does not affect view
counters."

**14. Admin prices — `/manage/prices/`**
Say: "Change a course price here and open the catalog: the card, the detail page and the
price form all read the same store, so they update together. The form refuses a previous
price lower than the current one."

**15. Admin courses — `/manage/courses/`, then edit one**
Say: "Lessons are edited as one line per lesson: title, minutes, exercise. On save, the
view keeps the existing lesson bodies, so editing the outline does not erase content.
Deleting a category still used by a course is refused by the store."

**16. Closing — `/about-us.html`, `/faqs.html`, `/testimonials.html`, `/error-404.html`**
Say: "These are server-rendered info pages; the 404 route returns a real HTTP 404. To
close: the frontend is the original RTL template, the backend is Django without a
database, and all state intentionally resets when the process restarts."

---

## 11. Security and correctness measures

- Every state-changing request is POST and carries `{% csrf_token %}`.
- Output is escaped by Django; only `linebreaks` is applied to user text, never `safe`.
- Permissions are enforced per view, per table, including direct edit/delete URLs.
- Login is rate-limited per client address; a dummy password hash equalizes timing.
- Post-login redirects are checked with `url_has_allowed_host_and_scheme`.
- Enrollment re-validates availability and price on POST.
- Store writes are validated for referential integrity and bounded in size.
- Reads deep-copy records, so templates cannot mutate stored data.
- `Cache-Control: no-store` on authenticated, account, enroll and management responses.
- Session and CSRF cookies are `Secure` when `DEBUG=0`.

---

## 12. Known limitations (state these clearly)

- Not production-ready: single process, in-memory data, no persistence, no backups.
- Restarting the server resets accounts, comments, enrollments, messages and price edits.
- No real payment, no email delivery, no newsletter sending, no certificate.
- No complete lesson videos; the video catalog is a layout with text lessons.
- Comments are unmoderated and have no spam protection beyond length limits.
- View counts are page views of the comment section, not unique people.
- The admin panel is a demonstration CRUD interface, not a hardened back office.
- Template assets keep their original license; the imagery comes from the bought template.

---

## 13. Verification performed

- `python manage.py check` → "System check identified no issues".
- Homepage, catalog, course detail, article, contact and admin comments pages render
  with HTTP 200; the 404 route returns HTTP 404.
- Comment creation, comment listing and the view counter were exercised with Django's
  test client: `0 → 1 → 2` for a course, `0 → 1` for an article, `0` and unchanged for an
  admin-created comment, with the eye icon and Persian count present in the HTML.
- The one-time flash alert was exercised on the contact form (shown on the redirect
  target, gone on the next request).

These checks cover the rendering and the changed logic; they are not a full end-to-end
browser test of every interaction.

---

## 14. Where to change what

| Goal | File |
| --- | --- |
| Add or edit seed courses, instructors, packages, posts | `academy/data.py` |
| Change store rules, limits, enrollment, progress, counters | `academy/store.py` |
| Add a page or change routing | `config/urls.py` + `academy/views.py` |
| Add a field or validation rule | `academy/forms.py` |
| Add a manageable admin table | `academy/forms.py` (`MANAGEMENT`) — list/edit views pick it up |
| Change permissions | `academy/auth.py` (`DemoUser.has_perm`) |
| Site name, footer address, hero copy | admin → `/manage/content/…` or `data.CONTENT` |
| Integration styling | `assets/css/demo.css` |
| Frontend enhancement behavior | `assets/js/demo.js` |
| Page markup | `templates/*.html`, `templates/partials/*`, `templates/manage/*` |
| Persian number/price formatting | `academy/templatetags/persian.py` |

Do not re-run `tools/build_templates.py` after manual template edits — it regenerates
templates from the original HTML and would overwrite them.
