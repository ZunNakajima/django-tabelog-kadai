from import_export import resources, fields, widgets
#from django.utils.text import slugify
from .models import Category, Tag, Restaurant, BusinessHour

class CategoryResource(resources.ModelResource):
  #csvの列名(column_name)とテーブルの列名(attribute)を対応させる
  csv_slug = fields.Field(column_name = "slug", attribute="slug") 
  csv_name = fields.Field(column_name = "name", attribute="name") 
  csv_delete = fields.Field(column_name = "delete")  #列名はdelete(モデルにはない仮想列)

  class Meta:
    model = Category #対象となるモデルを指定
    import_id_fields = ("csv_slug",) #既存更新の突合キー。クラス属性名で指定
    fields = ("csv_slug", "csv_name", "csv_delete") #CSV入出力時の列。クラス属性名で指定
    export_order = ("csv_slug", "csv_name", "csv_delete") #CSV出力時の列の順番。クラス属性名で指定
    skip_unchanged = True #Trueのとき、既存レコード有の場合、更新せずスキップ
    report_skipped = True #インポートのレポートに「スキップされた行」を表示するかどうか。

  #エクスポート時、「delete」列は空にして出す
  #この関数を定義しない場合でも空になる。
  def dehydrate_csv_delete(self, obj):
    return ""
  
  #行取り込み前の前処理(前後の空白除去)
  def before_import_row(self, row, **kwargs):
    # print("DEBUG row:", row)        # ←ここで1行ずつ出力
    # print("DEBUG kwargs:", kwargs)  # ←追加情報も確認できる
    for k in ("slug", "name", "delete"):
      if k in row and isinstance(row[k], str):
        row[k] = row[k].strip()
    
    if not row.get("slug"):
      raise ValueError("slugは必須です。空ではインポートできません")
    if not row.get("name"):
      raise ValueError("nameは必須です。空ではインポートできません")

    # #slug 未指定なら nameから作成 →slug自動作成はやめた
    # if not row.get("slug") and row.get("name"):
    #   row["slug"] = slugify(row["name"])

    # delete列のバリデーション
    delete_val = row.get("delete", "")
    if delete_val not in ("", "1"): #空白か1以外ならエラーを出す
      #行インポートを失敗扱いにして止める
      raise ValueError(f"Invalid value for delete column: '{delete_val}'. Use '' or '1'.")


  #削除判定（django-import-export 標準フック）
  #ここがTrueを返すと、その行は削除扱いになる（Dry Run時は削除プレビュー）
  def for_delete(self, row, instance):
    #delete = 1 の場合のみ削除対象とする
    return str(row.get("delete") or "") == "1"
  
class TagResource(resources.ModelResource):
  #csvの列名(column_name)とテーブルの列名(attribute)を対応させる
  csv_slug = fields.Field(column_name="slug", attribute="slug") 
  csv_name = fields.Field(column_name="name", attribute="name") 
  csv_delete = fields.Field(column_name="delete") #列名はdelete(モデルにはない仮想列)

  class Meta:
    model = Tag #対象となるモデルを指定
    import_id_fields = ("csv_slug",) #既存更新の突合キー。クラス属性名で指定
    fields = ("csv_slug", "csv_name", "csv_delete")  #CSV入出力時の列。クラス属性名で指定
    export_order = ("csv_slug", "csv_name", "csv_delete")  #CSV出力時の列の順番。クラス属性名で指定
    skip_unchanged = True #Trueのとき、既存レコード有の場合、更新せずスキップ
    report_skipped = True #インポートのレポートに「スキップされた行」を表示するかどうか。

  #エクスポート時、「delete」列の値を指定して出す
  #この関数を定義しない場合でも空になる。
  def dehydrate_csv_delete(self, obj): #dehydrate_クラス属性名でcsvの"フィールド名"列の出力時の値の設定する関数
    return ""
  
  #行取り込み前の前処理(前後の空白除去)
  def before_import_row(self, row, **kwargs):
    for k in ("slug", "name", "delete"):
      if k in row and isinstance(row[k], str):
        row[k] = row[k].strip()

    if not row.get("slug"):
      raise ValueError("slugは必須です。空ではインポートできません")
    if not row.get("name"):
      raise ValueError("nameは必須です。空ではインポートできません")

    # delete列のバリデーション
    delete_val = row.get("delete", "") #deleteキーがなければ""を返す
    if delete_val not in ("", "1"): #空白か1以外ならエラーを出す
      #行インポートを失敗扱いにして止める
      raise ValueError(f"Invalid value for delete column: '{delete_val}'. Use '' or '1'.")
    
  #削除判定（django-import-export 標準フック）
  #ここがTrueを返すと、その行は削除扱いになる（Dry Run時は削除プレビュー）
  def for_delete(self, row, instance):
    #delete = 1 の場合のみ削除対象とする
    return str(row.get("delete") or "") == "1"
  
class RestaurantResource(resources.ModelResource):
  #csvの列名(column_name)とテーブルの列名(attribute)を対応させる
  csv_name = fields.Field(column_name="name", attribute="name")
  csv_categories = fields.Field(
    column_name="categories",
    attribute="categories",
    widget=widgets.ManyToManyWidget( # 特殊なWidgetを使って変換
      Category,                      # 紐付け先のモデル
      field="slug",                  # どのフィールドをキーにするか
      separator=",")                 # CSVで複数値を区切る文字
  )   
  csv_tags = fields.Field(
    column_name="tags",
    attribute="tags",
    widget=widgets.ManyToManyWidget(Tag, field="slug", separator=",")
  )
  csv_description = fields.Field(column_name="description", attribute="description")
  csv_address = fields.Field(column_name="address", attribute="address")
  csv_phone = fields.Field(column_name="phone", attribute="phone")
  csv_website = fields.Field(column_name="website", attribute="website")
  csv_is_published = fields.Field(column_name="is_published",
                                  attribute="is_published",
                                  widget=widgets.BooleanWidget(), #1/0, True/False, yes/no などを自動で解釈
                                  )
  csv_delete = fields.Field(column_name="delete")

  class Meta:#対象となるモデルを指定
    model = Restaurant
    #複合ユニークキー(name, address)。クラス属性名で指定
    import_id_fields = ("csv_name", "csv_address")
    #CSV入出力時の列。クラス属性名で指定
    fields = ("csv_name", "csv_categories", "csv_tags", "csv_description",
              "csv_address", "csv_phone", "csv_website", "csv_is_published", "csv_delete")
    export_order = fields #CSV出力時の列の順番。クラス属性名で指定
    skip_unchanged = True #Trueのとき、既存レコード有の場合、更新せずスキップ
    report_skipped = True #インポートのレポートに「スキップされた行」を表示するかどうか。

  #エクスポート時、is_publishedを1/0にする
  def dehydrate_csv_is_published(self, obj):
    return "1" if obj.is_published else "0"
  
  #エクスポート時、「delete」列の値を指定して出す
  #この関数を定義しない場合でも空になる。
  def dehydrate_csv_delete(self, obj): #dehydrate_クラス属性名でcsvの"フィールド名"列の出力時の値の設定する関数
    return ""
  
  #インポート全体の前に、既存slug集合をキャッシュ
  def before_import(self, dataset, **kwargs):
    # set にして O(1) で存在確認
    self._category_slugs = set(Category.objects.values_list("slug", flat=True))
    self._tag_slugs = set(Tag.objects.values_list("slug", flat=True))

  #行取り込み前の前処理(前後の空白除去)
  def before_import_row(self, row, **kwargs):

    for k in ("name", "categories", "tags", "description", "address",
              "phone", "website", "is_published", "delete"):
      if k in row and isinstance(row[k], str):
        row[k] = row[k].strip()
    
    #空白チェック
    if not row.get("name"):
      raise ValueError("nameは必須です。空ではインポートできません")
    if not row.get("address"):
      raise ValueError("addressは必須です。空ではインポートできません")
    if not row["categories"]:# 任意: 最低1カテゴリ必須にしたいなら
      raise ValueError("categories は最低1つ以上の slug を指定してください")
    
    # delete列のバリデーション
    delete_val = row.get("delete", "") #deleteキーがなければ""を返す
    if delete_val not in ("", "1"): #空白か1以外ならエラーを出す
      #行インポートを失敗扱いにして止める
      raise ValueError(f"Invalid value for delete column: '{delete_val}'. Use '' or '1'.")
    
    #categories / tags 正規化
    def _normalize_slugs(s):
      if not s:
        return ""
      parts = [p.strip() for p in s.split(",")] # カンマで分割し、前後のスペースを除去
      parts = [p for p in parts if p] # 空文字の要素（,, が続いた場合など）を除外
      parts = list(dict.fromkeys(parts)) # dict.fromkeys で重複を削除しつつ順序を保持
      return ",".join(parts) # 再びカンマ区切り文字列に戻す
    
    # 正規化をcategories列とtags列に適用
    row["categories"] = _normalize_slugs(row.get("categories", ""))
    row["tags"] = _normalize_slugs(row.get("tags", ""))
    
    #同名の店舗があって、かつ住所が違うcsv行があるとエラーを出す
    existing = Restaurant.objects.filter(name=row.get("name")).first()
    if existing and row.get("address") and row["address"] != existing.address:
      raise ValueError("住所変更はcsvではできません。画面から変更してください。")

    #category,tagが存在するがチェック
    # before_importフック未実行時の保険として実行する。
    if not hasattr(self, "_category_slugs"):
        self._category_slugs = set(Category.objects.values_list("slug", flat=True))
    if not hasattr(self, "_tag_slugs"):
        self._tag_slugs = set(Tag.objects.values_list("slug", flat=True))

    unknown_cats = []
    if row["categories"]:
      for s in row["categories"].split(","):
        if s not in self._category_slugs:
          unknown_cats.append(s)

    unknown_tags = []
    if row["tags"]:
      for s in row["tags"].split(","):
        if s not in self._tag_slugs:
          unknown_tags.append(s)

    # どちらか未知のslugがあれば、その場で行エラー（Dry Runでも即検出）
    msgs = []
    if unknown_cats:
        msgs.append(f"未知のカテゴリslug: {', '.join(unknown_cats)}")
    if unknown_tags:
        msgs.append(f"未知のタグslug: {', '.join(unknown_tags)}")
    if msgs:
        raise ValueError(" / ".join(msgs))

  #削除判定（django-import-export 標準フック）
  #ここがTrueを返すと、その行は削除扱いになる（Dry Run時は削除プレビュー）
  def for_delete(self, row, instance):
    #delete = 1 の場合のみ削除対象とする
    return str(row.get("delete") or "") == "1"

# --- 曜日変換用 Widget ---
class WeekdayWidget(widgets.Widget):
  labels = ["月", "火", "水", "木", "金", "土", "日"]
  mapping = {label: i for i, label in enumerate(labels)}

  def clean(self, value, row=None, *args, **kwargs):
    """CSV → DB (文字列→数値)"""
    if value in self.mapping:
      return self.mapping[value]
    raise ValueError(f"曜日は {','.join(self.labels)} のいずれかで指定してください: {value}")

  def render(self, value, obj=None):
    """DB → CSV (数値→文字列)"""
    try:
      return self.labels[int(value)]
    except (ValueError, IndexError, TypeError):
      return ""

class BusinessHourResource(resources.ModelResource):
  csv_restaurant = fields.Field(
    column_name="restaurant",
    attribute  ="restaurant",
    widget=widgets.ForeignKeyWidget(Restaurant, "name") # CSV上の文字列⇔Restaurantオブジェクト の変換ルール
  )
  csv_weekday = fields.Field(column_name="weekday",
    attribute="weekday",
    widget=WeekdayWidget() #曜日変換
  )
  csv_open_time = fields.Field(
    column_name="open_time",
    attribute="open_time",
    widget=widgets.TimeWidget(format="%H:%M") #時刻データの変換
  )
  csv_close_time = fields.Field(
    column_name="close_time",
    attribute="close_time",
    widget=widgets.TimeWidget(format="%H:%M") #時刻データの変換
  )
  csv_is_closed = fields.Field(
    column_name="is_closed",
    attribute="is_closed",
    widget=widgets.BooleanWidget(),  # 1/0, True/False, yes/no を解釈
  )
  csv_delete = fields.Field(column_name="delete")

  class Meta:
    model = BusinessHour
    import_id_fields = ("csv_restaurant", "csv_weekday")  # 同一店舗+曜日 が一意
    fields = ("csv_restaurant", "csv_weekday", "csv_open_time", "csv_close_time",
              "csv_is_closed", "csv_delete")
    export_order = fields
    skip_unchanged = True
    report_skipped = True
  
  # エクスポート時
  def dehydrate_csv_is_closed(self, obj):
    return "1" if obj.is_closed else "0"

  def dehydrate_csv_delete(self, obj):
    return ""
  
  #Restaurantモデルから、店舗名一覧を取得
  def before_import(self, dataset, **kwargs):
    # 店舗名のキャッシュ
    self._restaurant_names = set(Restaurant.objects.values_list("name", flat=True))
  
  # 行取込前のバリデーション
  def before_import_row(self, row, **kwargs):
    #空白除去
    for k in ("restaurant", "weekday", "open_time", "close_time", "is_closed", "delete"):
      if k in row and isinstance(row[k], str):
        row[k] = row[k].strip()

    # 店舗必須チェック
    if not row.get("restaurant"):
      raise ValueError("restaurantは必須です")
    
    # 店舗名存在チェック
    if not hasattr(self, "_restaurant_names"):
      self._restaurant_names = set(Restaurant.objects.values_list("name", flat=True))
    if row["restaurant"] not in self._restaurant_names:
      raise ValueError(f"未知の店舗名です: {row['restaurant']}")

    # delete列のチェック
    delete_val = row.get("delete", "")
    if delete_val not in ("", "1"):
      raise ValueError(f"Invalid value for delete column: '{delete_val}'. Use '' or '1'.")
    
  #削除判定（django-import-export 標準フック）
  #ここがTrueを返すと、その行は削除扱いになる（Dry Run時は削除プレビュー）
  def for_delete(self, row, instance):
    return str(row.get("delete") or "") == "1"
