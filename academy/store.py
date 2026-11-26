"""Bounded, thread-safe process memory. No files are written by management actions."""
from copy import deepcopy
from datetime import datetime
from threading import RLock
from uuid import uuid4

from . import data


class MemoryStore:
    def __init__(self):
        self.lock = RLock()
        self.reset()

    def reset(self):
        with self.lock:
            self.tables = deepcopy({
                'courses': data.COURSES, 'categories': data.CATEGORIES,
                'instructors': data.INSTRUCTORS, 'packages': data.PACKAGES,
                'posts': data.POSTS, 'content': data.CONTENT,
                'enrollments': [], 'contacts': [], 'subscriptions': [], 'comments': [],
                'course_comments': [],
            })

    def all(self, table):
        with self.lock:
            return deepcopy(self.tables[table])

    def get(self, table, key):
        with self.lock:
            return deepcopy(next((r for r in self.tables[table] if r['id'] == key), None))

    def _validate_references(self, table, values):
        refs = []
        if table == 'courses':
            refs = [('categories', values['category_id']), ('instructors', values['instructor_id'])]
        elif table == 'packages':
            refs = [('courses', key) for key in values['course_ids']]
        for target, key in refs:
            if not any(r['id'] == key for r in self.tables[target]):
                raise ValueError('یکی از موارد وابسته تغییر کرده است. صفحه را تازه کنید.')

    def save(self, table, values, key=None):
        with self.lock:
            self._validate_references(table, values)
            if key:
                current = next((r for r in self.tables[table] if r['id'] == key), None)
                if current is None:
                    raise ValueError('این مورد دیگر وجود ندارد.')
                # Keep fields not present in a restricted form, e.g. lesson content.
                current.update(deepcopy(values))
                return deepcopy(current)
            if len(self.tables[table]) >= 1000:
                raise ValueError('ظرفیت نسخه نمایشی تکمیل شده است؛ سرور را دوباره اجرا کنید.')
            record = {'id': uuid4().hex, **deepcopy(values)}
            self.tables[table].append(record)
            return deepcopy(record)

    def delete(self, table, key):
        with self.lock:
            if table == 'content':
                raise ValueError('تنظیمات اصلی سایت قابل حذف نیست.')
            dependencies = {
                'categories': any(c['category_id'] == key for c in self.tables['courses']),
                'instructors': any(c['instructor_id'] == key for c in self.tables['courses']),
                'courses': any(key in p['course_ids'] for p in self.tables['packages']) or any(
                    e['kind'] == 'course' and e['item_id'] == key for e in self.tables['enrollments']),
                'packages': any(e['kind'] == 'package' and e['item_id'] == key for e in self.tables['enrollments']),
            }
            if dependencies.get(table):
                raise ValueError('این مورد وابستگی دارد؛ ابتدا بسته‌ها، دوره‌ها یا ثبت‌نام‌های مرتبط را اصلاح کنید.')
            before = len(self.tables[table])
            self.tables[table] = [r for r in self.tables[table] if r['id'] != key]
            if len(self.tables[table]) == before:
                raise ValueError('این مورد دیگر وجود ندارد.')

    def enroll(self, user, kind, key, expected_price):
        with self.lock:
            item = self.get('courses' if kind == 'course' else 'packages', key)
            if item is None or (kind == 'course' and not item['published']):
                raise ValueError('این محصول در دسترس نیست.')
            if kind == 'package' and any(not self.get('courses', c)['published'] for c in item['course_ids']):
                raise ValueError('یکی از دوره‌های این بسته در دسترس نیست.')
            if item['price'] != expected_price:
                raise ValueError('قیمت تغییر کرده است. خلاصه جدید را بررسی و دوباره تأیید کنید.')
            previous = next((e for e in self.tables['enrollments'] if e['user_id'] == user.id and e['kind'] == kind and e['item_id'] == key), None)
            if previous:
                if previous['status'] == 'cancelled':
                    previous.update(status='demo', price=item['price'])
                return deepcopy(previous)
            return self.save('enrollments', {'user_id': user.id, 'name': user.name, 'email': user.email,
                'kind': kind, 'item_id': key, 'title': item['title'], 'price': item['price'],
                'status': 'demo', 'completed': [], 'created': datetime.now().isoformat(timespec='minutes')})

    def enrolled(self, user_id, course_id):
        with self.lock:
            for e in self.tables['enrollments']:
                if e['user_id'] != user_id or e['status'] != 'demo':
                    continue
                if e['kind'] == 'course' and e['item_id'] == course_id:
                    return deepcopy(e)
                package = self.get('packages', e['item_id']) if e['kind'] == 'package' else None
                if package and course_id in package['course_ids']:
                    return deepcopy(e)
            return None

    def count_comment_views(self, table, field, parent_id):
        """Add one view to every comment rendered on one public page."""
        with self.lock:
            for row in self.tables[table]:
                if row[field] == parent_id:
                    row['views'] = row.get('views', 0) + 1

    def complete(self, user_id, course_id, lesson_id):
        with self.lock:
            enrollment = self.enrolled(user_id, course_id)
            if not enrollment:
                raise ValueError('ابتدا ثبت‌نام نمایشی دوره را انجام دهید.')
            actual = next(e for e in self.tables['enrollments'] if e['id'] == enrollment['id'])
            marker = course_id + ':' + lesson_id
            if marker not in actual['completed']:
                actual['completed'].append(marker)


store = MemoryStore()
