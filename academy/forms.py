from pathlib import Path

from django import forms
from django.conf import settings

from .store import store


class StyledForm(forms.Form):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-check-input' if isinstance(field.widget, forms.CheckboxInput) else 'form-control'
            if isinstance(field.widget, forms.Textarea):
                field.widget.attrs['rows'] = 4


class LoginForm(StyledForm):
    email = forms.CharField(label='ایمیل یا نام کاربری', max_length=200)
    password = forms.CharField(label='رمز عبور', max_length=128, widget=forms.PasswordInput)


class RegisterForm(LoginForm):
    email = forms.EmailField(label='ایمیل', max_length=200)
    name = forms.CharField(label='نام نمایشی', min_length=2, max_length=80)
    confirm_password = forms.CharField(label='تکرار رمز عبور', max_length=128, widget=forms.PasswordInput)

    def clean(self):
        values = super().clean()
        password = values.get('password', '')
        if len(password) < 10 or password.isdigit():
            self.add_error('password', 'رمز باید دست‌کم ۱۰ نویسه داشته باشد و فقط عدد نباشد.')
        if password != values.get('confirm_password'):
            self.add_error('confirm_password', 'دو رمز یکسان نیستند.')
        return values


class ContactForm(StyledForm):
    name = forms.CharField(label='نام', min_length=2, max_length=80)
    email = forms.EmailField(label='ایمیل', max_length=200)
    subject = forms.CharField(label='موضوع', min_length=3, max_length=150)
    message = forms.CharField(label='پیام', min_length=10, max_length=3000, widget=forms.Textarea)


class NewsletterForm(StyledForm):
    email = forms.EmailField(label='ایمیل', max_length=200)


class CommentForm(StyledForm):
    name = forms.CharField(label='نام نمایشی', min_length=2, max_length=80)
    message = forms.CharField(label='دیدگاه نمایشی', min_length=10, max_length=1500, widget=forms.Textarea)


class CourseCommentForm(CommentForm):
    message = forms.CharField(label='متن دیدگاه', min_length=3, max_length=1500, widget=forms.Textarea)
    course_id = forms.ChoiceField(label='دوره')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['course_id'].choices = choices('courses')
        self.order_fields(['course_id', 'name', 'message'])


def choices(table, label='title'):
    return [(row['id'], row[label]) for row in store.all(table)]


def image_field(folder):
    directory = settings.BASE_DIR / 'assets' / 'images' / folder
    return forms.ChoiceField(label='تصویر موجود قالب', choices=[(p.relative_to(settings.BASE_DIR / 'assets').as_posix(), p.name) for p in sorted(directory.glob('*.webp'))])


class CourseForm(StyledForm):
    title = forms.CharField(label='عنوان دوره', max_length=180)
    category_id = forms.ChoiceField(label='دسته‌بندی')
    instructor_id = forms.ChoiceField(label='مدرس')
    summary = forms.CharField(label='معرفی کوتاه', min_length=20, max_length=400, widget=forms.Textarea)
    description = forms.CharField(label='توضیح دوره', min_length=30, max_length=5000, widget=forms.Textarea)
    project = forms.CharField(label='پروژه پایانی', max_length=500)
    price = forms.IntegerField(label='قیمت نمایشی (تومان)', min_value=0, max_value=100000000)
    original_price = forms.IntegerField(label='قیمت قبل از تخفیف (تومان)', min_value=0, max_value=100000000)
    hours = forms.IntegerField(label='ساعت مسیر پیشنهادی', min_value=1, max_value=500)
    level = forms.ChoiceField(label='سطح', choices=[(x, x) for x in ('مقدماتی', 'متوسط', 'پیشرفته')])
    published = forms.BooleanField(label='نمایش عمومی', required=False)
    lessons_text = forms.CharField(label='درس‌ها: هر خط «عنوان | دقیقه | تمرین»', max_length=15000, widget=forms.Textarea)

    def __init__(self, *args, **kwargs):
        initial = kwargs.get('initial')
        if initial and 'lessons' in initial:
            kwargs['initial'] = {**initial, 'lessons_text': '\n'.join(f"{l['title']} | {l['minutes']} | {l['exercise']}" for l in initial['lessons'])}
        super().__init__(*args, **kwargs)
        self.fields['category_id'].choices = choices('categories')
        self.fields['instructor_id'].choices = choices('instructors', 'name')
        self.fields['image'] = image_field('courses')
        self.fields['image'].widget.attrs['class'] = 'form-control'

    def clean(self):
        values = super().clean()
        if values.get('original_price', 0) < values.get('price', 0):
            self.add_error('original_price', 'قیمت قبل از تخفیف نباید کمتر از قیمت فعلی باشد.')
        lessons = []
        for line in values.get('lessons_text', '').splitlines():
            if not line.strip():
                continue
            parts = [x.strip() for x in line.split('|')]
            if len(parts) != 3 or not parts[0] or len(parts[0]) > 150 or not parts[1].isdecimal() or not 1 <= int(parts[1]) <= 300 or not 5 <= len(parts[2]) <= 500:
                self.add_error('lessons_text', 'هر خط باید عنوان (تا ۱۵۰ نویسه)، زمان ۱ تا ۳۰۰ دقیقه و تمرین ۵ تا ۵۰۰ نویسه داشته باشد.')
                break
            lessons.append({'id': str(len(lessons) + 1), 'title': parts[0], 'minutes': int(parts[1]), 'exercise': parts[2], 'body': 'برای شروع، مسئله این درس را با زبان خود توضیح دهید. سپس تمرین زیر را مرحله‌به‌مرحله انجام دهید و نتیجه هر مرحله را جداگانه بررسی کنید.'})
        if not 1 <= len(lessons) <= 50:
            self.add_error('lessons_text', 'بین ۱ تا ۵۰ درس وارد کنید.')
        values.pop('lessons_text', None)
        values['lessons'] = lessons
        return values


class PackageForm(StyledForm):
    title = forms.CharField(label='عنوان بسته', max_length=180)
    summary = forms.CharField(label='معرفی بسته', min_length=20, max_length=700, widget=forms.Textarea)
    course_ids = forms.MultipleChoiceField(label='دوره‌ها (برای انتخاب چند مورد Ctrl را نگه دارید)')
    price = forms.IntegerField(label='قیمت نمایشی (تومان)', min_value=0, max_value=100000000)
    original_price = forms.IntegerField(label='قیمت قبل از تخفیف (تومان)', min_value=0, max_value=100000000)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['course_ids'].choices = choices('courses')

    def clean(self):
        values = super().clean()
        if values.get('original_price', 0) < values.get('price', 0):
            self.add_error('original_price', 'قیمت قبل از تخفیف نباید کمتر از قیمت فعلی باشد.')
        return values


class CategoryForm(StyledForm):
    title = forms.CharField(label='عنوان دسته', max_length=100)
    description = forms.CharField(label='توضیح', max_length=500, widget=forms.Textarea)


class InstructorForm(StyledForm):
    name = forms.CharField(label='نام مدرس نمونه', max_length=100)
    specialty = forms.CharField(label='تخصص', max_length=150)
    bio = forms.CharField(label='معرفی', min_length=20, max_length=3000, widget=forms.Textarea)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['image'] = image_field('team')
        self.fields['image'].widget.attrs['class'] = 'form-control'


class EnrollmentForm(StyledForm):
    status = forms.ChoiceField(label='وضعیت ثبت‌نام نمایشی', choices=[('demo', 'فعال نمایشی'), ('cancelled', 'لغو نمایشی')])


class ContactStatusForm(StyledForm):
    status = forms.ChoiceField(label='وضعیت بررسی', choices=[('new', 'جدید'), ('read', 'خوانده‌شده'), ('closed', 'بسته‌شده')])


class ContentForm(StyledForm):
    title = forms.CharField(label='عنوان سایت', max_length=180)
    hero_title = forms.CharField(label='عنوان اصلی صفحه اول', max_length=200)
    hero_text = forms.CharField(label='توضیح صفحه اول', max_length=600, widget=forms.Textarea)
    about = forms.CharField(label='درباره سایت', max_length=4000, widget=forms.Textarea)
    contact_email = forms.EmailField(label='ایمیل نمایشی تماس', max_length=200)
    contact_address = forms.CharField(label='توضیح نشانی', max_length=300)


class PostForm(StyledForm):
    title = forms.CharField(label='عنوان مقاله', max_length=200)
    summary = forms.CharField(label='خلاصه', min_length=20, max_length=500, widget=forms.Textarea)
    body = forms.CharField(label='متن مقاله', min_length=50, max_length=10000, widget=forms.Textarea)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['image'] = image_field('blog/grid')
        self.fields['image'].widget.attrs['class'] = 'form-control'


class PriceForm(StyledForm):
    product = forms.ChoiceField(label='محصول')
    price = forms.IntegerField(label='قیمت فعلی (تومان)', min_value=0, max_value=100000000)
    original_price = forms.IntegerField(label='قیمت قبل از تخفیف (تومان)', min_value=0, max_value=100000000)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['product'].choices = [(table + ':' + r['id'], r['title']) for table in ('courses', 'packages') for r in store.all(table)]

    def clean(self):
        values = super().clean()
        if values.get('original_price', 0) < values.get('price', 0):
            self.add_error('original_price', 'قیمت قبل از تخفیف نباید کمتر از قیمت فعلی باشد.')
        return values


MANAGEMENT = {
    'courses': ('دوره‌ها', CourseForm), 'packages': ('بسته‌های آموزشی', PackageForm),
    'categories': ('دسته‌بندی‌ها', CategoryForm), 'instructors': ('مدرسان', InstructorForm),
    'enrollments': ('ثبت‌نام‌های نمایشی', EnrollmentForm), 'contacts': ('پیام‌های تماس', ContactStatusForm),
    'content': ('محتوای سایت', ContentForm), 'posts': ('مقالات', PostForm),
}
