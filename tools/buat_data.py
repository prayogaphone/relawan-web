#!/usr/bin/env python3
"""Ubah sheet desain (.xlsx) menjadi data/wiki.json.

Pakai: python3 tools/buat_data.py sheet.xlsx
Butuh: openpyxl
Daftar yang sudah bisa dimainkan ada di data/prototipe.json, ubah di sana setiap rilis.
"""
import json
import re
import sys
from pathlib import Path

import openpyxl

AKAR = Path(__file__).resolve().parent.parent
PROTO = json.loads((AKAR / "data/prototipe.json").read_text(encoding="utf-8"))
GABUNG_PULAU = {"Bali-NT": "Sulawesi + Bali-NT", "Sulawesi": "Sulawesi + Bali-NT", "Maluku": "Maluku + Papua", "Papua": "Maluku + Papua"}
GANTI = [
    (r"\s*Lihat tab Racikan\.", ""), (r"\s*Dipakai di tab Crafting(?=[:.])", " Dipakai di Tukang Racik"), (r"di tab Crafting", "di Tukang Racik"),
    (r",? lihat tab \w+", ""), (r"\s*\(6 jenis di tab Konsumsi & Bahan\)", ""), (r"di tab Konsumsi & Bahan", "ada di Jamu & bahan"), (r"\s*ala flask PoE", ""), (r"\s*\(tab [^)]*\)", ""),
    (r"\s*\(detail di tab Monster\)", ""), (r"\s*Detail di tab Monster\.", ""), (r"\s*Menggantikan \"[^\"]*\"\.", ""),
    (r"Efek per poin di tab Rumus", "Efek per poin"), (r"\s*Nilai peran dan faktor tier ada di tab Angka Dasar\.", ""), (r"\s*Angka per skill ada di tab Skill\.", ""),
    (r"Nilai per peran di tab Angka Dasar\.\s*", ""), (r"\s*EXP per level dan waktu per pulau di tab Leveling", ""), (r"\bevasion\b", "Elakan"),
]


def bersih(v):
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    s = str(v).strip()
    for a, b in GANTI:
        s = re.sub(a, b, s)
    return s.strip()


def angka(v):
    return bersih(v).replace(".", ",") if isinstance(v, (int, float)) else bersih(v)


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower().replace("%", " persen")).strip("-")


def judul(s):
    s = s.strip()
    return " ".join(k[:1].upper() + k[1:] for k in s.split(" "))


def baris(wb, nama):
    return [r for r in wb[nama].iter_rows(min_row=2, values_only=True) if r[0] is not None]


def pecah(s, pola=r"[,;]"):
    return [x.strip() for x in re.split(pola, s or "") if x and x.strip() and x.strip() != "—"]


def daftar_monster(s):
    """Isi kolom monster di Peta: buang penanda kelompok seperti "pendukung:"."""
    return [re.sub(r"^pendukung:\s*", "", x) for x in pecah(bersih(s))]


def tabel_monster(wb):
    """Tab Monster berisi tiga tabel dan satu aturan: monster, tingkat, sifat, sebaran."""
    semua = [list(r) + [None] * 9 for r in wb["Monster"].iter_rows(values_only=True)]
    awal = {r[0]: i for i, r in enumerate(semua) if r[0]}

    def ambil(judul_tabel):
        hasil = []
        for r in semua[awal[judul_tabel] + 1:]:
            if not r[0]:
                break
            hasil.append(r)
        return hasil

    return ambil("Monster"), ambil("Tingkat monster"), ambil("Sifat (Elite & Langka)"), semua[awal["Aturan sebaran"]][1]


def tautan(kat, nama):
    return f"[[{kat}/{slug(nama)}|{nama}]]"


def tanpa_kurung(s):
    return re.sub(r"\s*\([^)]*\)", "", s).strip()


def isi(kat, nama, teks, saring, detail, dapat="", cari=""):
    proto = PROTO.get(kat, {}).get(nama)
    detail = [(a, [x for x in b if x] if isinstance(b, list) else angka(b)) for a, b in detail]
    e = {"k": kat, "id": slug(nama), "n": nama, "t": teks, "f": {k: v for k, v in saring.items() if v}, "d": [[a, b] for a, b in detail if b not in ("", "-", None, [])]}
    if dapat:
        e["g"] = dapat
    if proto is not None:
        e["p"] = proto
    if cari:
        e["c"] = cari
    return e


def main(berkas):
    wb = openpyxl.load_workbook(berkas, data_only=True)
    T = {n: baris(wb, n) for n in ["Skill", "Racikan", "Profesi", "Gear Unik", "Gear Base", "Affix", "Peta", "Pulau & Raid", "Konsumsi & Bahan", "Crafting", "Build Sinergi", "Rumus"]}
    hasil = []
    nama_skill = {r[0] for r in T["Skill"]}
    nama_unik = {tanpa_kurung(r[0]) for r in T["Gear Unik"]}
    nama_racikan = {r[0] for r in T["Racikan"]}
    nama_profesi = {r[0] for r in T["Profesi"]}

    # Hubungan antar tabel
    diubah = {}
    for r in T["Profesi"]:
        for b in (r[3] or "").split("\n"):
            m = re.match(r"-?\s*([^:]+):\s*(.+)", b)
            if m and m[1].strip() in nama_skill:
                diubah.setdefault(m[1].strip(), []).append(f"{tautan('profesi', r[0])}: {m[2]}")
    build_dari = {}
    for r in T["Build Sinergi"]:
        for x in [r[1]] + pecah(r[2]) + pecah(r[3]) + pecah(r[4]):
            build_dari.setdefault(tanpa_kurung(x), []).append(tautan("build", r[0]))
    racikan_di = {}
    for r in T["Peta"]:
        for x in pecah(r[9], ";"):
            racikan_di.setdefault(tanpa_kurung(x), []).append((r[0], "langka" in x))
    unik_dari = {}
    for r in T["Gear Unik"]:
        s = r[5]
        m = re.match(r"(?:Bos area|Elite|Bos pulau|Bos akhir|Dungeon|Raid)\s+(.+?)(?:\s*\(.*\))?$", s)
        if m:
            unik_dari.setdefault(m[1].lower(), []).append(tautan("unik", tanpa_kurung(r[0])))

    # Skill
    for r in T["Skill"]:
        nama, wil, tier, peran, tag, dmg, efek = r[:7]
        aura = peran == "Aura"
        slot = [tautan("unik", tanpa_kurung(u[0])) for u in T["Gear Unik"] if nama in pecah(u[4])]
        biaya = angka(r[12])
        hasil.append(isi("skill", nama, bersih(efek), {"Wilayah": [wil], "Terbuka": [f"Level {tier}"], "Peran": [peran], "Damage": pecah(dmg), "Pulih": pecah(r[8], r"\+")}, [
            ["Tag", bersih(tag)],
            ["Damage dasar", f"{angka(r[10])} di skill level 1, {angka(r[16])} di level 10" if angka(r[10]) not in ("", "-") else ""],
            ["Efek dasar", angka(r[11])],
            ["Tenaga", (biaya if "%" in biaya else biaya) + (" (dicadangkan selama dipasang)" if aura else "") if biaya not in ("", "0") else "Gratis"],
            ["Cooldown", f"{angka(r[13])} detik" if r[13] else "Tanpa cooldown"],
            ["Durasi", f"{angka(r[14])} detik" if r[14] else ""], ["Radius", f"{angka(r[15])} m" if r[15] else ""],
            ["Diubah profesi", diubah.get(nama, "")], ["Slot racikan tambahan", slot], ["Contoh build", build_dari.get(nama, "")],
        ], f"Terbuka di level {tier}, lalu beli pakai poin skill." + (" Tiap wilayah punya 2 ultimate, pilih 1." if peran == "Ultimate" else " Bebas diambil siapa saja, tanpa syarat stat atau profesi.")))

    # Racikan
    for r in T["Racikan"]:
        nama = r[0]
        contoh = r[4].split(": ", 1)[-1]
        prov = racikan_di.get(nama, [])
        if prov:
            dapat = "Jatuh dari monster di " + ", ".join(tautan("daerah", p) + (" (langka)" if l else "") for p, l in prov) + "."
        elif r[1].startswith("Endgame"):
            dapat = "Retakan endgame di semua provinsi. Tidak bisa diracik."
        else:
            dapat = f"Jatuh dari monster di {r[1]}."
        pulau = sorted({p[1] for p in T["Peta"] if p[0] in [x[0] for x in prov]}) or [r[1] if not r[1].startswith("Endgame") else "Endgame"]
        if not r[1].startswith("Endgame"):
            dapat += " Bisa juga dibuat di Tukang Racik."
        hasil.append(isi("racikan", nama, f"{bersih(r[3])}. Di skill Serang: {contoh[:1].lower() + contoh[1:]}", {"Pulau": pulau, "Kata kunci": pecah(r[12])},
            [["Di skill Serang", r[4]], ["Di skill Area", r[5]], ["Di skill Gerak", r[6]], ["Di Aura", r[7]], ["Di Buff", r[8]], ["Di Debuff/Utilitas", r[9]], ["Di Bertahan/Support", r[10]],
             ["Naik level", bersih(r[11])], ["Bahan", bersih(r[2])], ["Contoh build", build_dari.get(nama, "")]], dapat))

    # Profesi
    for r in T["Profesi"]:
        ubah = []
        for b in (r[3] or "").split("\n"):
            m = re.match(r"-?\s*([^:]+):\s*(.+)", b)
            ubah.append(f"{tautan('skill', m[1].strip()) if m[1].strip() in nama_skill else m[1].strip()}: {m[2]}" if m else b.lstrip("- "))
        hasil.append(isi("profesi", r[0], bersih(r[4]), {"Wilayah": pecah(r[1], r"\+"), "Kata kunci": pecah(r[6])},
            [["Menguatkan", bersih(r[2])], ["Mengubah skill", ubah], ["Skill khas", f"{bersih(r[4])} ({r[8]})"], ["Pasif pemulihan", bersih(r[7])], ["Contoh build", build_dari.get(r[0], "")]],
            bersih(r[5]) + " Kartu yang belum dipakai juga bisa dibeli dari pemain lain."))

    # Gear unik
    for r in T["Gear Unik"]:
        nama = tanpa_kurung(r[0])
        slot = pecah(r[4])
        hasil.append(isi("unik", nama, bersih(r[3]), {"Slot": [tanpa_kurung(r[1])], "Kata kunci": pecah(r[6])},
            [["Slot", r[1]], ["Level minimal", angka(r[2])], ["Angka", bersih(r[7])], ["Tambahan slot racikan", [tautan("skill", x) if x in nama_skill else x for x in slot]], ["Contoh build", build_dari.get(nama, "")]],
            bersih(r[5]) + "."))

    for r in T["Gear Base"]:
        hasil.append(isi("gear", r[0], bersih(r[4]), {"Slot": [tanpa_kurung(r[1])], "Fokus": [r[2]]}, [["Level minimal", angka(r[3])], ["Bonus tag", bersih(r[5])]],
            f"Jatuh dari monster mulai level {angka(r[3])}. Rarity: Biasa (tanpa affix), Bagus (1 sampai 2), Langka (3 sampai 5)."))
    for r in T["Affix"]:
        hasil.append(isi("affix", r[0], bersih(r[5]) or f"Muncul di: {r[2]}.", {"Kelompok": [r[1]]}, [["Slot", r[2]], ["Rentang level 1 sampai 10", bersih(r[3])], ["Rentang level 40 sampai 50", bersih(r[4])]],
            "Acak di gear Bagus dan Langka. Bisa diganti di Tukang Racik, maksimal 3 kali per item."))

    # Monster, dikumpulkan dari peta dan daftar bos
    mon = {}

    def tambah(nama, jenis, pulau, tempat, lvl, catatan=""):
        asli = nama
        nama = judul(tanpa_kurung(nama))
        m = re.search(r"\(([^)]*)\)", asli)
        catatan = catatan or (m[1] if m else "")
        e = mon.setdefault((nama, jenis), {"pulau": [], "tempat": [], "lvl": [], "catatan": ""})
        if pulau not in e["pulau"]:
            e["pulau"].append(pulau)
        e["tempat"].append(tempat)
        if lvl and lvl not in e["lvl"]:
            e["lvl"].append(lvl)
        e["catatan"] = e["catatan"] or catatan

    # Tab Monster memberi angka dan perilaku untuk monster yang sudah ada di prototipe
    t_monster, t_tingkat, t_sifat, t_sebaran = tabel_monster(wb)
    rinci_monster = {r[0]: r for r in t_monster}
    jenis_khusus = {r[0]: r[2] for r in t_monster if r[2] in ("Pendukung", "Bos dungeon")}
    pulau_dari = {r[0]: (r[1], r[2]) for r in T["Peta"]}

    for r in T["Peta"]:
        for x in daftar_monster(r[6]):
            tambah(x, jenis_khusus.get(x, "Biasa"), r[1], tautan("daerah", r[0]), r[2])
        for x in pecah(r[7]):
            tambah(x, "Elite", r[1], tautan("daerah", r[0]), r[2])
        tambah(r[8], "Bos area", r[1], tautan("daerah", r[0]), r[2])
    for r in T["Pulau & Raid"]:
        if r[0] == "Endgame":
            continue
        tambah(r[2], "Bos pulau", r[0], "Akhir cerita " + r[0], r[1])
        for m in re.finditer(r"\d\.\s*([^:]+):\s*(.+?)(?=\s*\d\.\s|$)", r[8]):
            tambah(m[1], "Bos raid", r[0], f"Raid {r[0]}, bos pembuka", "50", m[2])
        tambah(r[5], "Bos raid", r[0], f"Raid {r[0]}, bos akhir", "50", r[6])
        for x in pecah(r[7]):
            tambah(x, "Hantu (langka)", r[0], f"Varian langka di {r[0]}", r[1])
    for r in t_monster:
        if not any(k[0] == r[0] for k in mon):
            daerah = tanpa_kurung(r[1])
            tambah(r[0], jenis_khusus.get(r[0], "Biasa"), pulau_dari[daerah][0], tautan("daerah", daerah), pulau_dari[daerah][1])

    def ke_monster(asli, jenis):
        nama = judul(tanpa_kurung(asli))
        akhir = "-" + slug(jenis) if any(k[0] == nama and k[1] != jenis for k in mon) else ""
        return f"[[monster/{slug(nama)}{akhir}|{nama}]]"

    for (nama, jenis), e in mon.items():
        teks = e["catatan"][:1].upper() + e["catatan"][1:] if e["catatan"] else f"{'Monster biasa' if jenis == 'Biasa' else jenis} di {', '.join(e['pulau'])}."
        jatuh = unik_dari.get(nama.lower(), [])
        rinci = rinci_monster.get(nama)
        if rinci:
            teks = bersih(rinci[3])
            if jenis == "Bos dungeon":
                jatuh = [u for d, unik in unik_dari.items() if d in rinci[8].lower() for u in unik]
        bahan = {"Biasa": "Bahan umum, gear, racikan daerah", "Elite": "Inti Elite, gear, racikan daerah", "Bos area": "Inti Elite, gear, racikan daerah", "Pendukung": "Bahan umum, gear, racikan daerah", "Bos dungeon": "Inti Elite, gear, racikan daerah", "Bos pulau": "Gear, peluang kecil Inti Retakan Murni", "Bos raid": "Gear, serpihan raid"}.get(jenis, "")
        x = isi("monster", nama, teks[:-1] + "." if teks.endswith(".") else teks + ".", {"Pulau": e["pulau"], "Jenis": [jenis]}, [
            ["Level", ", ".join(e["lvl"])], ["Serangan", bersih(rinci[4]) if rinci else ""], ["HP di level 1", angka(rinci[5]) if rinci else ""], ["Damage di level 1", angka(rinci[6]) if rinci and rinci[6] else ""],
            ["EXP", angka(rinci[7]) if rinci else ""], ["Catatan", bersih(rinci[8]) if rinci else ""], ["Jatuhan", bahan], ["Gear unik", jatuh]])
        x["g"] = "Ada di " + ", ".join(e["tempat"]) + "."
        if rinci and (m := re.search(r"\(([^)]*)\)", rinci[1])):
            x["g"] = "Ada di " + ", ".join(tautan("dungeon", r[3]) for r in T["Pulau & Raid"] if r[3].startswith(m[1])) + "."
        if jenis != "Biasa" and any(k[0] == nama and k[1] != jenis for k in mon):
            x["id"] += "-" + slug(jenis)
        hasil.append(x)

    for r in T["Peta"]:
        prof = [tautan("profesi", p[0]) for p in T["Profesi"] if re.search(rf"\b{re.escape(r[0])}\b(?! (?:Barat|Tengah|Selatan|Utara|Timur|Pegunungan))", p[5]) or (r[0] == "DKI Jakarta" and "Jakarta" in p[5]) or (r[0] == "DI Yogyakarta" and "Yogyakarta" in p[5])]
        hasil.append(isi("daerah", r[0], f"Kota hub {r[4]}. Bos area: {r[8]}.", {"Pulau": [r[1]], "Jalur": ["Utama" if r[3].startswith("Utama") else "Sampingan"]},
            [["Level", r[2]], ["Jalur", r[3]], ["Lokasi berburu", pecah(r[5], ";")], ["Monster", [tautan("monster", judul(tanpa_kurung(x))) for x in daftar_monster(r[6])]], ["Elite", [ke_monster(x, "Elite") for x in pecah(r[7])]], ["Bos area", ke_monster(r[8], "Bos area")],
             ["Racikan", [tautan("racikan", tanpa_kurung(x)) + (" (langka)" if "langka" in x else "") for x in pecah(r[9], ";")]], ["Quest profesi", prof],
             ["Gear unik", [tautan("unik", tanpa_kurung(u[0])) for u in T["Gear Unik"] if u[5].endswith(f"({r[0]})")]]]))

    for r in T["Pulau & Raid"]:
        def dari(x):
            return [tautan("unik", tanpa_kurung(u[0])) for u in T["Gear Unik"] if x.lower() in u[5].lower()]
        if r[0] == "Endgame":
            hasil.append(isi("dungeon", "Dungeon sulit", bersih(r[4]), {"Jenis": ["Endgame"]}, [["Isi", r[3]], ["Level", r[1]]], "Buka pakai Kunci Retakan di level 50."))
            hasil.append(isi("dungeon", "Retakan Induk", bersih(r[6]), {"Jenis": ["Endgame"]}, [["Isi", r[5]], ["Bos pembuka", r[8]], ["Level", r[1]]], "Level 50, berganti tiap minggu."))
            continue
        hasil.append(isi("dungeon", r[3], bersih(r[4]), {"Jenis": ["Dungeon"], "Pulau": [r[0]]}, [["Level", r[1]], ["Pemain", "Sampai 5 orang"], ["Gear unik", dari(r[3])]], f"Terbuka selama cerita {r[0]}."))
        hasil.append(isi("dungeon", f"Raid {r[5]}", bersih(r[6]), {"Jenis": ["Raid"], "Pulau": [r[0]]}, [["Bos pembuka", re.split(r"\s*(?=\d\.\s)", r[8])[1:]], ["Pemain", "Sampai 5 orang"], ["Gear unik", dari("Raid " + r[5])]], "Endgame, jatah hadiah sekali seminggu. Mode Normal dan Sulit."))

    for r in T["Konsumsi & Bahan"]:
        if r[1] != "Aturan":
            hasil.append(isi("barang", r[0], bersih(r[2]), {"Jenis": [r[1]]}, [], bersih(r[3]) + "."))
    for r in T["Crafting"]:
        if r[1] != "Aturan":
            gold = bersih(r[3])
            hasil.append(isi("resep", r[0], bersih(r[4]), {"Kategori": [r[1]]}, [["Bahan", bersih(r[2])], ["Biaya gold", gold], ["Batasan", bersih(r[5]).replace("—", "")]], "Tukang Racik di semua kota hub."))
    for r in T["Build Sinergi"]:
        def taut(x, kat, ada):
            return [tautan(kat, tanpa_kurung(y)) if tanpa_kurung(y) in ada else y for y in pecah(x)]
        hasil.append(isi("build", r[0], bersih(r[6]), {"Kata kunci": pecah(r[5])},
            [["Profesi", taut(r[1], "profesi", nama_profesi)], ["6 skill", taut(r[2], "skill", nama_skill)], ["Racikan inti", taut(r[3], "racikan", nama_racikan)], ["Gear unik inti", taut(r[4], "unik", nama_unik)]]))
    for r in T["Rumus"]:
        # Lewati kalkulator contoh hitung: judulnya, baris Masukan, dan baris yang isinya angka.
        if r[0].startswith("Contoh hitung") or r[0] == "Masukan" or isinstance(r[1], (int, float)):
            continue
        hasil.append(isi("rumus", re.sub(r"^\d\.\s*", "", r[0]), bersih(r[1]), {}, [["Catatan", bersih(r[2])]]))

    # Aturan profesi dan tampilan ada di Kerangka, bukan di Rumus
    kerangka = {r[0]: r[1] for r in baris(wb, "Kerangka")}
    hasil.append(isi("rumus", "Aturan profesi dan Pengangguran", bersih(kerangka["Profesi"]), {}, [["Cara dapat", bersih(kerangka["Profesi: cara dapat"])]]))
    hasil.append(isi("rumus", "Tampilan karakter", bersih(kerangka["Tampilan karakter"]), {}, []))

    # Tingkat dan sifat monster dari tab Monster
    tingkat = [f"{r[0]} ({r[1].lower()}): HP {angka(r[2])}x, damage {angka(r[3])}x, ukuran {angka(r[4])}x, EXP {angka(r[5])}x. {bersih(r[7])}. {bersih(r[8]).replace('—', '')}".strip() for r in t_tingkat if isinstance(r[2], (int, float))]
    charge = ", ".join(f"{r[0]} +{angka(r[6])}" for r in t_tingkat)
    hasil.append(isi("rumus", "Tingkat monster", bersih(kerangka["Monster: tingkat"]), {}, [["Pengali", tingkat], ["Charge jamu per kill", charge], ["Sebaran", bersih(t_sebaran)]]))
    hasil.append(isi("rumus", "Sifat monster Elite dan Langka", "Elite membawa 1 sampai 2 sifat, Langka 2 sampai 4.", {}, [[r[0], bersih(r[1])] for r in t_sifat]))

    # Pemeriksaan: tautan harus punya tujuan, id harus unik, dan daftar prototipe harus cocok
    ada = [f"{e['k']}/{e['id']}" for e in hasil]
    galat = [f"id ganda: {x}" for x in set(ada) if ada.count(x) > 1]
    teks = json.dumps(hasil, ensure_ascii=False)
    galat += [f"tautan putus: {x}" for x in set(re.findall(r"\[\[([^|\]\[]+)\|", teks)) - set(ada)]
    galat += [f"prototipe tidak cocok: {k}/{n}" for k, d in PROTO.items() for n in d if f"{k}/{slug(n)}" not in ada]
    galat += [f"menyebut tab sheet: {x}" for x in re.findall(r".{20}\btab [A-Z]\w+", teks)]
    if galat:
        print("\n".join(sorted(galat)))
        sys.exit(1)
    (AKAR / "data/wiki.json").write_text(json.dumps(hasil, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    for k in dict.fromkeys(e["k"] for e in hasil):
        print(k, sum(e["k"] == k for e in hasil))


if __name__ == "__main__":
    main(sys.argv[1])
