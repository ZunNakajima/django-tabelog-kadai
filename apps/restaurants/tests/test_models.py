# apps/restaurants/tests/test_models.py
from django.test import TestCase
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model

from apps.restaurants.models import Restaurant

User = get_user_model()


class RestaurantModelTest(TestCase):
    def test_create_minimal_and_str(self):
        """最小作成でき、__str__ が人間可読（通常は name）を返す"""
        r = Restaurant.objects.create(name="テスト店")
        self.assertEqual(Restaurant.objects.count(), 1, "作成件数が1件であること")
        self.assertEqual(str(r), r.name, "__str__ が店名を返すこと")

    def test_name_required_if_not_blank(self):
        """name が blank=False ならバリデーションで落ちること"""
        field = Restaurant._meta.get_field("name")
        if field.blank:
            self.skipTest("name は blank=True なので未入力許容。テストをスキップ")
        r = Restaurant(name="")
        with self.assertRaises(ValidationError):
            r.full_clean()  # モデルレベルのバリデーション

    def test_slug_auto_populated_if_field_exists(self):
        """slug フィールドがある場合、自動生成されること"""
        if not hasattr(Restaurant, "slug"):
            self.skipTest("slug フィールドなし。スキップ")
        r = Restaurant.objects.create(name="味噌カツ本舗")
        r.refresh_from_db()
        self.assertTrue(r.slug, "slug が自動付与されていること")
        # もし unique=True なら、同名2件目は別slugになるはず
        r2 = Restaurant.objects.create(name="味噌カツ本舗")
        r2.refresh_from_db()
        if Restaurant._meta.get_field("slug").unique:
            self.assertNotEqual(r.slug, r2.slug, "unique 制約下では slug がユニークになるはず")

    def test_review_aggregation_if_fields_exist(self):
        """
        avg_rating / review_count などの集計フィールドがモデルにある場合、
        レビュー作成で値が更新されること（signal or save の仕様を想定）
        """
        fields = dir(Restaurant)
        has_avg = "avg_rating" in fields
        has_cnt = "review_count" in fields or "reviews_count" in fields
        if not (has_avg or has_cnt):
            self.skipTest("集計フィールドなし。スキップ")

        # 関連モデル（apps.reviews.Review）が存在する前提で試行。
        try:
            from apps.reviews.models import Review
        except Exception as e:
            self.skipTest(f"Review モデルが見つからないためスキップ: {e}")

        u1 = User.objects.create_user(username="u1", password="pw")
        u2 = User.objects.create_user(username="u2", password="pw")
        r = Restaurant.objects.create(name="レビュー対象")

        # ★あなたのReviewフィールド名に合わせて必要なら微調整（rating/comment）
        Review.objects.create(user=u1, restaurant=r, rating=5, body="最高！")
        Review.objects.create(user=u2, restaurant=r, rating=3, body="普通")

        r.refresh_from_db()
        if has_cnt:
            cnt_val = getattr(r, "review_count", getattr(r, "reviews_count", None))
            self.assertEqual(cnt_val, 2, "レビュー件数が2件に更新されていること")
        if has_avg:
            avg = float(getattr(r, "avg_rating"))
            self.assertTrue(3.0 <= avg <= 5.0, f"平均が妥当な範囲（{avg}）であること")
            # 端数丸めの仕様があれば、ここで assertAlmostEqual などに変更
            # self.assertAlmostEqual(avg, 4.0, places=1)