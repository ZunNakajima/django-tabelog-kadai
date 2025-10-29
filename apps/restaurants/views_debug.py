#これはデバッグ用のviewファイルです。最後に削除してよいです。
from django.shortcuts import render
from .models import Restaurant

# Create your views here.
def debug_restaurant(request):
  qs = (Restaurant.objects
    .select_related()  # 店舗側に外部キーがあれば適宜
    .prefetch_related("categories", "tags", "business_hours")) #「店舗一覧を取るときに、カテゴリ・タグ・営業時間も一緒に読み込む

  #urlの末尾に「?q=〇〇」とある場合、〇〇を取得してフィルターする
  q = request.GET.get("q", "")
  if q:
    qs = qs.filter(name__icontains=q)
  context = {
    "restaurants": qs.order_by("name")[:60],  # とりあえず上限
  }
  return render(request, "restaurants/debug.html",  {**context, "context": context})