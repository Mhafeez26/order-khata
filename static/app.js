const form = document.querySelector("#form");
const list = document.querySelector("#list");
const error = document.querySelector("#error");
let orders = [];
let filter = "open";

const day = (offset = 0) => {
  const d = new Date();
  d.setDate(d.getDate() + offset);
  return d.toLocaleDateString("en-CA");
};

const el = (tag, text, props = {}) => Object.assign(document.createElement(tag), { textContent: text, ...props });

async function load() {
  orders = await (await fetch("/api/orders")).json();
  render();
}

async function send(url, data) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  error.textContent = res.ok ? "" : (await res.json()).error;
  if (res.ok) await load();
  return res.ok;
}

function whatsapp(o) {
  const phone = o.phone.replace(/\D/g, "").replace(/^0/, "92");
  const text = `Assalam o alaikum ${o.name}, aap ka order (${o.item}) ${o.due} ke liye hai. Baqaya: Rs ${o.price - o.paid}.`;
  return `https://wa.me/${phone}?text=${encodeURIComponent(text)}`;
}

function card(o) {
  const li = el("li", "", { className: !o.done && o.due < day() ? "late" : "" });
  const actions = el("div", "", { className: "actions" });
  const action = (label, url) => actions.append(el("button", label, { onclick: () => send(url, { id: o.id }) }));
  if (o.phone) actions.append(el("a", "WhatsApp reminder", { className: "btn", href: whatsapp(o), target: "_blank", rel: "noopener" }));
  if (o.paid < o.price) action("Paisay mil gaye", "/api/paid");
  if (!o.done) action("Order mukammal", "/api/done");
  actions.append(el("button", "Delete", {
    onclick: (e) => {
      if (e.target.textContent === "Delete") e.target.textContent = "Pakka delete?";
      else send("/api/delete", { id: o.id });
    },
  }));
  li.append(el("strong", `${o.name}: ${o.item}`), el("span", `Delivery ${o.due}, baqaya Rs ${o.price - o.paid}`), actions);
  return li;
}

function render() {
  const total = orders.reduce((sum, o) => sum + o.price - o.paid, 0);
  document.querySelector("#due-total").textContent = `Rs ${total.toLocaleString()}`;
  const shown = orders.filter((o) =>
    filter === "done" ? o.done : !o.done && (filter === "open" || (o.due >= day() && o.due <= day(1))));
  list.replaceChildren(...(shown.length ? shown.map(card) : [el("li", "Yahan koi order nahi.")]));
}

form.onsubmit = async (e) => {
  e.preventDefault();
  if (await send("/api/orders", Object.fromEntries(new FormData(form)))) form.reset();
};

document.querySelectorAll("nav button").forEach((b) => {
  b.onclick = () => {
    filter = b.dataset.filter;
    document.querySelector("nav .active").classList.remove("active");
    b.classList.add("active");
    render();
  };
});

load();
