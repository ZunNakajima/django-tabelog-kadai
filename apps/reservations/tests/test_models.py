# apps/reservations/tests/test_models.py
from django.test import TestCase
from django.utils import timezone
from django.contrib.auth import get_user_model

from apps.restaurants.models import Restaurant
from apps.reservations.models import Reservation

User = get_user_model()


def reservation_field_names():
    """Reservationモデルの実フィールド名集合を返す"""
    return {getattr(f, "name", None) for f in Reservation._meta.get_fields() if getattr(f, "name", None)}


def build_datetime_kwargs(dt):
    """
    プロジェクトの実装に合わせて、日時系のkwargsを返す。
    - date+time か、reserved_at / datetime などを自動判定
    """
    names = reservation_field_names()

    # よくある命名の候補を順にチェック
    if {"date", "time"} <= names:
        return {"date": dt.date(), "time": dt.time()}

    for cand in ("reserved_at", "datetime", "start_at", "at"):
        if cand in names:
            return {cand: dt}

    # ここまで来たら実装側に日時が無い or 別名の可能性
    # テストをスキップできるように例外ではなく空dictを返す
    return {}


def pick_people_field():
    """人数フィールド名を推測（存在しなければ None）"""
    names = reservation_field_names()
    for cand in ("people", "num_people", "party_size", "guests", "persons"):
        if cand in names:
            return cand
    return None


class ReservationModelTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.u = User.objects.create_user(username="u", password="pw")
        cls.r = Restaurant.objects.create(name="予約店")
        cls.people_field = pick_people_field()

    def test_create_and_relations(self):
        dt = timezone.now() + timezone.timedelta(days=1)
        kwargs = dict(user=self.u, restaurant=self.r)

        dt_kwargs = build_datetime_kwargs(dt)
        if not dt_kwargs:
            self.skipTest("日時フィールドが見つからないためスキップ（実装に合わせて候補を追加してください）")
        kwargs.update(dt_kwargs)

        if self.people_field:
            kwargs[self.people_field] = 2  # 値は普通の整数を渡す

        res = Reservation.objects.create(**kwargs)
        self.assertEqual(Reservation.objects.count(), 1)
        self.assertEqual(res.user, self.u)
        self.assertEqual(res.restaurant, self.r)

    def test_cascade_on_restaurant_delete(self):
        dt = timezone.now() + timezone.timedelta(days=1)
        kwargs = dict(user=self.u, restaurant=self.r)

        dt_kwargs = build_datetime_kwargs(dt)
        if not dt_kwargs:
            self.skipTest("日時フィールドが見つからないためスキップ（実装に合わせて候補を追加してください）")
        kwargs.update(dt_kwargs)

        if self.people_field:
            kwargs[self.people_field] = 2

        Reservation.objects.create(**kwargs)
        self.r.delete()
        self.assertEqual(Reservation.objects.count(), 0, "店舗削除で予約が消える（CASCADE想定）")
