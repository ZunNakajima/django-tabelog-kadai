# apps/reviews/forms.py
from django import forms
from .models import Review

class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ["rating", "title", "body", "visited_at", "price_range"]
        widgets = {
            "rating": forms.Select(attrs={"class": "form-select"}),
            "title": forms.TextInput(attrs={"class": "form-control", "placeholder": "タイトル"}),
            "body": forms.Textarea(attrs={"class": "form-control", "rows": 5, "placeholder": "本文"}),
            "visited_at": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "price_range": forms.Select(attrs={"class": "form-select"}),
        }
"""
1) ModelForm を使う理由
・forms.ModelForm は モデルの定義（型・バリデーション・choices 等）をそのままフォームに反映してくれる。
・Review モデルにある、rating（1〜5、choices付き）、title（任意＝blank=True）、body（必須）、visited_at（任意）
  price_range（任意・TextChoices）、の制約が 自動でフォームに伝搬する。
・フロントで受け取る項目を変えたい時も モデルとフォームの同期が崩れにくいのが利点。

2) Meta.model と Meta.fields
・model = Review → このフォームが保存すると Review レコードができる。
・fields = [...] → 受け付けるフィールドをホワイトリスト化。
  モデルに存在しても、ここに書かなければユーザーは送信できない（重要なセキュリティポイント）。
  今は restaurant や user、is_published などは 入れていないので、ユーザーから触れません。
  ビュー側で commit=False → review.restaurant = ... のように サーバー側で安全に補完しています。

3) Meta.widgets（Bootstrap のみで見た目を整える）
フィールドごとに HTMLウィジェットを指定し、class="form-control" / class="form-select" 等の Bootstrap ユーティリティを直接付与しています。
rating: forms.Select
モデル側に choices があるので <select> が自然ですが、ここで Bootstrap のクラスを付けています。
title: forms.TextInput（1行テキスト）
body: forms.Textarea（複数行・rows=5）
visited_at: forms.DateInput(type="date")
type="date" で ブラウザのカレンダーUIが出ます（値の形式は YYYY-MM-DD を想定）。
price_range: forms.Select（TextChoices による <select>）
モデル側 blank=True の項目は required にならない、blank=False の項目は required になる、という 必須制御も自動です。
例）title は blank=True なので未入力OK / body は必須。  

4) バリデーションの流れ（ざっくり）
form.is_valid() を呼ぶと：各フィールドの変換・検証（型、必須、choices、validators）
ReviewForm.clean_<field>()（あれば）
ReviewForm.clean()（フォーム横断の検証があれば）
Model.clean() / Model.validate_*() / unique 系（対象フィールドを含む場合）
今回の「1ユーザー×1店舗＝1レビュー」の一意制約は モデル側の UniqueConstraint（restaurant,user）ですが、フォームには restaurant と user を含めていないので フォームレベルでは検証しません。
そのためビューで事前に exists() チェック、最終的に IntegrityError を捕捉
という 二重のガードを入れています（堅い設計）。

5) commit=False の意図（view 側）
フォームに含めない restaurant と user を サーバー側で強制的に紐付けるため。
悪意のあるPOSTが来ても、fields に含めていないのでユーザーは勝手に書き換えられません。
"""