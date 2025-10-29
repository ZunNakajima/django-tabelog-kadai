# nagoyameshi\apps\restaurants\models.py
from django.db import models
from django.core.exceptions import ValidationError
from django.urls import reverse

# Create your models here.

#曜日の定義
WEEKDAYS = [
  (0,"月"), (1,"火"), (2,"水"), (3,"木"), (4,"金"), (5,"土"), (6,"日"), 
]

#抽象基底クラスの定義
class TimeStampedModel(models.Model):
  created_at = models.DateTimeField(auto_now_add=True) #レコード作成時に一度だけ自動で現在時刻が入る。
  updated_at = models.DateTimeField(auto_now=True) #保存（更新）されるたびに現在時刻を自動で上書きする。

  #「抽象基底クラス」にする指定。
  #これを入れると TimeStampedModel 自体はテーブルにならない。
  #他のモデルがこのクラスを継承すると、そのモデルに created_at と updated_at が追加される。
  class Meta:
    abstract = True

class Category(TimeStampedModel):
  name = models.CharField("カテゴリ名", max_length=50, unique=True) #カテゴリ名（例：「和食」「洋食」など）
  slug = models.SlugField("スラッグ", max_length=60, unique=True) #URL 用の短い識別子（例：「washoku」「yoshoku」など）

  class Meta:
    ordering = ["name"] #クエリセットのデフォルト並び順をカテゴリ名昇順にする。
    verbose_name = "カテゴリ" #Django管理画面の表示の指定
    verbose_name_plural = "カテゴリs" #Django管理画面の表示の指定

  def __str__(self):
    return self.name #管理画面やシェルでインスタンスを表示するとカテゴリ名が出る。

class Tag(TimeStampedModel):
  name = models.CharField("タグ(キーワード)", max_length=50, unique=True)
  slug = models.SlugField("スラッグ", max_length=60, unique=True)

  class Meta:
    ordering = ["name"]
    verbose_name = "タグ(キーワード)"
    verbose_name_plural = "タグs(キーワード)"

  def __str__(self):
    return self.name
  
class Restaurant(TimeStampedModel):
  name = models.CharField("店名", max_length=100)
  #1店舗に対して「和食」「魚介」など複数カテゴリを付与
  #逆参照：Category.objects.get(...).restaurants.all() で、そのカテゴリに属する店舗一覧を取得可能
  categories = models.ManyToManyField(Category, related_name="restaurants", verbose_name="カテゴリ")
  #店舗にフリーワード系のキーワードを複数付与。逆参照：Tag.objects.get(...).restaurants.all()
  tags = models.ManyToManyField(Tag, blank=True, related_name="restaurants", verbose_name="キーワード")
  description = models.TextField("紹介文", blank=True)
  address = models.CharField("住所", max_length=200, blank=True)
  phone =  models.CharField("電話番号", max_length=20, blank=True)
  website = models.URLField("公式サイト", blank=True) #URLFieldはURL形式をバリデート。
  is_published = models.BooleanField("公開", default=True)#非公開にしてもレコードは残す（論理公開制御）
  #画像は MEDIA_ROOT/restaurants/ 以下に保存される設定
  main_image = models.ImageField("メイン画像", upload_to="restaurants/", blank=True, null=True)
  # ★ 平均評価（小数1桁）
  avg_rating = models.DecimalField("平均評価", max_digits=3, decimal_places=1, default=0.0)
  # ★ レビュー件数
  review_count = models.PositiveIntegerField("レビュー件数", default=0)

  class Meta:
    ordering = ["name"] #店名昇順。Restaurant.objects.all() が常にこの順になる。
    verbose_name = "店舗" #管理画面の日本語ラベル
    verbose_name_plural = "店舗s"
    #店名の検索・並び替えの高速化に寄与。
    indexes = [
      models.Index(fields=["name"]),
      models.Index(fields=["is_published"]),#公開フラグでの絞り込みが頻繁なのでインデックス◎
      models.Index(fields=["-avg_rating", "-review_count"]),# 一覧で並び替えるならインデックスがあると快適
    ]
    #同一住所に同一店名を重複登録しないためのガード
    constraints = [
      models.UniqueConstraint(fields=["name", "address"], name="unique_restaurant_name_address")
    ]

  def __str__(self):
    return self.name
  
  def get_absolute_url(self):
    return reverse("restaurants:detail", args=[self.pk])
  
class BusinessHour(TimeStampedModel):
  #店舗ごとの曜日別の営業時間。定休日は is_closed=True にする
  #related_name="business_hours"とすることにより、店舗→営業時間の逆参照が restaurant.business_hours.all() で取れる
  restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name="business_hours", verbose_name="店舗")
  weekday = models.IntegerField("曜日",choices=WEEKDAYS) #0〜6（例：月=0）で格納。管理画面では「月」「火」…と表示。
  open_time = models.TimeField("開店", null=True, blank=True)
  close_time = models.TimeField("閉店", null=True, blank=True)
  is_closed = models.BooleanField("定休日", default=False) #Trueだと定休日

  #バリデーション
  def clean(self): #clean() は フォーム経由（管理画面/ModelForm）では自動実行される
    super().clean()
    if self.is_closed: #定休日であれば
      if self.open_time or self.close_time: #開店時間または閉店時間に値があれば
        raise ValidationError("定休日は開店/閉店時刻を設定しないでください")
    else: #定休日でなければ
      if not self.open_time or not self.close_time: #開店時間が空、または閉店時間が空であれば
        raise ValidationError("営業日の場合は開店・閉店の両方を設定してください")
      #閉店が深夜になることを考慮し、下記は不採用
      """if self.open_time >= self.close_time:
        raise ValidationError("開店時刻は閉店時刻より前にしてください")"""

  class Meta:
    verbose_name = "営業時間"
    verbose_name_plural = "営業時間s"
    ordering = ["restaurant", "weekday"]
    constraints = [
      #同一店舗・同一曜日の重複登録を防止（週7行を維持）
      models.UniqueConstraint(fields=["restaurant", "weekday"], name="uniq_restaurant_weekday"),
      #0〜6 の範囲をDB側でガード
      models.CheckConstraint(check=models.Q(weekday__gte=0, weekday__lte=6), name="weekday_0_6"),
    ]
    indexes = [
      models.Index(fields=["restaurant", "weekday"]),
    ]

  def __str__(self):
    label = dict(WEEKDAYS).get(self.weekday, str(self.weekday))
    return f"{self.restaurant} / {label}"