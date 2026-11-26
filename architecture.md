# EduThink Persian — Architecture and Phase 1 inspection

Status: **reported rendering error fixed on request; broader implementation paused pending approval**.

Inspection date: 2026-11-03.

## Scope and current state

The goal is to adapt the supplied Persian RTL educational template to Django server-side rendering, preserving its visual identity and using Python data without any database.

The complete brief received during work explicitly says: “Start with Phase 1 only. Inspect the Persian folder, report your findings, and wait for my approval before modifying files.” An initial Django scaffold had already been added before that instruction was available. Implementation stopped when the complete brief was read. The owner separately authorized these documentation files.

The following remain unchanged:

- The sibling `orginal/` directory.
- All 21 original HTML files at this directory's top level.
- The original CSS, JavaScript, images, fonts and bundled libraries. Two new integration assets were added alongside them.

All additions are inside `persian/`. This is the application root; neither documentation nor application files were placed in its parent directory.

The scaffold is **unfinished and not an accepted implementation of Phases 2–6**. The owner subsequently requested a targeted repair of the rendering error; that repair is complete and public-page rendering checks pass. Complete feature and workflow acceptance remains outstanding.

## Phase 1: original template inventory

Before additions, `persian/` contained 230 files, approximately 18.5 MB:

- 21 HTML pages, all with `lang="fa"` and `dir="rtl"`.
- 19 CSS files and 9 JavaScript files.
- 152 images: 67 WebP, 55 SVG, 24 PNG and 6 JPEG.
- 29 font files across TTF, OTF, WOFF, WOFF2 and EOT formats, including icon fonts.
- No Python files, JSON data files, PHP handlers, Django configuration, package manifest, models or migrations.

### Page map

| Original page | Purpose and reuse assessment |
| --- | --- |
| `index.html` | General education homepage; primary design reference, hero, featured courses, categories, instructors and testimonials. |
| `index-2.html` | AI/machine-learning homepage variation with a separate hero and promotional sections. |
| `index-3.html` | Business/management homepage variation with course, testimonial and article sections. |
| `about-us.html` | About, learning benefits, instructor/company information and promotional content. |
| `course-grid.html` | Course grid, filter sidebar, search/sort controls and pagination. All currently static in the original. |
| `course-list.html` | Alternative list layout for the same type of catalog. |
| `course-video.html` | Course catalog with video-style thumbnails and placeholder play links; **not a lesson player**. |
| `courses-details.html` | One hardcoded course detail layout with price, features and instructor blocks. Suitable for a slug-based course template. |
| `instructors.html` | Instructor cards and profiles listing. |
| `instructors-details.html` | One hardcoded instructor profile and related courses. |
| `pricing-plans.html` | Static monthly/yearly pricing cards; can supply styles for educational package cards. It is not an existing package-management page. |
| `login.html` | Split image/form login screen; no functioning authentication. |
| `register.html` | Registration screen; no account creation backend. |
| `forgot-password.html` | New/confirm-password mockup without reset-token verification or email delivery. |
| `contact-us.html` | Contact form and embedded map. Existing PHP target is absent. |
| `blog.html` | Static article grid. |
| `blog-sidebar.html` | Article listing with sidebar and search mockup. |
| `blog-details.html` | One article and comment-form layout. |
| `faqs.html` | Accordion-based frequently asked questions. |
| `testimonials.html` | Testimonials and video-style presentation sections. |
| `error-404.html` | Branded error-page design; requires a Django handler returning HTTP 404. |

### Navigation and layout

The main navigation groups home variations, courses, instructors, blog and general pages. Most pages repeat the header, footer and newsletter form. Authentication screens use a split layout. Responsive navigation includes dropdowns, mobile back buttons, a collapsible menu and a sticky header.

Course cards link to one shared static detail file; instructor and article links have the same limitation. Dynamic identity, filtering, search and pagination must come from Django rather than the existing hardcoded counts.

### CSS and JavaScript dependencies

Versions below were read from the supplied files, not inferred from current online releases.

| Dependency | Existing role |
| --- | --- |
| `assets/css/styles.css` | Main design system and Bootstrap-style layout/utilities; about 545 KB and 26,042 lines. Green/yellow palette, cards, buttons, forms, responsive rules and RTL overrides. |
| Vazir and IRANSans | Locally supplied Persian typefaces referenced by the main stylesheet. |
| `assets/libs/global/global.min.js` | Approximately 1.03 MB combined script. Contains jQuery 3.7.1, Bootstrap 5.3.3, Nice Select 1.0, Lenis 1.2.3, Swiper 11.2.1, GSAP 3.12.2, Three.js, hover effects and WOW 1.1.2. |
| `assets/js/functions.js` | Mobile menus, sticky header, smooth scrolling, cursor effects, image hover, likes, filters, counters, accordions/tooltips and pricing toggles. |
| `assets/js/slider.js` | Testimonial, logo, marquee, authentication and video slider initialization. |
| `assets/js/contact.js` | jQuery AJAX contact/newsletter handlers targeting missing PHP files. These must be replaced or adapted for Django. |
| Magnific Popup 1.1.0 | Image/video popups. |
| ImagesLoaded and Isotope | Image-aware masonry/filter behavior. |
| Particles | Decorative background effect assets. |
| Lucide, Font Awesome Free 6.7.2 and Flaticon UIcons | Existing icon systems; some referenced font variants are missing. |

The template is not purely vanilla JavaScript: it already relies on jQuery and bundled plugins. Reusing those existing dependencies is consistent with preserving the frontend. No additional frontend framework is needed.

### Administration findings

**No administration panel or dashboard exists in the original Persian template.** Inspection found no admin/dashboard HTML files, associated navigation or backend routes. The template also has no student account dashboard, order-management page or working lesson player.

Reusable material consists of the existing colors, fonts, spacing, cards, forms, table styles and responsive grid. A new Persian RTL management interface will therefore be needed; it must not be described as an adapted pre-existing dashboard.

### Confirmed defects and content gaps

1. `blog-sidebar.html` links to missing `blog-details-sidebar.html`.
2. Newsletter forms across 18 pages target missing `assets/script/mailchamp.php`. The `assets/script/` directory does not exist.
3. Contact submission targets missing `assets/script/contact.php`, including a hardcoded AJAX URL.
4. Several contact, account, search and comment inputs lack `name` attributes. Account forms also have placeholder actions and non-submit buttons.
5. On the contact page, `contact.js` attaches its contact handler to **all forms**, potentially also intercepting the newsletter form.
6. The main stylesheet references missing `loading.svg`, `quote-white.svg`, `separator.png` and `separator-black.png`.
7. Icon CSS references absent Lucide fallback formats, several Flaticon variants and Font Awesome compatibility files. Lucide WOFF2 and the regular rounded/straight Flaticon fonts do exist; missing fallbacks should not all be treated as equivalent to a missing primary font.
8. There are 248 `javascript:` anchor references and 15 `href="#"` references. Some are legitimate menu controls; others are inert navigation, social links or actions. They require review by purpose, not blanket deletion.
9. No missing fragment targets were found in the inspected ordinary anchor links. Bootstrap data-target behavior and runtime interactions were not comprehensively browser-tested.
10. Course and article descriptions repeat. Some duplicate course headings are intentional normal/hover card markup, which should be retained as one reusable component.
11. Persian Lorem Ipsum explanation text remains in the source. A marketing description repeats 17 times; the long placeholder paragraph repeats 14 times.
12. Instructor names/specialties do not consistently match across listing and detail pages. The blog detail headline discusses learning while its body discusses nutrition.
13. Prices and statistics are inconsistent, including tiny template amounts and a course-detail price of 57,220,000 tomans. These require coherent fictional demo data.
14. Account-provider buttons link to provider homepages; there is no OAuth integration.
15. The contact map points to an unrelated overseas venue. No lesson video files are supplied; video play links do not establish an educational video service.

### Duplicate and potentially unused assets

- `assets/images/banner/bg1.webp` and `assets/images/hero-banner/bg1.webp` are byte-identical.
- Fourteen files under `assets/fonts/` are not directly referenced in the original HTML/CSS/JS; the two directly referenced Persian font files are `Vazir.ttf` and `IRANSans.ttf`.
- Tree-effect textures 2–5 are not directly referenced; textures 1 and 6 are referenced.
- CSS aggregators import other icon stylesheets, so an asset without a direct HTML reference is not automatically unused.
- No assets were deleted. Final cleanup requires a runtime coverage check after integration.

## Intended no-database architecture

The architecture below describes the target, with the provisional scaffold differences noted afterward.

```text
Browser: original Persian HTML/CSS/JS and libraries
    -> named Django URL
    -> focused view + Django Form validation
    -> Python lists/dictionaries in a single-process memory store
    -> Django templates and shared includes
    -> Persian RTL response
```

### Responsibility boundaries

| Area | Intended responsibility |
| --- | --- |
| `config/` | Settings, root routing, WSGI entry point; no database configuration or ORM apps. |
| `core/` | Home variations, about/FAQ/testimonial pages, shared context and helpers. |
| `courses/` | Catalog queries, categories, course/package detail pages, enrollment and lessons. |
| `dashboard/` | Permission-protected temporary management operations and overview. |
| `contact/` | Contact forms, validation and temporary inbox. |
| `data/` | Readable Python seed content; dictionaries and lists, not a database. |
| `templates/` | Template inheritance; shared navbar/footer, cards and form fields. |
| `assets/` | Existing local images, fonts, CSS and JS. Django exposes these through static-file handling without requiring a physical rename. |

### Content contract

After approval, implement at least ten realistic educational products with unique slugs, categories, distinct descriptions/images, instructors, duration, lessons, features, learning outcomes, featured/popular flags and fictional rating/review counts. Prices should follow the full brief's 1,000,000–5,000,000-toman range and remain consistent everywhere. A bundle explicitly identifies its included courses and original/discounted price.

The current draft has eight courses plus three bundles. Several prices are below the newly supplied range, and explicit learning-outcome/rating/popularity fields are incomplete. Those are outstanding requirements, not completed features.

Reuse suitable local template images first. Any additional image acquisition must record its license/attribution and save optimized files locally. Existing purchased/template assets retain their original license restrictions; their presence does not establish a free redistribution license.

### Temporary state and lifecycle

- Seed dictionaries/lists are copied into process memory at startup.
- Management operations edit that memory only. They never execute or overwrite Python source, write JSON, or invoke an ORM.
- Use a lock and validation to protect dependent edits and referential consistency.
- Accounts, authentication tokens, enrollments, progress, messages, subscriptions and comments disappear on restart.
- Auto-reloading during development also restarts the process. A single process with `--noreload` is preferred for demonstrations.
- Multiple workers would have separate, divergent state and are not a supported demonstration configuration.
- Enrollment is explicitly a no-payment simulation. A displayed price is not a charge, sale or payment confirmation.

### Authentication and authorization

Django's normal user, permission and admin applications depend on ORM models. They must not be installed under this project's constraints. Use a custom interface and plain Python demo users, Django password hashing/credential checking, server-side role checks and CSRF protection instead.

The provisional scaffold uses a custom authentication backend and middleware. Django signs the session cookie, which contains an opaque random token; a revocable token-to-user mapping remains in memory. Logout revokes the token, and restarting clears all token mappings. No password or account profile needs to be stored in a cookie.

Django documents [custom authentication backends](https://docs.djangoproject.com/en/5.2/topics/auth/customizing/) and [signed-cookie sessions](https://docs.djangoproject.com/en/5.2/topics/http/sessions/#using-cookie-based-sessions). Signed cookies are readable by the browser and are not encryption; the in-memory lookup also provides revocation absent from a cookie-only identity design.

Admin credentials must come from environment variables. Public signup must never grant staff rights. All mutations require POST plus CSRF, with authorization checked on the server. A regular demo user may see only their own enrollments and progress. This remains a local demonstration, not a production identity system.

### Validation and security boundaries

- Bound field lengths, price values, lesson counts and memory-record counts.
- Validate image choices against existing local files; do not accept arbitrary paths or executable content.
- Escape submitted text in templates; do not mark user-authored descriptions as trusted HTML.
- Restrict post-login redirects to the same host.
- Protect every management route, including direct edit/delete URLs.
- Prevent deleting categories, instructors or products while dependent records exist.
- Re-check product availability and price on enrollment confirmation.
- Keep secrets outside source control and restrict local hosts by default.
- Contact, newsletter and comment forms make no external deliveries.

## Provisional additions already present

```text
persian/
  architecture.md               this inspection and architecture record
  readme.md                     status, explanation and local run instructions
  manage.py
  requirements.txt              Django 5.2 series
  .gitignore
  config/                       settings.py, urls.py, wsgi.py
  academy/                      provisional combined application modules
    auth.py                     plain Python users, password checks and memory tokens
    data.py                     seed courses, packages, instructors and articles
    store.py                    locked in-memory collections
    forms.py                    Django Forms and management form definitions
    views.py                    public and management view draft
    context.py                  shared context
    templatetags/persian.py      Persian digits and toman formatting
  templates/                    35 generated/adapted templates
    partials/                   cards, banners, FAQ and forms
    manage/                     dashboard, lists, editing and price screens
  tools/build_templates.py      one-time HTML adaptation helper
  assets/css/demo.css           added integration styles
  assets/js/demo.js             added progressive enhancement
  *.html                        the 21 unchanged original template files
  assets/...                    original supplied assets
```

`academy/` currently combines responsibilities that the complete brief asks to separate. Navbar/footer are also still embedded in the draft base template rather than dedicated includes. Static references in the generated templates need a final pass to use Django's static tag consistently. These architectural gaps await approval and implementation.

The regeneration helper uses Beautiful Soup, which is available in the development interpreter but is not a runtime dependency. Running it rewrites generated templates; do not use it casually after manual template edits.

## Verification recorded before the pause

- A local `.venv/` was created and Django 5.2.18 installed.
- `manage.py check` passed with no issues.
- Initial Django test-client rendering confirmed several information/account pages return HTTP 200 and anonymous management access redirects to login.
- Course-card rendering initially failed because the HTML conversion serialized a Django comparison operator as `&gt;`. This was subsequently repaired on the owner's request, as recorded below.
- Full CRUD, permissions, CSRF, browser interaction, image relevance and restart behavior have **not** been validated end to end.
- No Django development server was left running by this work. No database or migration was created or run.

Passing Django's configuration check does not establish that the application works. The later targeted repair includes actual template compilation and public response checks; comprehensive workflow validation remains outstanding.

### Subsequent authorized local run — 2026-11-03

The owner subsequently requested running the app and reporting the commands. The existing environment was reused, `manage.py check` passed again, and `manage.py runserver 127.0.0.1:8000 --noreload` started a local server. A live request to `/` returned HTTP 500 with the same `&gt;` template parsing error. The process accepted connections and was left running in the task's background terminal. No application source was modified; implementation remains paused.

### Authorized rendering repair — 2026-11-03

The owner then explicitly requested fixing the localhost error. The comparison operator was repaired in `templates/partials/course_card.html` and `templates/partials/course_list_card.html`. `tools/build_templates.py` now decodes entities only inside Django `{% ... %}` and `{{ ... }}` expressions during serialization cleanup, preventing this error from returning while retaining ordinary HTML escaping. The generator was not rerun over the existing template set.

Validation: all 35 templates compile, 41 public-page rendering checks pass, and two missing-page checks return HTTP 404. After restarting the server, live homepage, grid catalog, list catalog and course detail requests all return HTTP 200. The local server remains running with `--noreload`. This targeted fix does not imply completion of the remaining project phases or browser interaction testing.

## Approval and remaining phases

1. **Phase 1 — inspection:** findings recorded above; awaiting owner approval.
2. **Phase 2 — Django setup:** review and correct the provisional setup and app boundaries.
3. **Phase 3 — integration:** template serialization has been repaired; extract shared includes, preserve all three visual variants and their interactions, and repair routing/assets.
4. **Phase 4 — content:** meet the complete product schema, image requirements and price range.
5. **Phase 5 — features:** complete price-range filtering and popularity sorting, public workflows, contact validation and all management operations.
6. **Phase 6 — testing:** verify every page/link/static asset; exercise valid and invalid forms, permissions, ownership, cancellations, stale-price confirmation, 404 responses and restart reset. Confirm no database files/models/migrations appear.

At each approved phase, update this file and `readme.md` with changes, affected files, test instructions and remaining limitations. Do not resume implementation until approval is received.
