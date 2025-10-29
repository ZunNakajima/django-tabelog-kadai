#nagoyameshi\apps\restaurants\views.py
from django.shortcuts import render
from django.http import Http404
from .models import Restaurant, Category, Tag
from apps.favorites.models import Favorite
from django.core.paginator import Paginator
from apps.reviews.models import Review
from django.views.generic import DetailView
from django.utils import timezone

# Create your views here.
def index(request):
  qs = (Restaurant.objects
    .filter(is_published=True)   # 公開設定の店舗のみにする
    .select_related()  # 店舗側に外部キーがあれば適宜
    .prefetch_related("categories", "tags", "business_hours")) #「店舗一覧を取るときに、カテゴリ・タグ・営業時間も一緒に読み込む

  #店名検索
  q = request.GET.get("q", "")
  if q:
    qs = qs.filter(name__icontains=q)

  #カテゴリ検索
  selected_cats = request.GET.getlist("cats")
  if selected_cats:
    qs = qs.filter(categories__id__in=selected_cats).distinct()

  # キーワード検索（有料会員のみ）
  selected_tags = request.GET.getlist("tags")
  if selected_tags:  
      qs = qs.filter(tags__id__in=selected_tags).distinct()

  # お気に入り済み店舗のIDを収集
  favorited_ids = []
  if request.user.is_authenticated:
      favorited_ids = list(
          Favorite.objects
              .filter(user=request.user, restaurant__in=qs)
              .values_list("restaurant_id", flat=True)
      )

  context = {
    "restaurants": qs.order_by("name")[:60],  # とりあえず上限
    "categories": Category.objects.all(),
    "selected_cats": list(map(int, selected_cats)),
    "tags": Tag.objects.all(),
    "selected_tags": list(map(int, selected_tags)),
    "favorited_ids": favorited_ids,
  }
  return render(request, "restaurants/index.html", context)

class RestaurantDetailView(DetailView):
  model = Restaurant
  template_name = "restaurants/restaurant_detail.html"
  context_object_name = "r"

  def get_object(self, queryset=None):
    obj = super().get_object(queryset)
    if not obj.is_published:
        raise Http404("この店舗は公開されていません。")
    return obj

  def get_context_data(self, **kwargs):
    context = super().get_context_data(**kwargs)
    r = self.object

    # 並び替え指定（クエリパラメータ sort=new/high/low/like）
    sort = self.request.GET.get("sort", "new")
    qs = Review.objects.filter(restaurant=r).select_related("user")

    if sort == "high":
        qs = qs.order_by("-rating", "-created_at")   # 評価高い順
    elif sort == "low":
        qs = qs.order_by("rating", "-created_at")    # 評価低い順
    elif sort == "like":
        qs = qs.order_by("-like_count", "-created_at")  # いいね順
    else:
        qs = qs.order_by("-created_at")              # 新着順（デフォルト）

    # ページネーション（1ページ5件）
    paginator = Paginator(qs, 5)
    page_number = self.request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context["reviews"] = page_obj.object_list
    context["page_obj"] = page_obj
    context["paginator"] = paginator
    context["sort"] = sort
    if self.request.user.is_authenticated:
      context["is_favorited"] = Favorite.objects.filter(
          user=self.request.user, restaurant=self.object
          ).exists()
    else:
      context["is_favorited"] = False

    # 既存の「レビューを書く」ボタン制御
    user = self.request.user
    # ログイン状態のユーザーの投稿がない場合にTrueとなる
    # 有料会員かどうかは、テンプレート側で制御
    context["can_write_review"] = (
            user.is_authenticated and
            not Review.objects.filter(restaurant=r, user=user).exists()
    )
    # 曜日順の営業時間 & 今日の曜日インデックス（0=月, …, 6=日）
    context["bizhours"] = r.business_hours.order_by("weekday")
    context["today_wd"] = timezone.localdate().weekday()
    return context