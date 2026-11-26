"""One-time adaptation of the supplied HTML; requires beautifulsoup4 only to regenerate.

Runtime uses Django alone. Root HTML files are retained as source references.
"""
import re
from html import unescape
from pathlib import Path
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'templates'


def source(name):
    return BeautifulSoup((ROOT / name).read_text(encoding='utf-8-sig'), 'html.parser')


def clean(html):
    # HTML serialization escapes comparison operators inside Django expressions.
    # Restore template syntax only; ordinary HTML content must stay escaped.
    html = re.sub(r'{%.*?%}|{{.*?}}', lambda match: unescape(match.group()), html, flags=re.S)
    html = html.replace('assets/', '/static/')
    html = re.sub(r'(?<=href=")([\w-]+\.html)', r'/\1', html)
    html = html.replace('fi-ss-', 'fi-sr-').replace('fi-tr-', 'fi-ts-').replace('fi-br-', 'fi-rr-').replace('fi-bs-', 'fi-rs-')
    return html


def write(name, text):
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(clean(text), encoding='utf-8')


def page(name, content):
    write(name, '{% extends "base.html" %}{% load static %}{% block content %}\n' + content + '\n{% endblock %}')


def fragment(html):
    return BeautifulSoup(html, 'html.parser')


def replace_contents(node, html):
    node.clear()
    node.append(fragment(html))


def remove_inert_links(node):
    for link in list(node.select('a')):
        href = link.get('href', '')
        if not href or href == '#' or href.startswith('javascript:'):
            if link.parent and 'dropdown-nav' in link.parent.get('class', []):
                link['role'] = 'button'
                link['aria-label'] = link.get_text(strip=True) + '؛ باز کردن زیرمنو'
                continue
            if any('btn' in c for c in link.get('class', [])):
                link['href'] = 'course-grid.html'
            else:
                link.name = 'span'
                link.attrs.pop('href', None)
                link.attrs.pop('target', None)


index = source('index.html')
head = index.head
head.title.string = '{{ page_title }} | EduThink'
for meta in head.select('meta[property^="og:"], meta[name^="twitter:"], meta[name="keywords"], meta[name="author"]'):
    meta.decompose()
head.select_one('meta[name="description"]')['content'] = 'دوره‌ها و مسیرهای فارسی یادگیری پروژه‌محور؛ نسخه نمایشی بدون پرداخت واقعی.'
header = index.header
phone = header.select_one('.header-phone')
phone['href'] = 'login.html'
phone.string = 'ورود / حساب نمایشی'
for a in header.select('a[href="courses-details.html"]'):
    a['href'] = 'course-grid.html'; a.string = 'انتخاب دوره'
for a in header.select('a[href="instructors-details.html"]'):
    a['href'] = 'instructors.html'; a.string = 'آشنایی با مدرسان'
for a in header.select('a[href="blog-details.html"]'):
    a['href'] = 'blog.html'; a.string = 'یادداشت‌ها'
for a in header.select('a[href="pricing-plans.html"]'):
    a.string = 'بسته‌های آموزشی'
remove_inert_links(header)
footer = index.footer
footer.select_one('.action-title').string = 'خبرنامه نمایشی؛ بدون ارسال ایمیل'
form = footer.select_one('form')
form['action'] = '/newsletter/'
form.insert(0, fragment('{% csrf_token %}'))
form.select_one('input')['maxlength'] = '200'
replace_contents(footer.select_one('.contact-info ul'), '<li><p>{{ site.contact_address }}</p></li><li><p dir="ltr">{{ site.contact_email }}</p></li>')
for ul in footer.select('.footer_widget ul')[1:2]:
    replace_contents(ul, '{% for category in nav_categories %}<li><a href="/course-grid.html?category={{ category.id|urlencode }}">{{ category.title }}</a></li>{% endfor %}')
for box in footer.select('.footer-bottom'):
    replace_contents(box, '<div class="container"><p>ادی‌تینک — نسخه آموزشی نمایشی؛ محتوا و اشخاص نمونه‌اند.</p></div>')
remove_inert_links(footer)
write('base.html', '{% load static %}<!DOCTYPE html><html lang="fa" dir="rtl">' + str(head).replace('</head>', '<link rel="stylesheet" href="/static/css/demo.css"></head>') + '<body>' + str(header) + '''
<div class="account-bar container">
{% if request.user.is_authenticated %}<a href="{% url 'account' %}">{{ request.user.name }}؛ یادگیری من</a>
{% if request.user.is_staff %}<a href="{% url 'dashboard' %}">مدیریت</a>{% endif %}
<form action="{% url 'logout' %}" method="post">{% csrf_token %}<button class="btn btn-sm btn-outline-primary" type="submit">خروج</button></form>
{% else %}<a href="{% url 'register' %}">ساخت حساب نمایشی</a><a href="{% url 'login' %}?next=/manage/">ورود مدیر</a>{% endif %}
</div>
{% if flash_notice %}<div class="container"><div class="alert alert-success" role="status">{{ flash_notice }}</div></div>{% endif %}
<main class="page-content" id="main-content">{% block content %}{% endblock %}</main>
''' + str(footer) + '''
<script src="/static/libs/global/global.min.js"></script>
<script src="/static/libs/magnific-popup/magnific-popup.js"></script>
<script src="/static/libs/imagesloaded/imagesloaded.js"></script>
<script src="/static/libs/masonry/isotope.pkgd.min.js"></script>
<script src="/static/js/slider.js"></script>
<script src="/static/js/functions.js"></script>
<script src="/static/js/demo.js"></script>
</body></html>''')

# Keep the original course card structure, including its desktop hover panel.
for filename, output in [('course-grid.html', 'course_card.html'), ('course-list.html', 'course_list_card.html')]:
    card = source(filename).select_one('.course-card')
    card.select_one('img')['src'] = '{% static course.image %}'
    card.select_one('img')['alt'] = '{{ course.title }}'
    for a in card.select('a'):
        a['href'] = "{% url 'course' course.id %}"
    for h in card.select('.course-title a'):
        h.string = '{{ course.title }}'
    for r in card.select('.rating-wrap'):
        replace_contents(r, '<a href="{% url \'instructor\' course.instructor.id %}">{{ course.instructor.name }}</a><span>{{ course.level }}</span>')
    for price in card.select('.course-price'):
        replace_contents(price, '{{ course.price|toman }} {% if course.original_price > course.price %}<del>{{ course.original_price|toman }}</del>{% endif %}')
    for p in card.select('.course-content p'):
        p.string = '{{ course.summary }}'
    for footer_el in card.select('.course-footer'):
        replace_contents(footer_el, '<span>{{ course.hours|fa }} ساعت مسیر پیشنهادی</span><span>{{ course.lessons|length|fa }} درس نمونه</span>')
    for li in card.select('.course-hover li'):
        li.string = '{{ course.category.title }}'
    write('partials/' + output, '{% load static %}' + str(card))

team = source('instructors.html').select_one('.team-member')
team.select_one('img')['src'] = '{% static instructor.image %}'
team.select_one('img')['alt'] = '{{ instructor.name }}'
team.select_one('.member-name a')['href'] = "{% url 'instructor' instructor.id %}"
team.select_one('.member-name a').string = '{{ instructor.name }}'
team.select_one('.team-info span').string = '{{ instructor.specialty }}'
write('partials/instructor.html', '{% load static %}' + str(team))
blog_card = source('blog.html').select_one('.blog-post')
blog_card.select_one('img')['src'] = '{% static post.image %}'
blog_card.select_one('img')['alt'] = '{{ post.title }}'
for a in blog_card.select('a'):
    a['href'] = "{% url 'article' post.id %}"
blog_card.select_one('.ld-post-title a').string = '{{ post.title }}'
blog_card.select_one('.ld-post-header p').string = '{{ post.summary }}'
replace_contents(blog_card.select_one('.ld-post-meta'), '<li>تحریریه نمونه ادی‌تینک</li>')
write('partials/blog_card.html', '{% load static %}' + str(blog_card))

write('partials/banner.html', '''<div class="page-banner bg-ovrl1"><div class="container"><div class="row align-items-center h-100"><div class="col-lg-8"><div class="page-banner-entry"><img class="animted-star star1" src="/static/images/star/star1.svg" alt=""><h1>{{ page_title }}</h1><p>یادگیری فارسی، تمرین عملی و انتخاب آگاهانه مسیر</p></div></div><div class="col-lg-4 d-none d-lg-block"><img class="demo-banner-art" src="/static/images/banner/thumbnail2.png" alt=""></div></div></div></div>''')
write('partials/form.html', '''{{ form.non_field_errors }}{% for field in form %}<div class="form-group"><label class="form-label" for="{{ field.id_for_label }}">{{ field.label }}</label>{{ field }}{% if field.help_text %}<small>{{ field.help_text }}</small>{% endif %}{{ field.errors }}</div>{% endfor %}''')
write('partials/faq.html', '''<div class="accordion ld-accordion-two" id="demoFaq">{% for question, answer in faqs %}<div class="accordion-item"><h2 class="accordion-header"><button class="accordion-button collapsed" type="button" data-bs-toggle="collapse" data-bs-target="#faq-{{ forloop.counter }}" aria-expanded="false" aria-controls="faq-{{ forloop.counter }}">{{ question }}</button></h2><div id="faq-{{ forloop.counter }}" class="accordion-collapse collapse" data-bs-parent="#demoFaq"><div class="accordion-body">{{ answer }}</div></div></div>{% endfor %}</div>''')
write('partials/testimonials.html', '''{% load static %}<div class="row">{% for testimonial in testimonials %}<div class="col-lg-4 m-b30"><div class="testimonial-card demo-panel"><div class="testimonial-content"><p>{{ testimonial.text }}</p></div><div class="testimonial-info"><div class="testimonial-thumb"><img src="{% static testimonial.image %}" alt=""></div><div><h6 class="testimonial-name">{{ testimonial.name }}</h6><p>سناریوی آموزشی ساختگی</p></div></div></div></div>{% endfor %}</div>''')

for variant, name in enumerate(['index.html', 'index-2.html', 'index-3.html'], 1):
    main = source(name).main
    if variant == 1:
        main.h1.string = '{{ site.hero_title }}'
        main.select_one('.hero-content > p').string = '{{ site.hero_text }}'
        main.select_one('.instructors-title').string = '{{ instructor_count|fa }} مدرس نمونه'
    for section in list(main.find_all('section', recursive=False)):
        heading = section.select_one('h2')
        title = heading.get_text(' ', strip=True) if heading else 'مسیر یادگیری'
        if section.select_one('.course-card'):
            replace_contents(section, '<div class="container"><div class="heading-bx style1"><h2 class="title-head">' + title + '</h2><p>قیمت‌ها و سرفصل‌ها نمونه‌اند؛ هیچ پرداختی انجام نمی‌شود.</p></div><div class="row">{% for course in featured %}<div class="col-xl-4 col-md-6 m-b30">{% include "partials/course_card.html" %}</div>{% empty %}<p>دوره‌ای برای نمایش موجود نیست.</p>{% endfor %}</div><a class="btn btn-primary" href="/course-grid.html">همه دوره‌ها</a></div>')
        elif section.select_one('.team-member'):
            replace_contents(section, '<div class="container"><div class="heading-bx"><h2 class="title-head">با مدرسان نمونه آشنا شوید</h2></div><div class="row">{% for instructor in instructors %}<div class="col-xl-4 col-sm-6 m-b30">{% include "partials/instructor.html" %}</div>{% endfor %}</div></div>')
        elif section.select_one('.categorie-title'):
            replace_contents(section, '<div class="container"><div class="heading-bx"><h2 class="title-head">مسیر یادگیری خود را پیدا کنید</h2></div><div class="row">{% for category in nav_categories %}<div class="col-md-4 m-b30"><div class="demo-panel"><h3 class="categorie-title"><a href="/course-grid.html?category={{ category.id|urlencode }}">{{ category.title }}</a></h3><p>{{ category.description }}</p></div></div>{% endfor %}</div></div>')
        elif section.select_one('.testimonial-card, .testimonial-card-two') or 'testimonial' in ' '.join(section.get('class', [])) or 'video-section' in section.get('class', []):
            replace_contents(section, '<div class="container"><div class="heading-bx"><h2 class="title-head">تجربه‌های نمونه یادگیری</h2><p>این نقل‌قول‌ها برای نمایش رابط نوشته شده‌اند و نظر مشتری واقعی نیستند.</p></div>{% include "partials/testimonials.html" %}</div>')
        elif section.select_one('.blog-post'):
            replace_contents(section, '<div class="container"><div class="heading-bx"><h2 class="title-head">یادداشت‌های یادگیری</h2></div><div class="row">{% for post in posts %}<div class="col-md-4 m-b30">{% include "partials/blog_card.html" %}</div>{% endfor %}</div></div>')
        elif section.select_one('.accordion'):
            replace_contents(section, '<div class="container"><h2 class="title-head">پرسش‌های متداول</h2>{% include "partials/faq.html" %}</div>')
    # Remove marketing counters, store links and promotional video promises from retained sections.
    for counter in main.select('.counter'):
        counter.string = 'نمونه'
        counter.attrs.pop('data-target', None)
    for node in main.find_all(string=re.compile('لورم|ایپسوم')):
        node.replace_with('در هر مسیر، یک هدف مشخص انتخاب کنید و آموخته‌ها را با تمرین‌های کوتاه به کار بگیرید.')
    for form in main.select('form'):
        form['method'] = 'get'; form['action'] = '/course-grid.html'
        for input_el in form.select('input'):
            input_el['name'] = 'q'; input_el['type'] = 'search';input_el['placeholder'] = 'جستجوی دوره'
    for a in main.select('a[href^="https://www.youtube.com"]'):
        a['href'] = '/courses/python-foundations/';a['class'] = [c for c in a.get('class', []) if c != 'magnific-popup']
    remove_inert_links(main)
    page(f'home{variant}.html', main.decode_contents())

page('catalog.html', '''{% include "partials/banner.html" %}<section class="section-area section-sp1 bg-light"><div class="container"><div class="row">
<aside class="col-lg-3 m-b30"><div class="side-bar courses-sidebar"><form method="get" class="demo-panel" id="course-filters">
<label for="filter-q">جستجوی دوره یا مدرس</label><input id="filter-q" class="form-control" name="q" maxlength="150" value="{{ q }}" placeholder="مثلاً پایتون">
<label for="filter-category">دسته‌بندی</label><select class="form-control" id="filter-category" name="category"><option value="">همه دسته‌ها</option>{% for item in nav_categories %}<option value="{{ item.id }}" {% if category == item.id %}selected{% endif %}>{{ item.title }}</option>{% endfor %}</select>
<label for="filter-level">سطح</label><select class="form-control" id="filter-level" name="level"><option value="">همه سطح‌ها</option>{% for item in levels %}<option {% if level == item %}selected{% endif %}>{{ item }}</option>{% endfor %}</select>
<label for="filter-price">قیمت</label><select class="form-control" id="filter-price" name="price"><option value="">همه قیمت‌ها</option><option value="free" {% if price == 'free' %}selected{% endif %}>رایگان</option><option value="paid" {% if price == 'paid' %}selected{% endif %}>دارای قیمت نمایشی</option></select>
<label for="filter-sort">مرتب‌سازی</label><select class="form-control" id="filter-sort" name="sort"><option value="new" {% if sort == 'new' %}selected{% endif %}>جدیدترین</option><option value="price" {% if sort == 'price' %}selected{% endif %}>کمترین قیمت</option><option value="price_desc" {% if sort == 'price_desc' %}selected{% endif %}>بیشترین قیمت</option><option value="title" {% if sort == 'title' %}selected{% endif %}>عنوان</option></select>
<button class="btn btn-primary w-100 mt-3" type="submit">اعمال فیلتر</button><a class="d-block mt-3" href="{{ request.path }}">پاک کردن فیلترها</a></form></div></aside>
<div class="col-lg-9"><div class="d-flex flex-wrap gap-3 justify-content-between m-b30"><p>{{ page.paginator.count|fa }} دوره پیدا شد</p><div><a href="{% url 'catalog' %}?{{ query_string }}">شبکه‌ای</a> · <a href="{% url 'catalog_list' %}?{{ query_string }}">لیستی</a> · <a href="{% url 'catalog_video' %}?{{ query_string }}">پیش‌نمایش‌ها</a></div></div>
{% if layout == 'video' %}<div class="alert alert-info">فایل ویدئوی درس در قالب موجود نیست. از صفحه دوره، درس متنی نمونه را ببینید.</div>{% endif %}
<div class="row">{% for course in page %}<div class="{% if layout == 'list' %}col-12{% else %}col-xl-4 col-md-6{% endif %} m-b30">{% if layout == 'list' %}{% include "partials/course_list_card.html" %}{% else %}{% include "partials/course_card.html" %}{% endif %}</div>{% empty %}<div class="demo-panel"><h2>دوره‌ای پیدا نشد</h2><p>عبارت کوتاه‌تری بنویسید یا فیلترها را پاک کنید.</p></div>{% endfor %}</div>
{% if page.has_other_pages %}<nav aria-label="صفحه‌های دوره‌ها"><ul class="pagination justify-content-center">{% for number in page.paginator.page_range %}<li class="page-item {% if page.number == number %}active{% endif %}"><a class="page-link" {% if page.number == number %}aria-current="page"{% endif %} href="?{{ query_string }}&page={{ number }}">{{ number|fa }}</a></li>{% endfor %}</ul></nav>{% endif %}</div></div></div></section>''')

page('course_detail.html', '''{% include "partials/banner.html" %}<section class="section-area section-sp1 bg-light"><div class="container"><div class="row">
<aside class="col-lg-4 order-lg-1 m-b30"><div class="course-features-detail"><div class="course-video-bx"><img src="{% static course.image %}" alt="{{ course.title }}"><a href="{% url 'lesson' course.id course.lessons.0.id %}" class="video-btn" aria-label="خواندن درس نمونه"><i class="fa fa-book-open"></i></a><div class="course-features-title">درس متنی نمونه</div></div><div class="course-features-list"><h2 class="h5">ویژگی‌های دوره</h2><ul><li>درس نمونه<span>{{ course.lessons|length|fa }}</span></li><li>مسیر پیشنهادی<span>{{ course.hours|fa }} ساعت</span></li><li>سطح<span>{{ course.level }}</span></li><li>زبان<span>فارسی</span></li></ul><h3 class="price">{{ course.price|toman }}</h3>{% if course.original_price > course.price %}<del>{{ course.original_price|toman }}</del>{% endif %}<p>قیمت نمونه؛ دریافت وجه غیرفعال است.</p><a href="{% url 'enroll' 'course' course.id %}" class="btn btn-primary w-100">{% if enrollment %}ثبت‌نام نمایشی فعال{% else %}ثبت‌نام نمایشی{% endif %}</a></div></div></aside>
<div class="col-lg-8"><div class="instructor-card-bar"><div class="profile"><img src="{% static course.instructor.image %}" alt=""><div class="info"><a href="{% url 'instructor' course.instructor.id %}">{{ course.instructor.name }}</a><p>{{ course.instructor.specialty }}</p></div></div></div><div class="instructor-card"><div class="card-head"><h2 class="h4">درباره دوره</h2></div><div class="card-body">{{ course.description|linebreaks }}<h3 class="h5">خروجی تمرین</h3><p>{{ course.project }}</p></div></div><div class="demo-panel mt-4"><h2 class="h4">سرفصل و درس‌های نمونه</h2><ol class="lesson-list">{% for item in course.lessons %}<li><a href="{% url 'lesson' course.id item.id %}">{{ item.title }}</a><span>{{ item.minutes|fa }} دقیقه تمرین{% if forloop.first %} · پیش‌نمایش آزاد{% endif %}</span></li>{% endfor %}</ol></div></div></div>{% if related %}<h2 class="title-head mt-5">ادامه این مسیر</h2><div class="row">{% for course in related %}<div class="col-md-4 m-b30">{% include "partials/course_card.html" %}</div>{% endfor %}</div>{% endif %}</div></section>''')

page('instructors.html', '''{% include "partials/banner.html" %}<section class="section-area section-sp1 bg-light"><div class="container"><p>نام‌ها، معرفی‌ها و تصاویر برای نمایش قالب استفاده شده‌اند و پروفایل مدرس واقعی نیستند.</p><div class="row">{% for instructor in instructors %}<div class="col-xl-4 col-sm-6 m-b30">{% include "partials/instructor.html" %}</div>{% empty %}<p>مدرسی برای نمایش موجود نیست.</p>{% endfor %}</div></div></section>''')
page('instructor_detail.html', '''{% include "partials/banner.html" %}<section class="section-area section-sp1 bg-light"><div class="container"><div class="row m-b30"><div class="col-md-4"><img class="demo-profile" src="{% static instructor.image %}" alt="{{ instructor.name }}"></div><div class="col-md-8"><div class="instructor-card"><div class="card-head"><h2 class="h4">{{ instructor.specialty }}</h2></div><div class="card-body">{{ instructor.bio|linebreaks }}<p>پروفایل ساختگی برای نمایش آموزشی.</p></div></div></div></div><h2 class="title-head">دوره‌های این مدرس</h2><div class="row">{% for course in courses %}<div class="col-md-4 m-b30">{% include "partials/course_card.html" %}</div>{% empty %}<p>هنوز دوره منتشرشده‌ای وجود ندارد.</p>{% endfor %}</div></div></section>''')
page('packages.html', '''{% include "partials/banner.html" %}<section class="section-area section-sp1 bg-light"><div class="container"><p>بسته‌ها مجموعه‌ای از دوره‌های همین کاتالوگ هستند. همه مبلغ‌ها نمایشی‌اند و اشتراک یا پرداخت واقعی ایجاد نمی‌شود.</p><div class="row">{% for package in packages %}<div class="col-lg-4 m-b30"><div class="pricingtable-wrapper"><div class="pricingtable-main"><div class="frame-content"><h2 class="h4 title">{{ package.title }}</h2><p>{{ package.summary }}</p></div><div class="pricing active">{{ package.price|toman }}</div><del>{{ package.original_price|toman }}</del></div><ul class="pricingtable-features"><li>{{ package.course_ids|length|fa }} دوره در مسیر</li><li>درس‌های متنی نمونه</li><li>بدون دریافت وجه</li></ul><div class="btn-content"><a class="btn btn-primary w-100" href="{% url 'package' package.id %}">مشاهده مسیر</a></div></div></div>{% empty %}<p>بسته‌ای برای نمایش موجود نیست.</p>{% endfor %}</div><h2 class="title-head mt-5">پرسش‌های متداول</h2>{% include "partials/faq.html" %}</div></section>''')
page('package_detail.html', '''{% include "partials/banner.html" %}<section class="section-area section-sp1 bg-light"><div class="container"><div class="demo-panel m-b30"><p>{{ package.summary }}</p><h2>{{ package.price|toman }}</h2><p>قیمت قبل از تخفیف: {{ package.original_price|toman }}</p><a class="btn btn-primary" href="{% url 'enroll' 'package' package.id %}">ثبت‌نام نمایشی بسته</a></div><h2 class="title-head">دوره‌ها به ترتیب پیشنهادی</h2><div class="row">{% for course in courses %}<div class="col-md-4 m-b30">{% include "partials/course_card.html" %}</div>{% endfor %}</div></div></section>''')
page('blog.html', '''{% include "partials/banner.html" %}<section class="section-area section-sp1 bg-light"><div class="container"><form method="get" class="demo-search m-b30"><label for="article-q">جستجوی مقاله</label><input class="form-control" id="article-q" name="q" maxlength="150" value="{{ q }}"><button class="btn btn-primary" type="submit">جستجو</button></form><div class="row">{% if sidebar %}<aside class="col-lg-3 m-b30"><div class="demo-panel"><h2 class="h5">موضوعات آموزشی</h2><p>مسیر یادگیری، تمرین عملی و طراحی فارسی</p><a href="/blog.html">همه مقاله‌ها</a></div></aside>{% endif %}<div class="{% if sidebar %}col-lg-9{% else %}col-12{% endif %}"><div class="row">{% for post in posts %}<div class="col-md-6 m-b30">{% include "partials/blog_card.html" %}</div>{% empty %}<p>مقاله‌ای با این عبارت پیدا نشد.</p>{% endfor %}</div></div></div></div></section>''')
page('article.html', '''{% include "partials/banner.html" %}<section class="section-area section-sp1 bg-light"><div class="container demo-reading"><article class="demo-panel"><img class="demo-article-image" src="{% static post.image %}" alt="{{ post.title }}"><p class="mt-4">تحریریه نمونه ادی‌تینک</p>{{ post.body|linebreaks }}</article><section class="demo-panel mt-4"><h2 class="h4">دیدگاه‌های نمایشی</h2>{% for comment in comments %}<div class="demo-comment"><h3 class="h6">{{ comment.name }}</h3>{{ comment.message|linebreaks }}</div>{% empty %}<p>هنوز دیدگاهی ثبت نشده است.</p>{% endfor %}<p>دیدگاه فقط تا پایان همین اجرای سرور باقی می‌ماند.</p><form method="post">{% csrf_token %}{% include "partials/form.html" %}<button class="btn btn-primary" type="submit">ثبت دیدگاه نمایشی</button></form></section></div></section>''')
page('about-us.html', '''{% include "partials/banner.html" %}<section class="section-area section-sp1 bg-light"><div class="container"><div class="row align-items-center"><div class="col-lg-6"><img class="img-fluid" src="/static/images/about/img1.webp" alt="محیط یادگیری نمونه"></div><div class="col-lg-6"><div class="heading-bx"><h2 class="title-head">یادگیری با هدف روشن</h2></div>{{ site.about|linebreaks }}<p>برای تمرین، مسیر مورد علاقه خود را انتخاب کنید و با یک درس متنی کوتاه شروع کنید.</p><a class="btn btn-primary" href="/course-grid.html">انتخاب مسیر</a></div></div></div></section>''')
page('faqs.html', '''{% include "partials/banner.html" %}<section class="section-area section-sp1 bg-light"><div class="container demo-reading">{% include "partials/faq.html" %}</div></section>''')
page('testimonials.html', '''{% include "partials/banner.html" %}<section class="section-area section-sp1 bg-light"><div class="container"><p>این نظرها سناریوهای ساختگی برای نمایش ظاهر سایت‌اند و تجربه مشتری واقعی را ادعا نمی‌کنند.</p>{% include "partials/testimonials.html" %}</div></section>''')
error_main = source('error-404.html').main
remove_inert_links(error_main)
page('error-404.html', error_main.decode_contents())
page('contact.html', '''{% include "partials/banner.html" %}<section class="section-area section-sp1 bg-light"><div class="container"><div class="row"><div class="col-lg-5"><h2 class="title-head">با ما در تماس باشید</h2><p>{{ site.contact_address }}</p><p dir="ltr">{{ site.contact_email }}</p><div class="alert alert-info">این فرم فقط پیام را در حافظه نسخه نمایشی ثبت می‌کند. هیچ ایمیل یا پیامی به شخص دیگری ارسال نمی‌شود.</div></div><div class="col-lg-7"><form method="post" class="demo-panel">{% csrf_token %}{% include "partials/form.html" %}<button class="btn btn-primary" type="submit">ثبت پیام نمایشی</button></form></div></div></div></section>''')
# Reuse the original split authentication layout and its imagery.
auth_main = source('login.html').main
auth_form = auth_main.select_one('.auth-form')
replace_contents(auth_form, '''<div class="logo-wrap"><a href="/"><img class="brand-logo" src="/static/images/logo.svg" alt="ادی‌تینک"></a></div><h1 class="h4">{{ page_title }}</h1><p>از ایمیل و مشخصات ساختگی استفاده کنید. حساب‌ها فقط در همین اجرای سرور باقی می‌مانند.</p>{% if mode == 'forgot' %}<div class="alert alert-info">بازیابی واقعی رمز و ارسال ایمیل در این نسخه وجود ندارد. پس از توقف سرور، حساب نمایشی جدیدی بسازید. رمز مدیر از تنظیمات محیط هنگام شروع سرور تعیین می‌شود.</div><a href="/login.html">بازگشت به ورود</a>{% else %}<form method="post">{% csrf_token %}<input type="hidden" name="next" value="{{ next }}">{% include "partials/form.html" %}<button type="submit" class="btn btn-primary w-100">{% if mode == 'login' %}ورود نمایشی{% else %}ساخت حساب موقت{% endif %}</button></form><p class="mt-4">{% if mode == 'login' %}<a href="/register.html?next={{ next|urlencode }}">ساخت حساب نمایشی</a> · <a href="/forgot-password.html">محدودیت بازیابی رمز</a>{% else %}<a href="/login.html?next={{ next|urlencode }}">قبلاً حساب نمایشی ساخته‌اید؟</a>{% endif %}</p>{% if mode == 'login' and not admin_enabled %}<p>ورود مدیر هنوز فعال نیست؛ راهنمای اجرای پروژه را برای تعیین رمز مدیر ببینید.</p>{% endif %}{% endif %}''')
for p in auth_main.select('.slider-content > p'):
    p.string = 'با یک هدف کوچک شروع کنید، تمرین را انجام دهید و نتیجه را بررسی کنید. این محیط برای آزمایش مسیر یادگیری ساخته شده است.'
for name in auth_main.select('.bottom-info .name'):
    name.string = 'محیط آموزشی نمایشی'
page('auth.html', auth_main.decode_contents())
page('enroll.html', '''{% include "partials/banner.html" %}<section class="section-area section-sp1 bg-light"><div class="container demo-reading"><div class="demo-panel"><h2 class="h4">{{ item.title }}</h2><p>{{ item.summary }}</p><p>قیمت نمونه محصول: <strong>{{ item.price|toman }}</strong></p><p>مبلغ قابل پرداخت در این نمایش: <strong>صفر تومان</strong></p><p>هیچ درگاه پرداخت، برداشت وجه یا مدرک واقعی وجود ندارد. ثبت‌نام با توقف سرور پاک می‌شود.</p>{% if error %}<div class="alert alert-danger" role="alert">{{ error }}</div>{% endif %}<form method="post">{% csrf_token %}<input type="hidden" name="quoted_price" value="{{ item.price }}"><button class="btn btn-primary" type="submit">تأیید ثبت‌نام نمایشی؛ بدون پرداخت</button></form></div></div></section>''')
page('account.html', '''{% include "partials/banner.html" %}<section class="section-area section-sp1 bg-light"><div class="container"><h2 class="h4">سلام {{ request.user.name }}</h2><p>اطلاعات زیر متعلق به حساب نمایشی شما در همین اجرای سرور است.</p>{% for enrollment in enrollments %}<div class="demo-panel m-b30"><h3 class="h5">{{ enrollment.title }}</h3><p>{% if enrollment.status == 'demo' %}فعال نمایشی{% else %}لغوشده{% endif %} · قیمت ثبت‌شده: {{ enrollment.price|toman }} · پرداخت واقعی: صفر</p>{% if enrollment.status == 'demo' %}<div class="row">{% for course in enrollment.courses %}<div class="col-md-6"><a href="{% url 'lesson' course.id course.lessons.0.id %}">شروع تمرین: {{ course.title }}</a></div>{% endfor %}</div>{% endif %}</div>{% empty %}<div class="demo-panel"><p>هنوز ثبت‌نامی ندارید.</p><a class="btn btn-primary" href="/course-grid.html">انتخاب اولین دوره</a></div>{% endfor %}</div></section>''')
page('lesson.html', '''{% include "partials/banner.html" %}<section class="section-area section-sp1 bg-light"><div class="container"><div class="row"><aside class="col-lg-4 m-b30"><div class="demo-panel"><h2 class="h5"><a href="{% url 'course' course.id %}">{{ course.title }}</a></h2><p>پیشرفت تمرین: {{ completed|length|fa }} از {{ course.lessons|length|fa }}</p><ol class="lesson-list">{% for item in course.lessons %}<li><a {% if item.id == lesson.id %}aria-current="page"{% endif %} href="{% url 'lesson' course.id item.id %}">{{ item.title }}</a>{% if item.id in completed %}<span>انجام‌شده ✓</span>{% endif %}</li>{% endfor %}</ol></div></aside><div class="col-lg-8"><article class="demo-panel"><div class="alert alert-info">این درس متنی نمونه است. فایل ویدئوی کامل در قالب اولیه وجود ندارد.</div><p>{{ lesson.minutes|fa }} دقیقه تمرین پیشنهادی</p>{{ lesson.body|linebreaks }}<h2 class="h4">تمرین عملی</h2><p>{{ lesson.exercise }}</p><p>پاسخ تمرین را روی رایانه خود بنویسید. این صفحه پاسخ را دریافت یا ارزیابی نمی‌کند.</p>{% if enrollment %}<form method="post">{% csrf_token %}<button class="btn btn-primary" type="submit">{% if lesson.id in completed %}تمرین انجام شده است{% else %}علامت‌گذاری تمرین انجام‌شده{% endif %}</button></form>{% else %}<a class="btn btn-primary" href="{% url 'enroll' 'course' course.id %}">ثبت‌نام نمایشی برای ادامه مسیر</a>{% endif %}</article></div></div></div></section>''')

write('manage/base.html', '''{% extends "base.html" %}{% block content %}<section class="section-area section-sp1 bg-light"><div class="container-fluid demo-admin"><div class="row"><aside class="col-xl-2 col-md-3 m-b30"><nav class="demo-admin-nav" aria-label="مدیریت"><a href="{% url 'dashboard' %}">پیشخوان</a>{% for key, label in management_nav %}<a href="{% url 'manage_list' key %}">{{ label }}</a>{% endfor %}<a href="{% url 'prices' %}">قیمت‌ها</a><a href="/">مشاهده سایت</a></nav></aside><div class="col-xl-10 col-md-9"><h1 class="h3 m-b30">{{ page_title }}</h1><div class="alert alert-warning">تمام عملیات مدیریت موقت است و با بارگذاری مجدد سرور به داده‌های اولیه برمی‌گردد.</div>{% block management %}{% endblock %}</div></div></div></section>{% endblock %}''')
write('manage/dashboard.html', '''{% extends "manage/base.html" %}{% block management %}<div class="row">{% for label, count in stats %}<div class="col-lg-3 col-sm-6 m-b30"><div class="demo-panel"><h2 class="h6">{{ label }}</h2><strong class="demo-stat">{{ count|fa }}</strong></div></div>{% endfor %}</div><div class="demo-panel"><h2 class="h4">وضعیت نسخه نمایشی</h2><p>پایگاه داده و درگاه پرداخت: استفاده نمی‌شود</p><p>ایمیل‌های خبرنامه نمایشی: {{ subscriber_count|fa }}</p><p>مدرسان، نظرها و قیمت‌ها داده نمونه‌اند. برای ثبت پیام واقعی یا دریافت وجه طراحی نشده است.</p></div><div class="demo-panel mt-4"><h2 class="h4">آخرین ثبت‌نام‌های نمایشی</h2>{% for row in recent %}<p>{{ row.name }} — {{ row.title }} — {{ row.price|toman }}</p>{% empty %}<p>هنوز ثبت‌نامی وجود ندارد.</p>{% endfor %}</div>{% endblock %}''')
write('manage/list.html', '''{% extends "manage/base.html" %}{% block management %}<div class="d-flex flex-wrap gap-3 justify-content-between m-b30">{% if can_create %}<a class="btn btn-primary" href="{% url 'manage_new' table %}">افزودن مورد</a>{% endif %}<form method="get" class="demo-search"><label for="manage-q" class="visually-hidden">جستجو</label><input class="form-control" name="q" id="manage-q" value="{{ q }}" maxlength="150" placeholder="جستجو"><button class="btn btn-outline-primary" type="submit">جستجو</button></form></div><div class="demo-panel table-responsive"><table class="table align-middle"><thead><tr><th>عنوان / نام</th><th>اطلاعات</th><th>عملیات</th></tr></thead><tbody>{% for row in rows %}<tr><td>{% firstof row.title row.name row.subject row.id %}</td><td>{% if row.email %}{{ row.email }}{% endif %}{% if row.price != None %} {{ row.price|toman }}{% endif %}{% if row.status %} · {{ row.status }}{% endif %}{% if table == 'courses' %} · {% if row.published %}منتشرشده{% else %}پیش‌نویس{% endif %}{% endif %}</td><td><a href="{% url 'manage_edit' table row.id %}">بررسی و ویرایش</a>{% if table != 'content' %} · <a class="text-danger" href="{% url 'manage_delete' table row.id %}">حذف</a>{% endif %}</td></tr>{% empty %}<tr><td colspan="3">موردی پیدا نشد.</td></tr>{% endfor %}</tbody></table></div>{% endblock %}''')
write('manage/edit.html', '''{% extends "manage/base.html" %}{% block management %}<div class="demo-panel">{% if table == 'contacts' %}<h2 class="h5">{{ row.subject }}</h2><p>{{ row.name }} · {{ row.email }}</p>{{ row.message|linebreaks }}{% endif %}{% if table == 'enrollments' %}<p>{{ row.name }} · {{ row.email }}</p><p>{{ row.title }} · {{ row.price|toman }} · بدون پرداخت واقعی</p>{% endif %}<form method="post">{% csrf_token %}{% include "partials/form.html" %}<button class="btn btn-primary" type="submit">ذخیره موقت</button><a class="btn btn-outline-primary" href="{% url 'manage_list' table %}">بازگشت</a></form></div>{% endblock %}''')
write('manage/delete.html', '''{% extends "manage/base.html" %}{% block management %}<div class="demo-panel"><p>این مورد فقط از حافظه همین اجرای نمایشی حذف می‌شود:</p><h2 class="h5">{% firstof row.title row.name row.subject row.id %}</h2>{% if error %}<div class="alert alert-danger">{{ error }}</div>{% endif %}<form method="post">{% csrf_token %}<button class="btn btn-danger" type="submit">تأیید حذف</button><a class="btn btn-outline-primary" href="{% url 'manage_list' table %}">انصراف</a></form></div>{% endblock %}''')
write('manage/prices.html', '''{% extends "manage/base.html" %}{% block management %}<div class="row"><div class="col-lg-5 m-b30"><form class="demo-panel" method="post">{% csrf_token %}{% include "partials/form.html" %}<button class="btn btn-primary" type="submit">به‌روزرسانی قیمت نمایشی</button></form></div><div class="col-lg-7"><div class="demo-panel table-responsive"><table class="table"><thead><tr><th>محصول</th><th>قیمت فعلی</th><th>پیش از تخفیف</th></tr></thead><tbody>{% for item in products %}<tr><td>{{ item.title }}</td><td>{{ item.price|toman }}</td><td>{{ item.original_price|toman }}</td></tr>{% endfor %}</tbody></table></div></div></div>{% endblock %}''')
print('Adapted', len(list(OUT.rglob('*.html'))), 'Django templates from the existing frontend.')
