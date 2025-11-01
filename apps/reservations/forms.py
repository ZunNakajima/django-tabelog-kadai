# apps/reservations/forms.py
from datetime import timedelta, datetime
from django import forms
from django.utils import timezone
from .models import Reservation

class ReservationForm(forms.ModelForm):
    # 追加: 来店日
    date = forms.DateField(
        label="来店日",
        widget=forms.DateInput(attrs={"type": "date", "class": "form-control"}),
    )
    # 追加: 来店時間（15分刻みセレクト）
    time = forms.ChoiceField(
        label="来店時間",
        choices=[(f"{h:02d}:{m:02d}", f"{h:02d}:{m:02d}")
                for h in range(10, 23) for m in (0, 15, 30, 45)],
        widget=forms.Select(attrs={"class": "form-select"})
    )

    class Meta:
        model = Reservation
        fields = ("date", "time", "party_size", "memo")
        labels = {
            "party_size": "人数",
            "memo": "メモ",
        }
        widgets = {
            "party_size": forms.NumberInput(attrs={"min": 1, "class": "form-control"}),
            "memo": forms.Textarea(attrs={
                "rows": 4,
                "class": "form-control",
                "placeholder": "ご要望などを入力できます（任意）",
            }),
        }

    def __init__(self, *args, **kwargs):
        # 既存: レストランをフォームへ渡す場合に保持（営業時間チェックの拡張用）
        self.restaurant = kwargs.pop("restaurant", None)
        super().__init__(*args, **kwargs)
        # 編集時: 既存の start_at から date/time の初期値を反映
        inst = getattr(self, "instance", None)
        if inst and getattr(inst, "start_at", None):
            dt = timezone.localtime(inst.start_at)
            self.fields["date"].initial = dt.date()
            self.fields["time"].initial = dt.strftime("%H:%M")

    def clean(self):
        cleaned = super().clean()
        d = cleaned.get("date")
        t = cleaned.get("time")

        if d and t:
            dt = datetime.strptime(f"{d} {t}", "%Y-%m-%d %H:%M")
            dt = timezone.make_aware(dt)

            # 2時間ルール
            if dt < timezone.now() + timedelta(hours=2):
                self.add_error("time", "現在より2時間以降の時間を指定してください。")

            # --- 営業時間バリデーション（サーバ側） ---
            if self.restaurant:
                weekday = d.weekday()  # 0=月 … 6=日
                bh = self.restaurant.business_hours.filter(weekday=weekday).first()
                if not bh or bh.is_closed:
                    self.add_error("time", "この曜日は定休日です。別の日付をご指定ください。")
                else:
                    t_open  = bh.open_time
                    t_close = bh.close_time
                    tt = dt.timetz().replace(tzinfo=None)  # naiveなtimeに

                    # 日跨ぎ（close < open）の扱い：open..23:59 と 00:00..close のどちらかに含まれればOK
                    inside = False
                    if t_close and t_open:
                        if t_close > t_open:
                            inside = (t_open <= tt <= t_close)
                        else:
                            inside = (tt >= t_open) or (tt <= t_close)

                    if not inside:
                        self.add_error("time", f"営業時間外です（{t_open.strftime('%H:%M')}〜{t_close.strftime('%H:%M')}）。")

            cleaned["start_at"] = dt
        return cleaned

    def save(self, commit=True):
        instance = super().save(commit=False)
        # DBの start_at をここで反映
        instance.start_at = self.cleaned_data["start_at"]
        if commit:
            instance.save()
        return instance

    def clean_party_size(self):
        n = self.cleaned_data.get("party_size") or 0
        if n < 1:
            raise forms.ValidationError("人数は1名以上で指定してください。")
        if n > 20:
            raise forms.ValidationError("20名以下で予約してください。")
        return n
