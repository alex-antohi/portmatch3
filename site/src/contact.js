// Contact address for the closing «write to us» band. It comes from the build environment
// (VITE_CONTACT_EMAIL, for example in site/.env.local, which git ignores), never from the data files.
// Without it, the pages show no contact band.
const raw = (import.meta.env.VITE_CONTACT_EMAIL ?? "").trim();

export const CONTACT_EMAIL = /^[^\s@<>"]+@[^\s@<>"]+\.[a-z]{2,}$/i.test(raw) ? raw : "";
