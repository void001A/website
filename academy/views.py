from datetime import datetime
from urllib.parse import urlencode

from django.contrib.auth import authenticate
from django.core.paginator import Paginator
from django.http import Http404, HttpResponseForbidden
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_http_methods, require_POST

from . import data
from .auth import identity, require_staff, require_user, sign_in, sign_out
from .forms import (CommentForm, ContactForm, CourseCommentForm, LoginForm, MANAGEMENT,
                    NewsletterForm, PriceForm, RegisterForm)
from .store import store


def notice(request, text):
    request.session['notice'] = text


def normalized(text):
    return str(text).translate(str.maketrans({'ي': 'ی', 'ك': 'ک', '\u200c': ' '})).casefold().strip()


def course_info(row):
    return {**row, 'category': store.get('categories', row['category_id']),
            'instructor': store.get('instructors', row['instructor_id'])}


def published_courses():
    return [course_info(r) for r in store.all('courses') if r['published']]


def available_packages():
    public_ids = {c['id'] for c in published_courses()}
    return [p for p in store.all('packages') if set(p['course_ids']) <= public_ids]


def get_record(table, identifier, public=False):
    row = store.get(table, identifier)
    if not row or (public and table == 'courses' and not row['published']):
        raise Http404
    return row


def home(request, variant=1):
    courses = published_courses()
    featured = courses if variant == 1 else [c for c in courses if c['category_id'] in (('data',) if variant == 2 else ('business', 'office', 'design'))]
    return render(request, f'home{variant}.html', {'featured': featured[:6], 'courses': courses, 'instructors': store.all('instructors'), 'posts': store.all('posts')[:3], 'testimonials': data.TESTIMONIALS, 'faqs': data.FAQS, 'course_count': len(courses), 'instructor_count': len(store.all('instructors')), 'page_title': 'یادگیری با تمرین'})


def catalog(request, layout='grid'):
    rows = published_courses()
    query = request.GET.get('q', '').strip()[:150]
    category = request.GET.get('category', '')[:100]
    level = request.GET.get('level', '')[:30]
    price = request.GET.get('price', '')
    sort = request.GET.get('sort', 'new')
    if query:
        rows = [c for c in rows if normalized(query) in normalized(' '.join([c['title'], c['summary'], c['instructor']['name']]))]
    if category:
        rows = [c for c in rows if c['category_id'] == category]
    if level:
        rows = [c for c in rows if c['level'] == level]
    if price in ('free', 'paid'):
        rows = [c for c in rows if (c['price'] == 0) == (price == 'free')]
    if sort in ('price', 'price_desc', 'title'):
        rows.sort(key=lambda c: c['title'] if sort == 'title' else c['price'], reverse=sort == 'price_desc')
    elif sort == 'new':
        rows.reverse()
    page = Paginator(rows, 6).get_page(request.GET.get('page'))
    query_values = {'q': query, 'category': category, 'level': level, 'price': price, 'sort': sort}
    return render(request, 'catalog.html', {'page_title': 'دوره‌های ویدئویی؛ پیش‌نمایش متنی' if layout == 'video' else 'همه دوره‌ها', 'page': page, 'layout': layout, **query_values, 'query_string': urlencode(query_values), 'levels': ['مقدماتی', 'متوسط', 'پیشرفته']})


@require_http_methods(['GET', 'POST'])
def course_detail(request, identifier):
    course = course_info(get_record('courses', identifier, True))
    enrollment = store.enrolled(request.user.id, identifier) if request.user.is_authenticated else None
    form = CommentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            store.save('course_comments', {**form.cleaned_data, 'course_id': identifier, 'views': 0,
                                           'created': datetime.now().isoformat(timespec='minutes')})
            notice(request, 'نظر شما درباره این دوره ثبت شد.')
            return redirect('course', identifier=identifier)
        except ValueError as error:
            form.add_error(None, str(error))
    if request.method == 'GET':
        store.count_comment_views('course_comments', 'course_id', identifier)
    comments = [c for c in store.all('course_comments') if c['course_id'] == identifier]
    return render(request, 'course_detail.html', {'page_title': course['title'], 'course': course, 'enrollment': enrollment,
        'form': form, 'comments': comments,
        'related': [c for c in published_courses() if c['category_id'] == course['category_id'] and c['id'] != identifier][:3]})


def search(request):
    query = request.GET.get('q', '').strip()[:150]
    needle = normalized(query)
    courses = published_courses()
    matches_courses = matches_packages = []
    if needle:
        matches_courses = [c for c in courses if needle in normalized(' '.join([
            c['title'], c['summary'], c['description'], c['level'],
            c['instructor']['name'] if c['instructor'] else '',
            c['category']['title'] if c['category'] else '']))]
        titles = {c['id']: c['title'] for c in courses}
        matches_packages = [p for p in available_packages() if needle in normalized(' '.join([
            p['title'], p['summary'], ' '.join(titles.get(key, '') for key in p['course_ids'])]))]
    return render(request, 'search.html', {'page_title': 'جستجو', 'q': query, 'courses': matches_courses,
                                           'packages': matches_packages, 'course_count': len(courses)})


def instructor_list(request):
    return render(request, 'instructors.html', {'page_title': 'مدرسان نمونه', 'instructors': store.all('instructors')})


def instructor_detail(request, identifier):
    instructor = get_record('instructors', identifier)
    return render(request, 'instructor_detail.html', {'page_title': instructor['name'], 'instructor': instructor, 'courses': [c for c in published_courses() if c['instructor_id'] == identifier]})


def packages(request):
    return render(request, 'packages.html', {'page_title': 'بسته‌های آموزشی', 'packages': available_packages(), 'faqs': data.FAQS})


def package_detail(request, identifier):
    package = get_record('packages', identifier)
    if identifier not in {p['id'] for p in available_packages()}:
        raise Http404
    return render(request, 'package_detail.html', {'page_title': package['title'], 'package': package, 'courses': [course_info(get_record('courses', key, True)) for key in package['course_ids']]})


def blog(request, sidebar=False):
    query = request.GET.get('q', '').strip()[:150]
    posts = [p for p in store.all('posts') if normalized(query) in normalized(p['title'] + ' ' + p['summary'])]
    return render(request, 'blog.html', {'page_title': 'یادداشت‌های یادگیری', 'posts': posts, 'q': query, 'sidebar': sidebar})


@require_http_methods(['GET', 'POST'])
def article(request, identifier):
    post = get_record('posts', identifier)
    form = CommentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            store.save('comments', {**form.cleaned_data, 'post_id': identifier, 'views': 0})
            notice(request, 'دیدگاه فقط در حافظه نسخه نمایشی ثبت شد.')
            return redirect('article', identifier=identifier)
        except ValueError as error:
            form.add_error(None, str(error))
    if request.method == 'GET':
        store.count_comment_views('comments', 'post_id', identifier)
    return render(request, 'article.html', {'page_title': post['title'], 'post': post, 'form': form, 'comments': [c for c in store.all('comments') if c['post_id'] == identifier]})


def information(request, page):
    titles = {'about-us': 'درباره ما', 'faqs': 'پرسش‌های متداول', 'testimonials': 'تجربه‌های نمونه یادگیری', 'error-404': 'صفحه پیدا نشد'}
    return render(request, page + '.html', {'page_title': titles[page], 'faqs': data.FAQS, 'testimonials': data.TESTIMONIALS}, status=404 if page == 'error-404' else 200)


@require_http_methods(['GET', 'POST'])
def contact(request):
    form = ContactForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            store.save('contacts', {**form.cleaned_data, 'status': 'new', 'created': datetime.now().isoformat(timespec='minutes')})
            notice(request, 'پیام در حافظه نسخه نمایشی ثبت شد؛ هیچ ایمیلی ارسال نشده است.')
            return redirect('contact')
        except ValueError as error:
            form.add_error(None, str(error))
    return render(request, 'contact.html', {'page_title': 'تماس با ما', 'form': form})


@require_POST
def subscribe(request):
    form = NewsletterForm(request.POST)
    if form.is_valid():
        email = form.cleaned_data['email'].lower()
        try:
            with store.lock:
                if not any(s['email'] == email for s in store.all('subscriptions')):
                    store.save('subscriptions', {'email': email})
            notice(request, 'ایمیل به فهرست نمایشی اضافه شد؛ خبرنامه‌ای ارسال نمی‌شود.')
        except ValueError as error:
            notice(request, str(error))
    else:
        notice(request, 'لطفاً یک ایمیل معتبر وارد کنید.')
    return redirect('home')


def safe_next(request):
    target = request.POST.get('next') or request.GET.get('next') or reverse('account')
    return target if url_has_allowed_host_and_scheme(target, {request.get_host()}, require_https=request.is_secure()) else reverse('account')


@require_http_methods(['GET', 'POST'])
def login(request):
    form = LoginForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = authenticate(request, username=form.cleaned_data['email'], password=form.cleaned_data['password'])
        if user:
            sign_in(request, user)
            return redirect(safe_next(request))
        form.add_error(None, 'نام کاربری یا رمز درست نیست، یا تعداد تلاش‌ها زیاد است. پس از چند دقیقه دوباره امتحان کنید.')
    return render(request, 'auth.html', {'page_title': 'ورود نمایشی', 'form': form, 'mode': 'login', 'next': safe_next(request), 'admin_enabled': 'admin' in identity.users})


@require_http_methods(['GET', 'POST'])
def register(request):
    form = RegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            values = form.cleaned_data
            user = identity.register(values['email'], values['name'], values['password'])
            sign_in(request, user)
            return redirect(safe_next(request))
        except ValueError as error:
            form.add_error(None, str(error))
    return render(request, 'auth.html', {'page_title': 'ساخت حساب نمایشی', 'form': form, 'mode': 'register', 'next': safe_next(request)})


@require_POST
def logout(request):
    sign_out(request)
    return redirect('home')


@require_http_methods(['GET', 'POST'])
def forgot_password(request):
    # No reset token or email is issued; this is an explicit limitation screen.
    return render(request, 'auth.html', {'page_title': 'بازیابی رمز در نسخه نمایشی', 'mode': 'forgot'})


@require_user
def account(request):
    rows = [e for e in store.all('enrollments') if e['user_id'] == request.user.id]
    for row in rows:
        keys = [row['item_id']] if row['kind'] == 'course' else (store.get('packages', row['item_id']) or {}).get('course_ids', [])
        row['courses'] = [course_info(c) for key in keys if (c := store.get('courses', key)) and c['published']]
    return render(request, 'account.html', {'page_title': 'یادگیری من', 'enrollments': rows})


@require_user
@require_http_methods(['GET', 'POST'])
def enroll(request, kind, identifier):
    if kind not in ('course', 'package'):
        raise Http404
    item = get_record('courses' if kind == 'course' else 'packages', identifier, True)
    if kind == 'package' and identifier not in {p['id'] for p in available_packages()}:
        raise Http404
    error = None
    if request.method == 'POST':
        try:
            amount = int(request.POST.get('quoted_price', '-1'))
            store.enroll(request.user, kind, identifier, amount)
            notice(request, 'ثبت‌نام نمایشی انجام شد. هیچ مبلغی پرداخت یا دریافت نشده است.')
            return redirect('account')
        except (ValueError, TypeError) as exc:
            error = str(exc) if not isinstance(exc, TypeError) else 'مبلغ نامعتبر است.'
            item = get_record('courses' if kind == 'course' else 'packages', identifier, True)
    return render(request, 'enroll.html', {'page_title': 'تأیید ثبت‌نام نمایشی', 'item': item, 'kind': kind, 'error': error})


@require_http_methods(['GET', 'POST'])
def lesson(request, identifier, lesson_id):
    course = course_info(get_record('courses', identifier, True))
    current = next((l for l in course['lessons'] if l['id'] == lesson_id), None)
    if current is None:
        raise Http404
    enrollment = store.enrolled(request.user.id, identifier) if request.user.is_authenticated else None
    if not enrollment and lesson_id != course['lessons'][0]['id']:
        return redirect('enroll', kind='course', identifier=identifier)
    if request.method == 'POST':
        if not request.user.is_authenticated:
            return redirect('login')
        try:
            store.complete(request.user.id, identifier, lesson_id)
            notice(request, 'این تمرین در پیشرفت نمایشی شما ثبت شد.')
            return redirect('lesson', identifier=identifier, lesson_id=lesson_id)
        except ValueError as error:
            notice(request, str(error))
    markers = enrollment['completed'] if enrollment else []
    completed = [l['id'] for l in course['lessons'] if identifier + ':' + l['id'] in markers]
    return render(request, 'lesson.html', {'page_title': current['title'], 'course': course, 'lesson': current, 'enrollment': enrollment, 'completed': completed})


def legacy_detail(request, table):
    rows = published_courses() if table == 'courses' else store.all(table)
    if not rows:
        raise Http404
    route = {'courses': 'course', 'instructors': 'instructor', 'posts': 'article'}[table]
    return redirect(route, identifier=request.GET.get('id') or rows[0]['id'])


def management_nav():
    return [(key, value[0]) for key, value in MANAGEMENT.items()]


@require_staff()
def dashboard(request):
    stats = [(label, len(store.all(key))) for key, label in [('courses', 'دوره'), ('packages', 'بسته'), ('enrollments', 'ثبت‌نام نمایشی'), ('contacts', 'پیام تماس')]]
    return render(request, 'manage/dashboard.html', {'page_title': 'پیشخوان مدیریت', 'stats': stats, 'management_nav': management_nav(), 'recent': store.all('enrollments')[-5:], 'subscriber_count': len(store.all('subscriptions'))})


@require_staff()
@require_http_methods(['GET', 'POST'])
def manage_list(request, table):
    if table not in MANAGEMENT:
        raise Http404
    if not request.user.has_perm('manage.' + table):
        return HttpResponseForbidden()
    title, _ = MANAGEMENT[table]
    query = request.GET.get('q', '').strip()[:150]
    rows = [row for row in store.all(table) if normalized(query) in normalized(' '.join(str(v) for k, v in row.items() if k in ('title', 'name', 'email', 'subject', 'summary')))]
    return render(request, 'manage/list.html', {'page_title': title, 'table': table, 'rows': rows, 'q': query, 'management_nav': management_nav(), 'can_create': table not in ('enrollments', 'contacts', 'content')})


@require_staff()
@require_http_methods(['GET', 'POST'])
def manage_edit(request, table, identifier=None):
    if table not in MANAGEMENT:
        raise Http404
    if not request.user.has_perm('manage.' + table):
        return HttpResponseForbidden()
    title, form_class = MANAGEMENT[table]
    if identifier is None and table in ('enrollments', 'contacts', 'content'):
        raise Http404
    row = get_record(table, identifier) if identifier else None
    form = form_class(request.POST if request.method == 'POST' else None, initial=row)
    if request.method == 'POST' and form.is_valid():
        try:
            values = form.cleaned_data.copy()
            if table == 'courses' and row:
                old = {(l['id'], l['title']): l for l in row['lessons']}
                for l in values['lessons']:
                    if (l['id'], l['title']) in old:
                        l['body'] = old[(l['id'], l['title'])]['body']
            store.save(table, values, identifier)
            notice(request, 'تغییر فقط در حافظه همین اجرای نمایشی ذخیره شد.')
            return redirect('manage_list', table=table)
        except ValueError as error:
            form.add_error(None, str(error))
    return render(request, 'manage/edit.html', {'page_title': ('ویرایش ' if identifier else 'افزودن ') + title, 'form': form, 'row': row, 'table': table, 'management_nav': management_nav()})


@require_staff()
@require_http_methods(['GET', 'POST'])
def manage_delete(request, table, identifier):
    if table not in MANAGEMENT or table == 'content':
        raise Http404
    if not request.user.has_perm('manage.' + table):
        return HttpResponseForbidden()
    row = get_record(table, identifier)
    error = None
    if request.method == 'POST':
        try:
            store.delete(table, identifier)
            notice(request, 'مورد از حافظه نسخه نمایشی حذف شد.')
            return redirect('manage_list', table=table)
        except ValueError as exc:
            error = str(exc)
    return render(request, 'manage/delete.html', {'page_title': 'تأیید حذف نمایشی', 'row': row, 'table': table, 'error': error, 'management_nav': management_nav()})


@require_staff('manage.comments')
@require_http_methods(['GET', 'POST'])
def comments(request):
    form = CourseCommentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            values = form.cleaned_data.copy()
            store.save('course_comments', {**values, 'views': 0, 'created': datetime.now().isoformat(timespec='minutes')})
            notice(request, 'نظر دوره ثبت شد.')
            return redirect('comments')
        except ValueError as error:
            form.add_error(None, str(error))
    titles = {row['id']: row['title'] for row in store.all('courses')}
    rows = list(reversed(store.all('course_comments')))
    for row in rows:
        row['course_title'] = titles.get(row['course_id'], row['course_id'])
    return render(request, 'manage/comments.html', {'page_title': 'نظرهای دوره‌ها', 'form': form, 'rows': rows, 'management_nav': management_nav()})


@require_staff('manage.comments')
@require_POST
def comment_delete(request, identifier):
    try:
        store.delete('course_comments', identifier)
        notice(request, 'نظر دوره حذف شد.')
    except ValueError as error:
        notice(request, str(error))
    return redirect('comments')


@require_staff('manage.prices')
@require_http_methods(['GET', 'POST'])
def prices(request):
    form = PriceForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        table, key = form.cleaned_data['product'].split(':', 1)
        with store.lock:
            row = get_record(table, key)
            row.update(price=form.cleaned_data['price'], original_price=form.cleaned_data['original_price'])
            store.save(table, row, key)
        notice(request, 'قیمت نمایشی در همه صفحات به‌روز شد.')
        return redirect('prices')
    return render(request, 'manage/prices.html', {'page_title': 'مدیریت قیمت‌ها', 'form': form, 'products': store.all('courses') + store.all('packages'), 'management_nav': management_nav()})


def not_found(request, exception=None):
    return render(request, 'error-404.html', {'page_title': 'صفحه پیدا نشد'}, status=404)
