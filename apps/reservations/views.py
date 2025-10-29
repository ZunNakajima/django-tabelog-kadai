# apps\reservations\views.py
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView, UpdateView, View
from django.contrib import messages
from django.core.exceptions import PermissionDenied

from .forms import ReservationForm
from .models import Reservation

# あなたの構成に合わせて。通常は apps.restaurants.models のはず
from apps.restaurants.models import Restaurant

from django.utils import timezone
from django.db.models import Case, When, IntegerField

# 有料会員制ガード（既に作っていなければ apps/reservations/mixins.py を作成）
# from .mixins import PaidMemberRequiredMixin
from django.utils.decorators import method_decorator
from apps.accounts.decorators import paid_required

class OwnerOnlyMixin:
    """自分の予約以外は操作不可"""
    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        if obj.user_id != self.request.user.id:
            raise PermissionDenied("自分の予約のみ操作できます。")
        return obj

@method_decorator(paid_required(), name="dispatch")
class ReservationCreateView(CreateView):
    model = Reservation
    form_class = ReservationForm
    template_name = "reservations/reservation_form.html"

    def dispatch(self, request, *args, **kwargs):
        # 公開店舗のみ予約可
        self.restaurant = get_object_or_404(Restaurant, pk=kwargs["restaurant_id"], is_published=True)
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        # 営業時間チェックなど将来拡張のため、フォームに店舗を渡す
        kwargs = super().get_form_kwargs()
        kwargs["restaurant"] = self.restaurant
        return kwargs

    def form_valid(self, form):
        form.instance.user = self.request.user
        form.instance.restaurant = self.restaurant
        resp = super().form_valid(form)
        messages.success(self.request, "予約を確定しました。")
        return resp

    def get_success_url(self):
        return reverse_lazy("reservations:my_list")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["restaurant"] = self.restaurant
        # ▼ 追加：表示用に曜日順で並べた営業時間
        ctx["bizhours"] = self.restaurant.business_hours.order_by("weekday")
        return ctx

@method_decorator(paid_required(), name="dispatch")
class ReservationListView(ListView):
    model = Reservation
    context_object_name = "reservations"
    template_name = "reservations/reservation_list.html"
    paginate_by = 5  # ← ページあたり件数（必要なら変更OK）

    def get_queryset(self):
        qs = Reservation.objects.filter(user=self.request.user)
        now = timezone.now()
        # 未来/過去のグルーピング用にアノテーション
        # 未来/過去フラグ付与
        qs = qs.annotate(
            is_future=Case(
                When(start_at__gt=now, then=1),
                default=0,
                output_field=IntegerField()
            )
        )

        sort = self.request.GET.get("sort", "upcoming")
        # 並び順
        if sort == "date_asc":           # 日時 昇順
            qs = qs.order_by("start_at")
        elif sort == "date_desc":        # 日時 降順
            qs = qs.order_by("-start_at")
        elif sort == "created_desc":     # 予約作成が新しい順
            qs = qs.order_by("-created_at")
        elif sort == "created_asc":      # 予約作成が古い順
            qs = qs.order_by("created_at")
        elif sort == "status":           # ステータス → 日時
            qs = qs.order_by("status", "start_at")
        else:  # "upcoming"（推奨既定）：未来→過去、未来は近い順
            qs = qs.order_by("-is_future", "start_at")

        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["sort"] = self.request.GET.get("sort", "upcoming")
        # ページングで並び替えパラメータを引き継ぐために、page以外のクエリを保持
        qd = self.request.GET.copy()
        qd.pop("page", None)
        ctx["query_without_page"] = qd.urlencode()
        return ctx

@method_decorator(paid_required(), name="dispatch")
class ReservationUpdateView(OwnerOnlyMixin, UpdateView):
    model = Reservation
    form_class = ReservationForm
    template_name = "reservations/reservation_form.html"
    success_url = reverse_lazy("reservations:my_list")

    def dispatch(self, request, *args, **kwargs):
        obj = self.get_object()
        if not obj.is_future():
            raise PermissionDenied("開始時刻を過ぎた予約は変更できません。")
        if obj.status != Reservation.Status.CONFIRMED:
            raise PermissionDenied("キャンセル済みの予約は変更できません。")
        return super().dispatch(request, *args, **kwargs)

@method_decorator(paid_required(), name="dispatch")
class ReservationCancelView(OwnerOnlyMixin, View):
    def post(self, request, pk):
        r = get_object_or_404(Reservation, pk=pk, user=request.user)
        if not r.is_future():
            raise PermissionDenied("開始時刻を過ぎた予約はキャンセルできません。")
        r.status = Reservation.Status.CANCELED
        r.save(update_fields=["status", "updated_at"])
        messages.info(request, "予約をキャンセルしました。")
        return redirect("reservations:my_list")