// Method page demo: a made-up product page that the visitor steps through, like our robot does.
// It holds no data and no market words: the page and the three pieces of information are placeholders.
import { h } from "../lib/dom.js";

const INFOS = [
  { id: "a", label: "Diametrul", place: "spec", where: "găsit în tabelul de specificații" },
  { id: "b", label: "Lungimea", place: "title", where: "găsită doar în titlu" },
  { id: "c", label: "Materialul", place: null, where: "nu am găsit-o: rămâne necunoscută" },
];

const STEPS = [
  {
    button: "Citește pagina",
    title: "1. Citim pagina",
    text: "Robotul cere pagina o singură dată, ca un vizitator. Doar citește: fără coș, formulare sau conturi.",
    chips: ["Doar citire", "Respectă robots.txt", "Fără CAPTCHA sau conturi"],
  },
  {
    button: "Află tipul de produs",
    title: "2. Aflăm tipul de produs",
    text: "Tipul de produs spune ce informații trebuie să aibă pagina. Dacă nu îl aflăm, produsul nu intră în calcul.",
  },
  {
    button: "Caută informațiile",
    title: "3. Căutăm fiecare informație",
    text: "Căutăm în tabel, în titlu și în descriere. Ce nu găsim rămâne necunoscut. Nu ghicim nicio valoare.",
  },
  {
    button: "Numără ce lipsește",
    title: "4. Numărăm ce lipsește",
    text: "Pe această pagină lipsește 1 din 3 informații. Facem la fel pentru fiecare produs din fiecare magazin, apoi adunăm.",
  },
];

const reduced = () => window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

export function methodDemo() {
  let step = -1; // -1: not started; 0..3: the step shown; done after 3
  let run = 0; // a newer click cancels the running animation
  const wait = (ms, id) => new Promise((ok) => setTimeout(() => ok(id === run && root.isConnected), reduced() ? 0 : ms));

  // ---- the made-up product page ----
  const tag = h("span", { class: "pg__tag" }, "Tipul de produs: aflat");
  const title = h("div", { class: "pg__title", "data-place": "title" }, h("i"), h("i", { class: "short" }));
  const specRows = [0, 1, 2].map((i) => h("div", { class: "pg__row", "data-place": i === 1 ? "spec" : "" }, h("i"), h("i")));
  const desc = h("div", { class: "pg__desc", "data-place": "desc" }, h("i"), h("i"), h("i", { class: "short" }));
  const scan = h("span", { class: "pg__scan", "aria-hidden": "true" });
  const page = h(
    "div",
    { class: "pg", "aria-hidden": "true" },
    h("div", { class: "pg__bar" }, h("span", { class: "pg__dots" }, h("i"), h("i"), h("i")), h("span", { class: "pg__addr" }, "pagina unui produs")),
    h("div", { class: "pg__body" }, h("div", { class: "pg__img" }), h("div", { class: "pg__main" }, tag, title, h("div", { class: "pg__spec" }, specRows), desc)),
    scan,
  );

  // ---- the panel ----
  const progress = h(
    "ol",
    { class: "demo__steps" },
    STEPS.map((s, i) => h("li", { "data-i": i }, h("span", { class: "demo__n" }, String(i + 1)), s.title.replace(/^\d\.\s*/, ""))),
  );
  const log = h("div", { class: "demo__log", "aria-live": "polite" });
  const checks = h(
    "ul",
    { class: "demo__checks" },
    INFOS.map((x) => h("li", { "data-id": x.id }, h("i", { class: "demo__cell", "aria-hidden": "true" }), h("span", { class: "demo__label" }, x.label), h("span", { class: "demo__where" }, "…"))),
  );
  const go = h("button", { type: "button", class: "button demo__go", onclick: () => next() }, "Pornește robotul");
  const root = h(
    "div",
    { class: "demo", "data-step": "-1" },
    h("div", { class: "demo__stage" }, page),
    h("div", { class: "demo__panel" }, progress, log, checks, h("div", { class: "demo__actions" }, go)),
  );

  function show(i) {
    root.dataset.step = String(i);
    for (const li of progress.children) {
      const n = Number(li.dataset.i);
      li.classList.toggle("is-done", n < i);
      li.classList.toggle("is-now", n === i);
    }
    const s = STEPS[i];
    log.replaceChildren(...[h("p", { class: "demo__title" }, s.title), h("p", {}, s.text), s.chips && h("p", { class: "demo__chips" }, s.chips.map((c) => h("span", { class: "demo__chip" }, c)))].filter(Boolean));
  }

  function reset() {
    root.classList.remove("is-loaded", "is-typed", "is-scanning", "is-counted");
    for (const li of checks.children) {
      li.className = "";
      li.querySelector(".demo__where").textContent = "…";
    }
    page.querySelectorAll(".is-hit, .is-look").forEach((el) => el.classList.remove("is-hit", "is-look"));
    log.replaceChildren(h("p", {}, "Apasă butonul ca să vezi, pas cu pas, ce face robotul pe o pagină de probă."));
    for (const li of progress.children) li.classList.remove("is-done", "is-now");
  }

  async function next() {
    const id = ++run;
    if (step >= STEPS.length - 1) {
      step = -1;
      reset();
      root.dataset.step = "-1";
      go.textContent = "Pornește robotul";
      return;
    }
    step += 1;
    show(step);
    go.disabled = true;
    if (step === 0) {
      root.classList.remove("is-loaded");
      root.classList.add("is-scanning");
      if (!(await wait(1400, id))) return;
      root.classList.remove("is-scanning");
      root.classList.add("is-loaded");
    } else if (step === 1) {
      if (!(await wait(250, id))) return;
      root.classList.add("is-typed");
      if (!(await wait(500, id))) return;
    } else if (step === 2) {
      for (const x of INFOS) {
        const li = checks.querySelector(`[data-id="${x.id}"]`);
        li.className = "is-look";
        // look in every place, then mark the one that had it
        for (const el of [title, specRows[1], desc]) {
          el.classList.add("is-look");
          if (!(await wait(260, id))) return;
          el.classList.remove("is-look");
        }
        const hit = x.place === "spec" ? specRows[1] : x.place === "title" ? title : null;
        hit?.classList.add("is-hit");
        li.className = x.place ? "is-found" : "is-missing";
        li.querySelector(".demo__where").textContent = x.where;
        if (!(await wait(350, id))) return;
      }
    } else if (step === 3) {
      root.classList.add("is-counted");
      if (!(await wait(400, id))) return;
    }
    if (id !== run) return;
    go.disabled = false;
    go.textContent = step < STEPS.length - 1 ? STEPS[step + 1].button : "Din nou";
  }

  reset();
  return root;
}
