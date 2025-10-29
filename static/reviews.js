// static/reviews.js

// --- CSRF ---
function getCookie(name) {
  const value = `; ${document.cookie}`;
  const parts = value.split(`; ${name}=`);
  if (parts.length === 2) return decodeURIComponent(parts.pop().split(";").shift());
}
const csrftoken = getCookie("csrftoken");

// --- Like ---
async function handleLikeClick(e) {
  const btn = e.currentTarget;
  const url = btn.dataset.likeUrl;
  const id = btn.dataset.reviewId;

  try {
    const res = await fetch(url, {
      method: "POST",
      headers: {
        "X-CSRFToken": csrftoken,
        "X-Requested-With": "XMLHttpRequest",
      },
    });

    if (res.status === 401) {
      // 未ログイン（ビューが将来401を返す場合に備えて）
      window.location.href = "/accounts/login/?next=" + encodeURIComponent(location.pathname);
      return;
    }

    const data = await res.json();
    if (!data.ok) {
      alert(data.error || "エラーが発生しました");
      return;
    }

    // カウント反映
    const span = document.getElementById(`like-count-${id}`);
    if (span) span.textContent = data.like_count;

    // ボタンの見た目を軽く切り替え（任意）
    btn.classList.toggle("text-decoration-underline", data.liked === true);
  } catch (err) {
    console.error(err);
    alert("通信に失敗しました。時間をおいて再度お試しください。");
  }
}

// --- Report ---
async function handleReportClick(e) {
  const btn = e.currentTarget;
  const url = btn.dataset.reportUrl;
  const id = btn.dataset.reviewId;

  const reason = window.prompt("通報理由を入力してください（最大500文字）");
  if (reason === null) return; // キャンセル
  if (reason.trim() === "") {
    alert("通報理由を入力してください。");
    return;
  }

  try {
    const form = new FormData();
    form.append("reason", reason);

    const res = await fetch(url, {
      method: "POST",
      headers: { "X-CSRFToken": csrftoken, "X-Requested-With": "XMLHttpRequest" },
      body: form,
    });

    const data = await res.json();
    if (!data.ok) {
      alert(data.error || "通報に失敗しました。");
      return;
    }

    // カウント反映
    const span = document.getElementById(`report-count-${id}`);
    if (span) span.textContent = data.report_count;

    alert(data.message || "通報を送信しました。");
  } catch (err) {
    console.error(err);
    alert("通信に失敗しました。時間をおいて再度お試しください。");
  }
}

// --- 初期化 ---
document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll(".js-like-btn").forEach((b) => b.addEventListener("click", handleLikeClick));
  document.querySelectorAll(".js-report-btn").forEach((b) => b.addEventListener("click", handleReportClick));
});
