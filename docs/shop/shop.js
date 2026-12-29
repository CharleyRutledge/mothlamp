const pounds = (amount) => `£${amount.toFixed(2)}`;
const basket = () => JSON.parse(localStorage.getItem("basket") || "{}");
const find = (id) => document.getElementById(id);

const lamp = (color) => `
  <svg viewBox="0 0 60 96" aria-hidden="true">
    <path d="M18 22 Q30 -8 42 22" fill="none" stroke="#6b5a45" stroke-width="3"/>
    <rect x="16" y="22" width="28" height="7" rx="2" fill="#6b5a45"/>
    <path d="M18 30 Q6 52 18 74 H42 Q54 52 42 30 Z" fill="${color}" stroke="#6b5a45" stroke-width="2"/>
    <path d="M30 42 Q41 58 30 66 Q19 58 30 42" fill="#f59e0b"/>
    <rect x="12" y="74" width="36" height="14" rx="3" fill="#6b5a45"/>
  </svg>`;

function save(items) {
  localStorage.setItem("basket", JSON.stringify(items));
  count();
}

function count() {
  const items = Object.values(basket()).reduce((sum, quantity) => sum + quantity, 0);
  find("count").textContent = `Basket (${items})`;
}

function add(product) {
  const items = basket();
  items[product.id] = (items[product.id] || 0) + 1;
  save(items);
  find("notice").textContent = `${product.name} added to your basket.`;
}

function show(products) {
  find("goods").replaceChildren(
    ...products.map((product) => {
      const card = document.createElement("article");
      card.innerHTML = `${lamp(product.color)}<h2>${product.name}</h2><p>${pounds(product.price)}</p>`;
      const button = document.createElement("button");
      button.textContent = `Add ${product.name} to basket`;
      button.addEventListener("click", () => add(product));
      card.append(button);
      return card;
    }),
  );
  if (!products.length) find("goods").textContent = "No lamps match your search.";
}

function showShop(products) {
  show(products);
  find("search").addEventListener("submit", (event) => {
    event.preventDefault();
    const words = find("words").value.trim();
    show(products.filter((product) => product.name.includes(words)));
  });
}

function showBasket(products) {
  const items = basket();
  const chosen = products.filter((product) => items[product.id]);
  find("empty").hidden = chosen.length > 0;
  find("filled").hidden = chosen.length === 0;
  find("lines").replaceChildren(
    ...chosen.map((product) => {
      const row = document.createElement("tr");
      const quantity = items[product.id];
      row.innerHTML = `<td>${product.name}</td><td>${pounds(product.price)}</td>
        <td><input type="number" min="1" value="${quantity}" aria-label="Quantity of ${product.name}"></td>
        <td>${pounds(product.price * quantity)}</td><td><button>Remove ${product.name}</button></td>`;
      row.querySelector("input").addEventListener("change", (event) => {
        save({ ...basket(), [product.id]: Math.max(1, Number(event.target.value)) });
        showBasket(products);
      });
      row.querySelector("button").addEventListener("click", () => {
        const left = basket();
        delete left[product.id];
        save(left);
        showBasket(products);
      });
      return row;
    }),
  );
  const total = chosen.reduce((sum, product) => sum + product.price, 0);
  find("total").textContent = `Total: ${pounds(total)}`;
}

async function showDelivery() {
  const response = await fetch("delivery.json");
  const times = await response.json();
  find("times").textContent = times.message;
}

function showContact() {
  find("contact").addEventListener("submit", (event) => {
    event.preventDefault();
    find("contact").hidden = true;
    find("notice").textContent = "Thank you. Your message has been sent.";
  });
}

async function start() {
  count();
  const page = document.body.dataset.page;
  if (page === "contact") return showContact();
  if (page === "delivery") return showDelivery();
  const products = await (await fetch("lamps.json")).json();
  return page === "basket" ? showBasket(products) : showShop(products);
}

start();
