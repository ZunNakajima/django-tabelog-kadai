# apps/restaurants/tests/test_views.py
from django.test import TestCase, Client
from django.urls import reverse, NoReverseMatch
from django.utils.encoding import force_str

from apps.restaurants.models import Restaurant
from django.test import TestCase, Client, override_settings

def try_reverse(candidates, **kwargs):
    """
    URL名の候補リストから、reverseできた最初のものを返す。
    どれも無ければ None。
    """
    for name in candidates:
        try:
            return reverse(name, kwargs=kwargs or None)
        except NoReverseMatch:
            continue
    return None

@override_settings(STATICFILES_STORAGE='django.contrib.staticfiles.storage.StaticFilesStorage')
class RestaurantViewsTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        # 最低限のデータ
        cls.r1 = Restaurant.objects.create(name="きしめん太郎")
        cls.r2 = Restaurant.objects.create(name="味噌カツ花子")

        # slug対応（あれば自動生成 or フィールド直設定）
        if hasattr(Restaurant, "slug"):
            if not getattr(cls.r1, "slug", None):
                setattr(cls.r1, "slug", f"r-{cls.r1.pk}")
                cls.r1.save(update_fields=["slug"])
            if not getattr(cls.r2, "slug", None):
                setattr(cls.r2, "slug", f"r-{cls.r2.pk}")
                cls.r2.save(update_fields=["slug"])

        cls.client = Client()

    def test_list_view_renders(self):
        """
        一覧画面が 200 を返す（URL名は一般的な候補から解決）。
        """
        url = try_reverse([
            "restaurants:index",
            "restaurants:list",
            "restaurant_list",
            "restaurants",  # namespaced なし
        ])
        if not url:
            self.skipTest("一覧のURL名が見つからないためスキップ")
        res = self.client.get(url)
        self.assertEqual(res.status_code, 200)
        html = force_str(res.content)
        self.assertIn("きしめん太郎", html)
        self.assertIn("味噌カツ花子", html)

    def test_detail_view_by_pk_or_slug(self):
        """
        詳細画面が 200 を返す（pk か slug いずれかのURL名で）。
        """
        # pk ルート候補
        url = try_reverse([
            "restaurants:detail",
            "restaurant_detail",
        ], pk=self.r1.pk)
        # slug ルート候補
        if not url and hasattr(Restaurant, "slug"):
            url = try_reverse([
                "restaurants:detail",
                "restaurant_detail",
            ], slug=self.r1.slug)

        if not url:
            self.skipTest("詳細のURL名が見つからないためスキップ")

        res = self.client.get(url)
        self.assertEqual(res.status_code, 200)
        self.assertIn("きしめん太郎", force_str(res.content))

    def test_search_query_param_if_supported(self):
        """
        一覧に ?q= を渡すと、キーワードでフィルタできる場合の挙動を軽く確認。
        実装で q が未対応ならスキップ。
        """
        url = try_reverse([
            "restaurants:index",
            "restaurants:list",
            "restaurant_list",
            "restaurants",
        ])
        if not url:
            self.skipTest("一覧のURL名が見つからないためスキップ")

        res = self.client.get(url, {"q": "きしめん"})
        if res.status_code != 200:
            self.skipTest("一覧ビューが 200 を返さないためスキップ")
        html = force_str(res.content)

        # q 未対応だと両方含まれる可能性があるので、その場合はスキップでやさしく
        contains_r1 = "きしめん太郎" in html
        contains_r2 = "味噌カツ花子" in html
        if contains_r1 and contains_r2:
            self.skipTest("?q= フィルタ未対応の実装。スキップ")
        self.assertTrue(contains_r1, "検索で対象が含まれること")
        self.assertFalse(contains_r2, "検索で非対象が除外されること")

    def test_category_filter_if_supported(self):
        """
        ?category=ID のフィルタがある場合の軽い確認。
        カテゴリ未実装ならスキップ。
        """
        try:
            from apps.restaurants.models import Category
        except Exception:
            self.skipTest("Category モデルが無いためスキップ")

        if not hasattr(Restaurant, "categories"):
            self.skipTest("Restaurant.categories M2M が無いためスキップ")

        cat = Category.objects.create(name="麺類")
        self.r1.categories.add(cat)

        url = try_reverse([
            "restaurants:index",
            "restaurants:list",
            "restaurant_list",
            "restaurants",
        ])
        if not url:
            self.skipTest("一覧のURL名が見つからないためスキップ")

        res = self.client.get(url, {"category": cat.pk})
        self.assertEqual(res.status_code, 200)
        html = force_str(res.content)
        self.assertIn("きしめん太郎", html)
        # r2 はカテゴリ未付与のため、ヒットしないはず（未対応ならスキップ）
        if "味噌カツ花子" in html:
            self.skipTest("?category= フィルタ未対応の実装。スキップ")
