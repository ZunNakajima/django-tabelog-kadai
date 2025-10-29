from django.contrib import admin
from import_export.admin import ImportExportModelAdmin #CSV入出力用
from import_export.formats.base_formats import CSV, XLSX
from .models import Category, Tag, Restaurant, BusinessHour
from .resources import CategoryResource, TagResource, RestaurantResource, BusinessHourResource #CSV入出力用

# Register your models here.
@admin.register(Category)
class CategoryAdmin(ImportExportModelAdmin):
  list_display = ("id", "name", "slug", "created_at", "updated_at") #一覧ページの列
  search_fields = ("name",) #右上の検索ボックス対象。CharField は既定で icontains 検索。
  prepopulated_fields = {"slug": ("name",)} #追加/編集フォームで name 入力から slug を自動生成

  #以下はcsv入出力用
  formats = (CSV,) #出力、入力形式を絞る
  resource_class = CategoryResource #CSV入出力用
  import_template_name = "admin/restaurant/category/import.html"  


@admin.register(Tag)
class TagAdmin(ImportExportModelAdmin):
  list_display = ("id", "name", "slug", "created_at", "updated_at")
  search_fields = ("name",)
  prepopulated_fields = {"slug": ("name",)}

  #以下はcsv入出力用
  formats = (CSV,)
  resource_class = TagResource #CSV入出力用
  import_template_name = "admin/restaurant/tag/import.html"

@admin.register(Restaurant)
class RestaurantAdmin(ImportExportModelAdmin):
  #M2M の categories は list_display に直接置けないため、代わりにcategory_list（カスタム列）を表示。
  list_display = (
    "id", "name", "category_list",
    "avg_rating", "review_count",
    "is_published", "created_at", "updated_at"
  )
  list_filter = ("is_published", "categories") # M2M は list_filter に入れてOK
  search_fields =("name", "address")
  #filter_horizontalとraw_id_fieldsはどちらかしか使えない。
  # M2M の入力UIは好みで：raw_id_fields でも可。横並びUIが良ければ次行を使う
  filter_horizontal = ("categories",)
  #外部キー選択を軽くする。
  #raw_id_fields = ("categories",) #外部キー選択を軽くする

  #以下はcsv入出力用
  formats = (CSV,)
  resource_class = RestaurantResource #CSV入出力用
  import_template_name = "admin/restaurant/restaurant/import.html"
  #平均評価とレビュー件数は読み取り専用
  readonly_fields = ("avg_rating", "review_count")  # ★ 追加

  def get_queryset(self, request):
    qs = super().get_queryset(request)
    return qs.prefetch_related("categories") # N+1 回避（任意）

  #list_display に出すカスタム列
  @admin.display(description="Categories")  
  def category_list(self, obj):
    return ", ".join(c.name for c in obj.categories.all())

@admin.register(BusinessHour)
class BusinessHourAdmin(ImportExportModelAdmin):
  list_display = ("id", "restaurant", "weekday", "open_time", "close_time")
  list_filter = ("weekday", "restaurant")
  search_fields = ("restaurant__name",)
  list_select_related = ("restaurant",) #一覧の行ごとに restaurant 名を表示するためのJOIN最適化。

  #以下はcsv入出力用
  formats = (CSV,)
  resource_class = BusinessHourResource #CSV入出力用
  import_template_name = "admin/restaurant/businesshour/import.html"