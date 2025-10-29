from django.contrib.auth import get_user_model
from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Profile

User = get_user_model()

@receiver(post_save, sender=User)
def ensure_profile(sender, instance, created, **kwargs):
    # 新規時だけ確実に作る（冪等）
    if created:
        Profile.objects.get_or_create(user=instance)

"""
1) 仕込み：アプリ起動時に「受信登録」される
apps.py の ready() で from . import signals が実行される
その瞬間、@receiver(post_save, sender=User) がデコレータの副作用で発動し、
「User が save() された直後（post_save）に ensure_profile を呼ぶ」という登録が入ります
（Django内部のシグナルディスパッチャに関数参照が格納される）

2) いつ呼ばれる？（タイムライン）
例：新規ユーザー作成（create_user() や User().save()）
INSERT 実行 → 新しい User 行がDBに作成され、pk が付きます
Djangoが post_save シグナルを同期的に送出
引数：sender=User, instance=<作られたUser>, created=True
登録済みの受信関数 ensure_profile(...) がその場で呼ばれる
→ 処理が終わるまで User.save() は戻りません（同期呼び出し）

3) 引数の意味
sender … どのモデルの保存か。ここでは User
instance … 保存されたその実体（今回のユーザー）
created … 新規作成なら True、更新保存なら False
**kwargs … 将来拡張用（update_fields などが来ることも）

4) 本体の1行：get_or_create の中で起きていること
Profile.objects.get_or_create(user=instance)
内部的には（概念的に）こう動きます：
SELECT：Profile に user=そのUser があるか検索
あればそれを返す（created=False）
なければ INSERT して作る（created=True）
ここが強い理由：
OneToOneField(user) には一意制約があるので、万一同時実行の競合が起きても
片方の INSERT はDB制約で弾かれます。Djangoはその IntegrityError を捕まえて
もう一度 SELECT し、既存レコードを返します。
→ 冪等（同じ結果に収束）で重複作成が起こらない。
つまり「新規ユーザーができた瞬間、対応する Profile を必ず1件だけ持つ」ことを保証。

5) 既存ユーザーの更新では？
created=False なので関数内は何もしません（作成は初回だけ）

6) どこで失敗しやすい？
signalsモジュールを読み込まないと登録されない
AccountsConfig.ready() で from . import signals を必ず実行
オートリロードで二重登録 → 二重実行の可能性
必要なら dispatch_uid="accounts.ensure_profile" を使って重複防止
bulk_create() はシグナルが発火しない
その場合は別途 Profile を埋めるスクリプトが必要

7) 同期性（安全に .profile を使えるか？）
post_save は同期実行なので、User.save() が戻った時点で Profile 生成も完了済み
以後は user.profile に安全にアクセスできます
（ただし同じトランザクション内で直後に参照する特殊ケースは、トランザクション分離レベル次第で見え方が変わることもありますが、通常のDjango運用では問題になりません）
"""