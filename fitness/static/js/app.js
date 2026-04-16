console.log("APP JS LOADED");

(function () {
  function getCookie(name) {
    const value = `; ${document.cookie}`;
    const parts = value.split(`; ${name}=`);
    if (parts.length === 2) return parts.pop().split(";").shift();
    return null;
  }

  function getCSRFToken() {
    return getCookie("csrftoken");
  }

  const isAuth = !!window.__IS_AUTH__; // из base.html
  const toastEl = document.getElementById("toast");
  const cartBadge = document.getElementById("cartBadge");

  function toast(message) {
    if (!toastEl) return;
    toastEl.textContent = message;
    toastEl.classList.add("is-visible");
    window.clearTimeout(toastEl.__t);
    toastEl.__t = window.setTimeout(
      () => toastEl.classList.remove("is-visible"),
      1800,
    );
  }

  function renderStars(el) {
    const rating = parseFloat(el.dataset.rating || "0");
    const full = Math.floor(rating);
    const half = rating - full >= 0.5 ? 1 : 0;
    const empty = 5 - full - half;
    el.textContent = "★".repeat(full) + (half ? "☆" : "") + "✩".repeat(empty);
  }

  document.querySelectorAll(".stars").forEach(renderStars);

  async function postJSON(url, payload) {
    const csrf = getCSRFToken();
    const res = await fetch(url, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": csrf || "",
        "X-Requested-With": "XMLHttpRequest",
      },
      body: JSON.stringify(payload),
      credentials: "same-origin",
    });

    const data = await res.json().catch(() => ({}));
    if (!res.ok || !data.ok) {
      const msg =
        data && data.error ? data.error : `Request failed (${res.status})`;
      throw new Error(msg);
    }
    return data;
  }

  document.addEventListener("click", async (e) => {
  const addCartBtn = e.target.closest(".js-add-cart");
  const wishlistBtn = e.target.closest(".js-wishlist");

  if (!addCartBtn && !wishlistBtn) return;

  const card = e.target.closest("[data-product-id]");
  if (!card) return;

  const productId = parseInt(card.dataset.productId, 10);

  try {
    if (addCartBtn) {
      addCartBtn.disabled = true;
      addCartBtn.textContent = "Adding...";

      const data = await postJSON("/api/cart/add/", { product_id: productId });

      if (cartBadge && typeof data.cart_count === "number") {
        cartBadge.textContent = String(data.cart_count);
      }

      toast("Added to cart");
      addCartBtn.textContent = "Buy";
      addCartBtn.disabled = false;
    }

    if (wishlistBtn) {
      const data = await postJSON("/api/wishlist/toggle/", { product_id: productId });

      const inWishlist = !!data.in_wishlist;
      wishlistBtn.dataset.inWishlist = inWishlist ? "1" : "0";
      wishlistBtn.setAttribute("aria-pressed", inWishlist ? "true" : "false");
      wishlistBtn.textContent = inWishlist ? "♥ Wishlisted" : "♡ Wishlist";

      const wishlistBadge = document.getElementById("wishlistBadge");
      if (wishlistBadge && typeof data.wishlist_count === "number") {
        wishlistBadge.textContent = String(data.wishlist_count);
      }

      toast(inWishlist ? "Added to wishlist" : "Removed from wishlist");
    }
  } catch (err) {
    toast(err.message || "Something went wrong");
    if (addCartBtn) {
      addCartBtn.disabled = false;
      addCartBtn.textContent = "Buy";
    }
    console.error(err);
  }
});

  const searchInput = document.getElementById("searchInput");
  const dropdown = document.getElementById("searchDropdown");
  let searchTimer = null;

  async function searchSuggest(q) {
    const res = await fetch(`/api/search/?q=${encodeURIComponent(q)}`, {
      credentials: "same-origin",
    });
    const data = await res.json().catch(() => ({ ok: true, results: [] }));
    return data.results || [];
  }

  function hideDropdown() {
    if (!dropdown) return;
    dropdown.hidden = true;
    dropdown.innerHTML = "";
  }

  function escapeHtml(str) {
    return String(str).replace(
      /[&<>"']/g,
      (m) =>
        ({
          "&": "&amp;",
          "<": "&lt;",
          ">": "&gt;",
          '"': "&quot;",
          "'": "&#039;",
        })[m],
    );
  }

  function showDropdown(items) {
    if (!dropdown) return;
    if (!items.length) return hideDropdown();
    dropdown.innerHTML = items
      .map(
        (x) =>
          `<div class="search__item" data-id="${x.id}">${escapeHtml(x.title)}</div>`,
      )
      .join("");
    dropdown.hidden = false;
  }

  if (searchInput) {
    searchInput.addEventListener("input", () => {
      const q = searchInput.value.trim();
      window.clearTimeout(searchTimer);
      if (!q || q.length < 2) return hideDropdown();

      searchTimer = window.setTimeout(async () => {
        const items = await searchSuggest(q);
        showDropdown(items);
      }, 200);
    });

    document.addEventListener("click", (e) => {
      if (!dropdown || dropdown.hidden) return;
      if (e.target.closest("#searchForm")) return;
      hideDropdown();
    });
  }

  if (dropdown) {
    dropdown.addEventListener("click", (e) => {
      const item = e.target.closest(".search__item");
      if (!item) return;
      const title = item.textContent.trim();
      hideDropdown();
      window.location.href = `/catalog/?q=${encodeURIComponent(title)}`;
    });
  }

  async function updateItem(itemId, productId, quantity, row) {
    const data = await postJSON("/api/cart/update/", {
      item_id: itemId,
      product_id: productId,
      quantity: Number(quantity),
    });

    const lineTotalEl = row.querySelector(".js-line-total");
    const totalEl = document.getElementById("cartTotal");

    if (lineTotalEl && data.line_total != null) {
      lineTotalEl.textContent = Number(data.line_total).toFixed(2);
    }
    if (totalEl && data.total != null) {
      totalEl.textContent = Number(data.total).toFixed(2);
    }
    if (cartBadge && typeof data.cart_count === "number") {
      cartBadge.textContent = String(data.cart_count);
    }
  }

  async function removeItem(itemId, productId, row) {
    const data = await postJSON("/api/cart/remove/", {
      item_id: itemId,
      product_id: productId,
    });

    row.remove();

    const totalEl = document.getElementById("cartTotal");
    if (totalEl && data.total != null) {
      totalEl.textContent = Number(data.total).toFixed(2);
    }
    if (cartBadge && typeof data.cart_count === "number") {
      cartBadge.textContent = String(data.cart_count);
    }

    if (!document.querySelector(".cart__row")) {
      window.location.reload();
    }
  }



  document.addEventListener("click", async (e) => {
    const row = e.target.closest(".cart__row");
    if (!row) return;

    const incBtn = e.target.closest(".js-increase");
    const decBtn = e.target.closest(".js-decrease");
    const removeBtn = e.target.closest(".js-remove");

    if (!incBtn && !decBtn && !removeBtn) return;

    const itemId = row.dataset.itemId;
    const productId = parseInt(row.dataset.productId || "0", 10);
    const stock = parseInt(row.dataset.stock || "0", 10);
    const input = row.querySelector(".qty-input");
    if (!input) return;

    let current = parseInt(input.value || "1", 10);

    try {
      if (incBtn) {
        if (stock && current >= stock) {
          toast(`Only ${stock} items available`);
          return;
        }
        const next = current + 1;
        input.value = next;
        await updateItem(itemId, productId, next, row);
        return;
      }

      if (decBtn) {
        if (current <= 1) return;
        const next = current - 1;
        input.value = next;
        await updateItem(itemId, productId, next, row);
        return;
      }

      if (removeBtn) {
        await removeItem(itemId, productId, row);
      }
    } catch (err) {
      console.error(err);
      toast(err.message || "Action failed");
    }
  });

  document.addEventListener("input", (e) => {
    const el = e.target.closest('input[name="phone"]');
    if (!el) return;
    el.value = el.value.replace(/[^\d+]/g, "");
  });

  document.addEventListener("change", async (e) => {
    const input = e.target.closest(".qty-input");
    if (!input) return;

    const row = input.closest(".cart__row");
    const itemId = row.dataset.itemId;
    const productId = parseInt(row.dataset.productId || "0", 10);
    const stock = parseInt(row.dataset.stock || "0", 10);

    let value = parseInt(input.value || "1", 10);
    if (value < 1) value = 1;
    if (stock && value > stock) {
      value = stock;
      toast(`Only ${stock} items available`);
    }

    input.value = value;
    await updateItem(itemId, productId, value, row);
  });

  document.addEventListener("click", async (e) => {
    const removeBtn = e.target.closest(".js-remove-wishlist");
    if (!removeBtn) return;

    const itemId = removeBtn.dataset.itemId;
    const card = removeBtn.closest(".card");
    if (!itemId || !card) return;

    try {
      const data = await postJSON("/api/wishlist/toggle/", {
        product_id: card.dataset.productId,
      });

      card.remove();

      if (!document.querySelector(".wishlist-grid .card")) {
        window.location.reload();
      }
    } catch (err) {
      console.error("wishlist remove error", err);
      toast("Failed to remove from wishlist");
    }
  });
})();

(function initCheckoutUI(){
  const cardBox = document.getElementById("cardFields");
  if (!cardBox) return;

  const cardNumber = cardBox.querySelector('input[name="card_number"]');
  const cardExp = cardBox.querySelector('input[name="card_exp"]');
  const cardCvc = cardBox.querySelector('input[name="card_cvc"]');

  const paymentRadios = document.querySelectorAll('input[name="payment_method"]');

  // helpful input hints
  if (cardNumber) cardNumber.setAttribute("inputmode", "numeric");
  if (cardNumber) cardNumber.setAttribute("pattern", "\\d{16}");
  if (cardExp) cardExp.setAttribute("placeholder", "MM/YY");
  if (cardExp) cardExp.setAttribute("pattern", "(0[1-9]|1[0-2])\\/\\d{2}");
  if (cardCvc) cardCvc.setAttribute("inputmode", "numeric");
  if (cardCvc) cardCvc.setAttribute("pattern", "\\d{3,4}");

  function setCardRequired(on){
    [cardNumber, cardExp, cardCvc].forEach((el) => {
      if (!el) return;
      if (on) el.setAttribute("required", "required");
      else el.removeAttribute("required");
    });
  }

  function refresh(){
    const selected = document.querySelector('input[name="payment_method"]:checked');
    const isCard = selected && selected.value === "card";

    cardBox.hidden = !isCard;
    setCardRequired(!!isCard);
  }

  paymentRadios.forEach(r => r.addEventListener("change", refresh));
  refresh();
})();

(function () {
  var btn = document.getElementById("themeToggle");
  if (!btn) return;
  btn.addEventListener("click", function () {
    var isLight = document.documentElement.getAttribute("data-theme") === "light";
    var next = isLight ? "dark" : "light";
    document.documentElement.setAttribute("data-theme", next);
    localStorage.setItem("theme", next);
  });
})();
