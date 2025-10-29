// static/favorites.js
document.addEventListener("DOMContentLoaded", () => {
  // 共通：結果に応じてハートの見た目を切り替える
  function updateHeart(form, isFavorited) {
    const button = form.querySelector("button");
    if (!button) return;
    if (isFavorited) {
      button.className = "btn btn-sm btn-fav-on";
      button.innerHTML = `<i class="fa-solid fa-heart"></i>`;
    } else {
      button.className = "btn btn-sm btn-fav-off";
      button.innerHTML = `<i class="fa-regular fa-heart"></i>`;
    }
  }

  // 共通：Ajax送信（403時は有料誘導）
  async function postToggle(form) {
    const url = form.action;
    const csrftoken = form.querySelector("[name=csrfmiddlewaretoken]")?.value;

    try {
      const res = await fetch(url, {
        method: "POST",
        headers: {
          "X-CSRFToken": csrftoken || "",
          "X-Requested-With": "XMLHttpRequest",
          "Accept": "application/json",
        },
      });

      // 有料限定ブロック（@paid_required）
      if (res.status === 403) {
        const data = await res.json().catch(() => ({}));
        alert(data.message || "この機能は有料会員限定です。");
        if (data.redirect_url) location.href = data.redirect_url;
        return;
      }

      if (!res.ok) {
        alert("エラーが発生しました。時間をおいて再度お試しください。");
        return;
      }

      const data = await res.json();
      updateHeart(form, data.is_favorited);

      // 詳細ページ用のメッセージ表示があれば更新
      const msgBox = document.getElementById("favorite-message");
      if (msgBox && data.message) msgBox.textContent = data.message;
    } catch (err) {
      console.error(err);
      alert("通信に失敗しました。時間をおいて再度お試しください。");
    }
  }

  // 店舗詳細ページ用（既存の .favorite-form）
  const detailForm = document.querySelector(".favorite-form");
  if (detailForm) {
    detailForm.addEventListener("submit", (e) => {
      e.preventDefault();
      postToggle(detailForm);
    });
  }

  // 一覧カード／マイページ共通（.favorite-toggle-form）
  document.querySelectorAll(".favorite-toggle-form").forEach((form) => {
    form.addEventListener("submit", (e) => {
      e.preventDefault();
      postToggle(form);
    });
  });
});
