# apps/favorites/views.py
from django.contrib.auth.decorators import login_required
from apps.accounts.decorators import paid_required
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib import messages
from apps.restaurants.models import Restaurant
from .models import Favorite
from django.http import JsonResponse

# @login_required
@paid_required
def toggle_favorite(request, restaurant_id):
    r = get_object_or_404(Restaurant, pk=restaurant_id, is_published=True)

    obj, created = Favorite.objects.get_or_create(user=request.user, restaurant=r)
    if not created:
        obj.delete()
        is_favorited = False
        message = "お気に入りを解除しました。"
    else:
        is_favorited = True
        message = "お気に入りに追加しました。"

    # Ajax リクエストの場合は JSON を返す
    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        return JsonResponse({
            "is_favorited": is_favorited,
            "message": message,
        })

    # 通常リクエストの場合は従来通りリダイレクト
    messages.success(request, message)
    return redirect("restaurants:detail", pk=restaurant_id)


@login_required
# @paid_required
def my_favorites(request):
    qs = (Favorite.objects
        .select_related("restaurant")
        .filter(user=request.user, restaurant__is_published=True))
    return render(request, "favorites/mine.html", {"favorites": qs})
