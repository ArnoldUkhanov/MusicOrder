const el = id => document.getElementById(id);
const reasons = { RATE: "Частота отличается от брифа", CHANNELS: "Число каналов отличается от брифа", BITS: "Разрядность отличается от брифа", DURATION: "Длительность за пределами допуска" };
let order;
let previewUrl;
function node(tag, value, cls) {
  const item = document.createElement(tag);
  item.textContent = value;
  if (cls) item.className = cls;
  return item;
}
function render(data) {
  order = data;
  el("title").textContent = data.title;
  el("client").textContent = data.client;
  el("brief").replaceChildren();
  const values = [data.requirements[0].toLocaleString("ru-RU") + " Гц", data.requirements[1] + " канала", data.requirements[2] + " бит", data.requirements[3] + " с ±10 мс"];
  ["Частота", "Каналы", "Разрядность", "Длительность"].forEach((label, index) => {
    const box = node("div", "", "metric");
    box.append(node("span", label), node("strong", values[index]));
    el("brief").append(box);
  });
  el("versions").replaceChildren();
  data.versions.forEach(v => {
    const section = node("article", "", "version");
    const top = node("div", "", "version-title");
    top.append(node("strong", "v" + v.version + " · " + v.filename),
      node("span", v.codes.length ? "На исправление" : "PASS", "badge " + (v.codes.length ? "error" : "success")));
    section.append(top, node("p", v.rate + " Гц / " + v.channels + " кан. / " + v.bits + " бит / " + (v.frames / v.rate).toFixed(6) + " с", "data"));
    for (const code of v.codes) section.append(node("p", code + ": " + reasons[code], "reason"));
    if (!v.codes.length) section.append(node("p", "Готово к прослушиванию заказчиком.", "muted"));
    el("versions").append(section);
  });
  el("version").value = Math.max(0, ...data.versions.map(v => v.version)) + 1;
}
el("file").addEventListener("change", () => {
  if (previewUrl) URL.revokeObjectURL(previewUrl);
  const selected = el("file").files[0];
  el("preview").hidden = !selected;
  if (selected) {
    previewUrl = URL.createObjectURL(selected);
    el("preview").src = previewUrl;
  }
});
el("submission").addEventListener("submit", async event => {
  event.preventDefault();
  el("submit").disabled = true;
  el("result").textContent = "Проверка…";
  try {
    const file = el("file").files[0];
    const response = await fetch("api/revision", { method:"POST", headers: {
      "Content-Type":"application/octet-stream", "X-Version":el("version").value, "X-Filename":encodeURIComponent(file.name)
    }, body:file });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error);
    render(data.order);
    el("result").textContent = data.codes.length ? data.codes.join(", ") + " - возврат на исправление" : "PASS - техническая проверка пройдена";
  } catch (error) {
    el("result").textContent = error.message;
  } finally { el("submit").disabled = false; }
});
el("download").addEventListener("click", () => {
  if (!order) return;
  const url = URL.createObjectURL(new Blob([order.passport], {type:"text/plain;charset=utf-8"}));
  const link = document.createElement("a");
  link.href = url; link.download = "order-229.txt"; link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});
(async () => {
  try {
    const response = await fetch("api/order");
    if (!response.ok) throw new Error("Сервер недоступен");
    render(await response.json());
  } catch (error) {
    try {
      const example = await fetch("example.json");
      if (!example.ok) throw new Error("Снимок заказа недоступен");
      render(await example.json());
      el("mode").textContent = "Демонстрационная карточка";
      el("help").textContent = "Для регистрации собственных WAV запустите локальный сервер по README.";
      el("submission").hidden = true;
    } catch (fallbackError) {
      el("result").textContent = fallbackError.message;
      el("submit").disabled = true;
    }
  }
})();
