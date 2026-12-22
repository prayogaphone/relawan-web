const KATEGORI = {
  skill: ["Skill", "Semua orang bisa ambil skill apa saja. Tidak ada kelas."],
  racikan: ["Racikan", "Bahan dari monster yang dipasang ke skill, 2 slot per skill. Efeknya menyesuaikan peran skill."],
  profesi: ["Profesi", "Mengubah cara skill bekerja dan memberi 1 skill khas. Pakai kartunya untuk membuka profesi itu permanen (kartunya hangus). Satu yang aktif, bisa ganti di kota. Sebelum punya profesi, status lo Pengangguran: tanpa bonus stat, modifier, atau skill khas."],
  unik: ["Gear unik", "Gear dengan efek yang mengubah aturan. Tidak bisa diubah lewat racik."],
  gear: ["Gear biasa", "Dasar semua gear non-unik. Rarity menentukan jumlah bonus acaknya."],
  affix: ["Bonus gear", "Bonus acak (affix) yang bisa muncul di gear Bagus dan Langka."],
  monster: ["Monster & bos", "Hewan dan alam Indonesia yang bermutasi karena retakan."],
  area: ["Area", "6 kota dan 37 area yang sudah bisa didatangi, berikut monster, bos, dan racikan khasnya."],
  quest: ["Quest", "Quest cerita kelima babak dan quest harian, dengan langkah dan hadiahnya."],
  daerah: ["Daerah", "38 provinsi dengan monster, bos, dan jatuhannya."],
  dungeon: ["Dungeon & raid", "Konten party sampai 5 orang."],
  barang: ["Jamu & bahan", "Barang habis pakai, bahan, dan mata uang."],
  resep: ["Resep racik", "Yang bisa dibuat di Tukang Racik."],
  rumus: ["Rumus & aturan", "Cara game menghitung damage, HP, dan pertahanan, plus aturan dasar."],
};
const URUT_ABJAD = new Set(["Kata kunci"]);
const $ = (s) => document.querySelector(s);
const rak = $("#rak"), cari = $("#cari"), saring = $("#saring"), daftar = $("#daftar"), jumlah = $("#jumlah"), keterangan = $("#keterangan");
let data = [], indeks = new Map();
let kat = "skill", pilihan = {}, proto = false;

const aman = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const taut = (s) => aman(s).replace(/\[\[([^|\]]+)\|([^\]]+)\]\]/g, '<a href="#$1">$2</a>');
const polos = (s) => s.replace(/\[\[[^|\]]+\|([^\]]+)\]\]/g, "$1");
const kata = () => cari.value.toLowerCase().split(/\s+/).filter(Boolean);
const cocokKata = (e, k) => k.every((x) => e.cari.includes(x));
const cocokSaring = (e) => (!proto || e.p !== undefined) && Object.entries(pilihan).every(([n, v]) => (e.f[n] || []).includes(v));

function labelEntri(e) {
  const f = e.f, a = [];
  for (const n of ["Babak", "Terbuka", "Peran", "Jenis", "Slot", "Pulau", "Kelompok", "Kategori", "Jalur"]) if (f[n]) a.push(f[n].join(", "));
  if (e.k === "profesi" || (e.k === "skill" && f.Wilayah)) a.unshift(f.Wilayah.join(" + "));
  if (e.k === "gear") a.push(f.Fokus[0]);
  return a.join(", ");
}

function rinci(e) {
  const baris = (d) => d.map(([n, v]) => {
    const isi = !Array.isArray(v) ? taut(v) : v.length === 1 ? taut(v[0]) : `<ul>${v.map((x) => `<li>${taut(x)}</li>`).join("")}</ul>`;
    const pendek = !Array.isArray(v) && v.length < 24;
    return `<div${pendek ? ' class="pendek"' : ""}><dt>${aman(n)}</dt><dd>${isi}</dd></div>`;
  }).join("");
  const isi = e.d.length ? `<dl>${baris(e.d)}</dl>` : "";
  const dapat = e.g ? `<p>${taut(e.g)}</p>` : "";
  if (!e.p) return (dapat && `<div class="dapat"><strong>${e.k === "monster" ? "Lokasi" : "Cara dapat"}</strong>${dapat}</div>`) + isi;
  const kini = `<div class="dapat"><strong class="kini">Di game sekarang</strong><p>${taut(e.p)}</p>${e.pd ? `<dl>${baris(e.pd)}</dl>` : ""}</div>`;
  return kini + (dapat || isi ? `<strong class="nanti">Di rancangan game penuh</strong>${dapat}${isi}` : "");
}

function buatEntri(e) {
  const d = document.createElement("details");
  d.className = "entri";
  d.id = `${e.k}/${e.id}`;
  const w = e.f.Wilayah?.length === 1 ? e.f.Wilayah[0] : e.f.Fokus?.[0] || "";
  d.innerHTML = `<summary><span class="nama ${w}">${aman(e.n)}</span><span class="label">${aman(labelEntri(e))}</span>${e.p !== undefined ? '<span class="ada">Sudah ada di game</span>' : ""}<span class="ringkas">${aman(e.t)}</span></summary>`;
  d.addEventListener("toggle", () => {
    if (d.open && !d.querySelector(".rinci")) d.insertAdjacentHTML("beforeend", `<div class="rinci">${rinci(e)}</div>`);
  });
  return d;
}

function gambarRak(k) {
  for (const b of rak.children) {
    const n = data.filter((e) => e.k === b.dataset.kat && (!proto || e.p !== undefined) && cocokKata(e, k)).length;
    b.lastElementChild.textContent = n;
    b.classList.toggle("kosong", n === 0);
    b.toggleAttribute("aria-current", b.dataset.kat === kat);
  }
}

function gambarSaring() {
  saring.replaceChildren();
  const isi = data.filter((e) => e.k === kat);
  for (const n of new Set(isi.flatMap((e) => Object.keys(e.f)))) {
    const nilai = [...new Set(isi.flatMap((e) => e.f[n] || []))];
    if (nilai.length < 2) continue;
    if (URUT_ABJAD.has(n)) nilai.sort((a, b) => a.localeCompare(b, "id"));
    const l = document.createElement("label");
    l.textContent = n;
    const s = document.createElement("select");
    s.add(new Option("Semua", ""));
    for (const v of nilai) s.add(new Option(v, v));
    s.value = pilihan[n] || "";
    s.classList.toggle("aktif", s.value !== "");
    s.addEventListener("change", () => {
      if (s.value) pilihan[n] = s.value; else delete pilihan[n];
      s.classList.toggle("aktif", s.value !== "");
      gambar();
    });
    l.append(s);
    saring.append(l);
  }
  const l = document.createElement("label");
  l.className = "centang";
  l.innerHTML = '<input type="checkbox"> Hanya yang sudah ada di game';
  l.firstChild.checked = proto;
  l.firstChild.addEventListener("change", (ev) => { proto = ev.target.checked; gambar(); });
  saring.append(l);
}

function tombol(teks, aksi) {
  const b = document.createElement("button");
  b.type = "button"; b.className = "polos"; b.textContent = teks;
  b.addEventListener("click", aksi);
  return b;
}

function hapusSaringan() { cari.value = ""; pilihan = {}; proto = false; gambarSaring(); gambar(); }

function gambar() {
  const k = kata();
  gambarRak(k);
  const semua = data.filter((e) => e.k === kat);
  // Yang namanya cocok tampil dulu, sisanya cocok di isi.
  const hasil = semua.filter((e) => cocokSaring(e) && cocokKata(e, k));
  if (k.length) hasil.sort((a, b) => cocokNama(b, k) - cocokNama(a, k));
  daftar.replaceChildren(...hasil.map(buatEntri));
  keterangan.textContent = KATEGORI[kat][1];
  const adaSaring = k.length || proto || Object.keys(pilihan).length;
  jumlah.replaceChildren(document.createTextNode(adaSaring ? `${hasil.length} dari ${semua.length} ${KATEGORI[kat][0].toLowerCase()}` : `${semua.length} ${KATEGORI[kat][0].toLowerCase()}`));
  if (adaSaring) jumlah.append(tombol("Hapus saringan", hapusSaringan));
  if (!hasil.length) {
    const d = document.createElement("div");
    d.className = "nihil";
    const p = document.createElement("p");
    const lain = k.length ? Object.keys(KATEGORI).filter((x) => x !== kat && data.some((e) => e.k === x && (!proto || e.p !== undefined) && cocokKata(e, k))) : [];
    p.textContent = lain.length ? "Tidak ada di kategori ini. Ada di:" : "Tidak ada yang cocok. Coba kata lain atau hapus saringan.";
    d.append(p, ...lain.map((x) => tombol(KATEGORI[x][0], () => pindah(x))));
    daftar.append(d);
  }
  const u = new URLSearchParams();
  if (kat !== "skill") u.set("k", kat);
  if (cari.value.trim()) u.set("q", cari.value.trim());
  if (proto) u.set("proto", "1");
  for (const [n, v] of Object.entries(pilihan)) u.set(n, v);
  history.replaceState(null, "", (u.size ? "?" + u : location.pathname) + location.hash);
}
const cocokNama = (e, k) => (k.every((x) => e.n.toLowerCase().includes(x)) ? 1 : 0);

function pindah(x) {
  if (location.hash) history.replaceState(null, "", location.pathname + location.search);
  kat = x; pilihan = {};
  gambarSaring(); gambar();
  if (scrollY > $(".wiki").offsetTop) scrollTo(0, $(".wiki").offsetTop - 62);
}

/** Buka satu entri dari alamat, misalnya #skill/bogem. */
function bukaTautan() {
  const id = decodeURIComponent(location.hash.slice(1));
  const e = indeks.get(id);
  if (!e) return false;
  kat = e.k; pilihan = {}; proto = false; cari.value = "";
  gambarSaring(); gambar();
  const d = document.getElementById(id);
  d.open = true;
  requestAnimationFrame(() => { d.scrollIntoView(); d.querySelector("summary").focus({ preventScroll: true }); });
  return true;
}

async function mulai() {
  try {
    const r = await fetch("data/wiki.json");
    if (!r.ok) throw new Error(r.status);
    data = await r.json();
  } catch {
    jumlah.textContent = "Data wiki gagal dimuat. Muat ulang halaman ini.";
    return;
  }
  for (const e of data) {
    e.cari = [e.n, e.t, e.g || "", e.p || "", ...Object.values(e.f).flat(), ...[...e.d, ...(e.pd || [])].flatMap(([n, v]) => [n, ...[v].flat()])].map(polos).join(" ").toLowerCase();
    indeks.set(`${e.k}/${e.id}`, e);
  }
  for (const [k, [n]] of Object.entries(KATEGORI)) {
    const b = document.createElement("button");
    b.type = "button"; b.dataset.kat = k;
    b.innerHTML = `${aman(n)} <span></span>`;
    b.addEventListener("click", () => pindah(k));
    rak.append(b);
  }
  const u = new URLSearchParams(location.search);
  if (KATEGORI[u.get("k")]) kat = u.get("k");
  cari.value = u.get("q") || "";
  proto = u.get("proto") === "1";
  const ada = new Set(data.filter((e) => e.k === kat).flatMap((e) => Object.entries(e.f).flatMap(([n, v]) => v.map((x) => n + "=" + x))));
  for (const [n, v] of u) if (ada.has(n + "=" + v)) pilihan[n] = v;
  if (!bukaTautan()) { gambarSaring(); gambar(); }
  let jeda;
  cari.addEventListener("input", () => {
    clearTimeout(jeda);
    jeda = setTimeout(() => {
      if (location.hash) history.replaceState(null, "", location.pathname + location.search);
      gambar();
    }, 120);
  });
  addEventListener("hashchange", bukaTautan);
}
mulai();
