# apps/reviews/views.py
from django.contrib import messages #一時的な通知（成功/エラー）をテンプレートに渡す仕組み。
from django.contrib.auth.decorators import login_required #未ログインユーザーがアクセスすると自動でログイン画面へリダイレクト
from django.db import IntegrityError #DBの一意制約（UniqueConstraint）違反が起きた時に捕捉するため。
#get_object_or_404: 該当店舗がなければ404エラーを返す便利関数。
#redirect, render:Django標準のショートカット関数。
from django.shortcuts import get_object_or_404, redirect, render
from apps.restaurants.models import Restaurant
from .forms import ReviewForm
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from .models import Review, ReviewLike, ReviewReport
from django.http import Http404
from apps.accounts.decorators import paid_required

def _is_premium(user) -> bool:
    # 後で有料会員制御を有効化したいときにここを本実装に差し替え
    return True  # ← 今は常に通す（あとで False 条件を入れて制限）

# @login_required
@paid_required
def review_create(request, restaurant_id: int):
    #URL の <int:restaurant_id> から対象の店舗を取得。
    #該当しない場合、非公開の店舗の場合は 404 ページ。
    restaurant = get_object_or_404(Restaurant, pk=restaurant_id, is_published=True)

    #モデルに UniqueConstraint(restaurant, user) があるので DBレベルで防御されているが、
    #ここで事前にチェックして ユーザーに優しくメッセージを出すようにしている。
    # 既に投稿済みなら戻す（UniqueConstraint にも合致）
    if Review.objects.filter(restaurant=restaurant, user=request.user).exists():
        messages.info(request, "この店舗へのレビューは既に投稿済みです。編集機能は後で用意します。")
        return redirect("restaurants:detail", pk=restaurant.id)

    # 有料会員のみ許可したくなったらここを有効化
    # if not _is_premium(request.user):
    #     messages.warning(request, "レビュー投稿は有料会員限定です。プランをご確認ください。")
    #     return redirect("restaurants:detail", pk=restaurant.id)

    """
    POSTリクエストならフォームにバインドして検証。
    form.is_valid() が True なら保存処理へ。
    commit=False → モデルインスタンスを作るがまだ保存しない。
    その間に restaurant と user を補完する。
    悪意あるユーザーがPOSTで勝手に書き換えられないように。
    """
    if request.method == "POST":
        form = ReviewForm(request.POST)
        # form.is_valid()がFalseの場合は保存はされず、renderが実行され、エラー付きフォームが再表示される。
        if form.is_valid():
            review = form.save(commit=False)
            review.restaurant = restaurant
            review.user = request.user

            #保存時に 同時アクセスなどで UniqueConstraint に違反した場合も想定して IntegrityError を捕捉。
            #DBエラーをそのまま出さずに「既に投稿済み」とメッセージで案内。
            try:
                review.save()
            except IntegrityError:
                # 並行投稿等で UniqueConstraint にかかった場合も安全に戻す
                messages.info(request, "この店舗へのレビューは既に投稿済みです。")
                return redirect("restaurants:detail", pk=restaurant.id)
            #成功メッセージをセット。再読み込みで二重投稿されないよう、リダイレクト（POST/Redirect/GET パターン）。
            messages.success(request, "レビューを投稿しました。")
            return redirect("restaurants:detail", pk=restaurant.id)
        
    #まだ入力していない状態なので、空フォームを表示。
    else:
        form = ReviewForm()

    #review_form.html にフォームと店舗情報を渡す。
    return render(request, "reviews/review_form.html", {"form": form, "restaurant": restaurant})

# @login_required
@paid_required
def review_edit(request, pk: int):
    review = get_object_or_404(Review, pk=pk, user=request.user)  # 自分のだけ
    
    #非公開の店舗はエラー画面に遷移
    if not review.restaurant.is_published:
        raise Http404("この店舗は公開されていません。")
    
    if request.method == "POST":
        form = ReviewForm(request.POST, instance=review)
        if form.is_valid():
            form.save()
            messages.success(request, "レビューを更新しました。")
            return redirect("restaurants:detail", pk=review.restaurant_id)
    else:
        form = ReviewForm(instance=review)
    return render(request, "reviews/review_form.html",
                    {"form": form, "restaurant": review.restaurant})

# @login_required
@paid_required
def review_delete(request, pk: int):
    review = get_object_or_404(Review, pk=pk, user=request.user)

    #非公開の店舗はエラー画面に遷移
    if not review.restaurant.is_published:
        raise Http404("この店舗は公開されていません。")

    if request.method == "POST":
        restaurant_id = review.restaurant_id
        review.delete()
        messages.success(request, "レビューを削除しました。")
        return redirect("restaurants:detail", pk=restaurant_id)
    # 簡易確認ビュー（テンプレなしでそのまま）
    return render(request, "reviews/review_delete_confirm.html",
                    {"review": review, "restaurant": review.restaurant})

def _is_ajax(request) -> bool:
    return request.headers.get("x-requested-with") == "XMLHttpRequest"

@login_required
@require_POST
def review_like_toggle(request, pk: int):
    review = get_object_or_404(Review, pk=pk)

    #非公開の店舗はエラー画面に遷移
    if not review.restaurant.is_published:
        raise Http404("この店舗は公開されていません。")

    like, created = ReviewLike.objects.get_or_create(review=review, user=request.user)
    if not created:
        like.delete()
        liked = False
        msg = "いいねを取り消しました。"
    else:
        liked = True
        msg = "いいねしました。"

    # シグナルでカウント更新後の値を取り直し
    review.refresh_from_db(fields=["like_count"])

    if _is_ajax(request):
        return JsonResponse({"ok": True, "liked": liked, "like_count": review.like_count, "message": msg})
    messages.success(request, msg)
    return redirect("restaurants:detail", pk=review.restaurant_id)


@login_required
def review_report(request, pk: int):
    review = get_object_or_404(Review, pk=pk)

    #非公開の店舗はエラー画面に遷移
    if not review.restaurant.is_published:
        raise Http404("この店舗は公開されていません。")

    if request.method == "POST":
        reason = (request.POST.get("reason") or "").strip()
        if not reason:
            if _is_ajax(request):
                return JsonResponse({"ok": False, "error": "通報理由を入力してください。"}, status=400)
            messages.error(request, "通報理由を入力してください。")
            return redirect("restaurants:detail", pk=review.restaurant_id)

        obj, created = ReviewReport.objects.get_or_create(
            review=review, user=request.user, defaults={"reason": reason}
        )
        msg = "通報を送信しました。" if created else "すでにこのレビューを通報しています。"

        # カウント更新後の値を取り直し
        review.refresh_from_db(fields=["report_count"])

        if _is_ajax(request):
            return JsonResponse({"ok": True, "reported": True, "report_count": review.report_count, "message": msg})
        messages.success(request, msg)
        return redirect("restaurants:detail", pk=review.restaurant_id)

    # GET は従来どおりフォーム表示（リロード方式のまま残す）
    return render(request, "reviews/review_report_form.html", {"review": review})