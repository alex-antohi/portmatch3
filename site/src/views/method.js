// The general method page. It holds no numbers: each market page shows its own settings.
import { h } from "../lib/dom.js";
import { band, ctaBand } from "./parts.js";
import { MIN_SHOPS_FOR_SPREAD } from "./market.js";
import { methodDemo } from "./demo.js";

const STEPS = [
  ["Ce informații numărăm", "Informațiile care spun dacă două produse merg împreună. De exemplu, dacă o piesă intră pe alta. Fiecare tip de produs are informațiile lui."],
  [
    "Ce înseamnă „lipsă”",
    "Nu am găsit valoarea pe pagina produsului: nici în tabelul de detalii, nici în titlu, nici în descriere. Nu ghicim valori și nu le completăm. O valoare lipsă nu spune că produsul nu este compatibil: spune doar că nu știm. O mică parte poate fi o scăpare a noastră la citire.",
  ],
  [
    "Ce produse numărăm",
    "Un produs intră în calcul când tipul lui de produs folosește informația. Un magazin intră în calcul doar dacă alte magazine din piață au acea informație des. Așa știm că se poate scrie. Pragul exact apare pe pagina fiecărei piețe.",
  ],
  [
    "Două feluri de procente",
    `Procentul principal pune la un loc produsele tuturor magazinelor. Diferențele dintre magazine numără fiecare magazin o singură dată, ca un magazin mare să nu acopere unul mic. Le arătăm doar de la ${MIN_SHOPS_FOR_SPREAD} magazine în sus.`,
  ],
  ["Piețele nu se compară direct", "Fiecare piață are alte informații și alte produse. De aceea nu facem clasamente între piețe."],
  ["Ce nu arătăm", "Nume de magazine, adrese, produse, prețuri sau rânduri pe magazin. Am citit magazinele doar pentru cercetare, fără cumpărături, formulare sau conturi."],
  ["Cât de des actualizăm", "Refacem numerele după fiecare nouă citire a unui magazin. Data actualizării apare lângă numere."],
];

export function methodView() {
  return [
    band(
      { cls: "band--dark hero hero--text", labelledby: "m-title" },
      h("nav", { class: "crumb", "aria-label": "Unde ești" }, h("a", { class: "tlink", href: "#/" }, "Piețe"), h("span", { "aria-hidden": "true" }, " / "), "Metoda"),
      h("h1", { id: "m-title", class: "page-title" }, "Cum măsurăm golurile dintr-o piață"),
      h(
        "p",
        { class: "lead" },
        "Citim paginile de produs ale mai multor magazine din aceeași piață. Pentru fiecare informație care decide compatibilitatea, numărăm produsele la care nu găsim valoarea.",
      ),
    ),
    band({ labelledby: "demo-title" }, h("h2", { id: "demo-title", class: "sec-title sec-title--solo" }, "Vezi ce face robotul, pas cu pas"), methodDemo()),
    band(
      { cls: "band--line", labelledby: "rules-title" },
      h("h2", { id: "rules-title", class: "sec-title sec-title--solo" }, "Regulile după care numărăm"),
      h("ol", { class: "steps" }, STEPS.map(([title, text]) => h("li", { class: "step" }, h("h3", { class: "step__title" }, title), h("p", {}, text)))),
    ),
    ctaBand(),
  ];
}
