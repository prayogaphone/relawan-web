#!/usr/bin/env python3
"""Ubah sheet desain (.xlsx) menjadi data/wiki.json.

Pakai: python3 tools/buat_data.py sheet.xlsx
Butuh: openpyxl
Yang sudah ada di game diambil dari data/game.json, buat ulang tiap rilis dengan tools/dump.gd.
Keterangan yang ditulis tangan ada di data/catatan.json.
"""
import json
import re
import sys
from pathlib import Path

import openpyxl

AKAR = Path(__file__).resolve().parent.parent
GAME = json.loads((AKAR / "data/game.json").read_text(encoding="utf-8"))
CATATAN = json.loads((AKAR / "data/catatan.json").read_text(encoding="utf-8"))
GABUNG_PULAU = {"Bali-NT": "Sulawesi + Bali-NT", "Sulawesi": "Sulawesi + Bali-NT", "Maluku": "Maluku + Papua", "Papua": "Maluku + Papua"}
GANTI = [
    (r"\s*Lihat tab Racikan\.", ""), (r"\s*Dipakai di tab Crafting(?=[:.])", " Dipakai di Tukang Racik"), (r"di tab Crafting", "di Tukang Racik"),
    (r",? lihat tab \w+", ""), (r"\s*\(6 jenis di tab Konsumsi & Bahan\)", ""), (r"di tab Konsumsi & Bahan", "ada di Jamu & bahan"), (r"\s*ala flask PoE", ""), (r"\s*\(tab [^)]*\)", ""),
    (r"\s*\(detail di tab Monster\)", ""), (r"\s*Detail di tab Monster\.", ""), (r"\s*Menggantikan \"[^\"]*\"\.", ""),
    (r"Efek per poin di tab Rumus", "Efek per poin"), (r"\s*Nilai peran dan faktor tier ada di tab Angka Dasar\.", ""), (r"\s*Angka per skill ada di tab Skill\.", ""),
    (r"Nilai peran, faktor tier, dan jalur level skill ada di tab Angka Dasar\.\s*", ""),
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
    ada_di_game, rinci_game = DI_GAME.get(kat, {}).get(slug(nama), (None, []))
    detail = [(a, [x for x in b if x] if isinstance(b, list) else angka(b)) for a, b in detail]
    e = {"k": kat, "id": slug(nama), "n": nama, "t": teks, "f": {k: v for k, v in saring.items() if v}, "d": [[a, b] for a, b in detail if b not in ("", "-", None, [])]}
    # Skill, gear, dan resep yang sudah ada di game cukup memakai keterangan dari game.
    if dapat and not (kat in ("skill", "gear", "resep") and ada_di_game):
        e["g"] = dapat
    if ada_di_game is not None:
        e["p"] = ada_di_game
        if rinci_game:
            e["pd"] = [r for r in rinci_game if r[1]]
    if cari:
        e["c"] = cari
    return e


PULAU = {"J": "Jawa", "S": "Sumatra", "K": "Kalimantan", "W": "Bali, Nusa Tenggara, dan Sulawesi", "M": "Maluku dan Papua"}
PULAU_SHEET = {"Sulawesi": "Sulawesi + Bali-NT", "Maluku Papua": "Maluku + Papua"}
WUJUD = ["Serang", "Area", "Gerak", "Aura", "Buff", "Debuff", "Bertahan"]
# Monster game yang di sheet memakai nama lain.
NAMA_SHEET = {
    "Leviathan Karang": "Leviathan Karang Wakatobi", "Induk Retakan": "Induk Retakan Puncak Jaya", "Penjaga Kawah Bromo": "Raksasa Kawah Bromo", "Kalong Jawa": "Kalong", "Kerbau Rawa": "Kerbau",
    "Cumi Raksasa Muda": "Cumi", "Ubur-ubur Retakan": "Ubur-ubur", "Sanca Sawah": "Ular Sanca", "Ular Hutan": "Ular", "Kepiting Karang": "Kepiting", "Gajah Retakan": "Gajah", "Elang Ngarai": "Elang",
}
# Hantu yang sudah ada di game.
HANTU = {"tuyul", "pocong", "kuntilanak", "sundel_bolong", "wewe", "genderuwo", "jerangkong", "banaspati", "kuyang", "palasik", "poppo", "hantu_air", "hantu_laut"}
# Pendamping pemain, bukan musuh.
PENDAMPING = {"lebah", "yaki", "harimau", "drone"}
# Isi area Jakarta tersebar di kode petanya, jadi ditulis di sini.
JAKARTA = {
    "kampung": (["tikus", "kecoak", "kelelawar", "biawak", "tuyul", "pocong"], ["biawak_kali"], ""),
    "pasar": (["tikus", "kecoak", "kelelawar", "ular", "biawak", "tuyul", "pocong", "kuntilanak", "dukun", "tunas"], ["biawak_kali"], ""),
    "plaza": (["tikus", "kecoak", "kelelawar", "kodok", "ular", "biawak", "kuntilanak", "tuyul", "genderuwo", "dukun", "tunas"], ["biawak_kali"], "raja"),
    "gorong": (["tikus", "kodok", "ular", "kecoak", "kelelawar", "pocong", "jerangkong", "dukun", "tunas"], ["tikus_induk"], "raja_tikus"),
}
PROVINSI = {
    "DKI Jakarta": ["kota", "kampung", "pasar", "gorong", "plaza"], "Jawa Barat": ["tangkuban"], "Jawa Tengah": ["dieng"], "Jawa Timur": ["ijen", "bromo"], "Lampung": ["waykambas"], "Sumatera Selatan": ["musi"],
    "Jambi": ["kerinci"], "Sumatera Utara": ["toba", "sinabung"], "Aceh": ["leuser"], "Kalimantan Barat": ["sentarum"], "Kalimantan Tengah": ["puting"], "Kalimantan Selatan": ["barito"], "Kalimantan Timur": ["mahakam"],
    "Kalimantan Utara": ["kayan"], "Bali": ["kuta", "batur"], "Nusa Tenggara Barat": ["rinjani"], "Nusa Tenggara Timur": ["bajo", "komodo"], "Sulawesi Selatan": ["pinisi"], "Sulawesi Tengah": ["lorelindu"],
    "Sulawesi Utara": ["tangkoko"], "Sulawesi Tenggara": ["wakatobi"], "Maluku": ["ambon", "ora", "banda"], "Papua Barat Daya": ["rajaampat"], "Papua Pegunungan": ["kabut_hub", "baliem"], "Papua Tengah": ["paniai", "puncakjaya"],
}
WARGA_JAKARTA = ["ratmi", "racik", "lelang", "gudang", "pelatih", "terminal", "raka"]
TOMBOL = {"{panel_tas}": "I", "{panel_build}": "K", "{panel_racikan}": "L", "{panel_profesi}": "P"}


def isi_area(peta):
    """Monster biasa, penjaga, dan bos satu area, sebagai id monster."""
    d = GAME["map"][peta]
    return JAKARTA.get(peta) or (d.get("monster", []), list(dict.fromkeys(d.get("penjaga", []))), d.get("bos", ""))


def area_dari_monster():
    h = {}
    for peta in sorted(GAME["map"], key=lambda x: GAME["map"][x]["level"]):
        biasa, penjaga, bos = isi_area(peta)
        for m in [*biasa, *penjaga, bos]:
            if m:
                h.setdefault(m, []).append(peta)
    return h


def nama_monster(m):
    n = GAME["monster"][m]["nama"]
    return NAMA_SHEET.get(n, n)


def susun_di_game():
    """Per kategori: slug nama -> (keterangan, rincian) untuk yang sudah ada di game."""
    h = {k: {slug(n): (t, []) for n, t in d.items()} for k, d in CATATAN.items()}
    peta = GAME["map"]
    area = lambda daftar: ", ".join(tautan("area", peta[x]["nama"]) for x in daftar)
    di = area_dari_monster()
    khas_di = {}
    for x, d in peta.items():
        for r in d["khas"]:
            khas_di.setdefault(r, []).append(x)

    h["skill"] = {}
    for s in GAME["skill"].values():
        if s["khas"] or s["peran"] == "Dasar":
            continue
        h["skill"][slug(s["nama"])] = ("Terbuka dari awal. " if s["lvl"] <= 1 else f"Terbuka di level {s['lvl']}. ") + s["teks"], [
            ["Tenaga", "" if s["peran"] == "Aura" else angka(s["t"]) if s["t"] else "Gratis"], ["Cooldown", "" if s["peran"] == "Aura" else f"{angka(s['cd'])} detik" if s["cd"] else "Tanpa cooldown"], ["Efek khas level 5", s["puncak"]]]

    h["racikan"] = {}
    for i, r in GAME["racikan"].items():
        if r["pulau"] == "E":
            teks = "Hanya jatuh di Retakan tingkat 3 ke atas. Tidak bisa dibuat."
        else:
            teks = f"Jatuh di {PULAU[r['pulau']]}, paling sering dari monster Langka di {area(khas_di[i])}. Bisa juga dibuat di Tukang Racik."
        if i == "racun":
            teks = "Racikan pertama lo, hadiah quest [[quest/retakan-di-kampung-ciliwung|Retakan di Kampung Ciliwung]]. " + teks
        w = [[f"Di skill {k}", a if a == b else f"Lv1: {a}. Lv5: {b}."] for k in WUJUD if k in r["wujud"] for a, b in [r["wujud"][k]]]
        h["racikan"][slug(r["nama"])] = teks, w

    h["profesi"] = {}
    for i, p in GAME["profesi"].items():
        if not i:
            continue
        khas = GAME["skill"][p["khas"]]
        ubah = [f"{tautan('skill', GAME['skill'][k]['nama'])}: {t}" for k, t in p["ubah"].items()]
        teks = "Pilih satu dari lima kartu gratis Coach Yanti di level 5, atau dapat dari monster Langka, bos, dan quest." if p["nama"] in KARTU_AWAL else "Kartunya jatuh dari monster Langka dan bos, atau jadi hadiah quest."
        h["profesi"][slug(p["nama"])] = teks, [["Mengubah skill", ubah], ["Skill khas", f"{khas['nama']}. {khas['teks'].split('. ', 1)[-1]}"], ["Bonus lain", p["lain"]]]

    h["unik"] = {}
    for u in GAME["unik"].values():
        a = u["asal"]
        dari = "bos Retakan tingkat 3 ke atas" if a == "E" else f"monster Langka di {PULAU[a]}" if a in PULAU else "semua monster Langka" if not a else f"{tautan('monster', nama_monster(a))}"
        h["unik"][slug(u["nama"])] = f"Jatuh dari {dari}, mulai level {u['lvl']}.", [["Efek", u["teks"]]]

    gear = {slug(g[0]): (f"Jatuh mulai level {g[2]}.", []) for g in GAME["gear"]}
    h["gear"] = {**gear, **h["gear"]}

    for i, m in GAME["monster"].items():
        if i in PENDAMPING:
            continue
        tempat = di.get(i, [])
        teks = "" if i in HANTU or i in ("kunti_merah", "genderuwo_tua") else CATATAN["monster"].get(m["nama"], "")
        if nama_monster(i) != m["nama"]:
            teks = f"Di game namanya {m['nama']}. {teks}".strip()
        if tempat:
            teks = f"{teks} Ada di {area(tempat)}.".strip()
        if i == "kristal":
            teks = "Muncul saat melawan Tetua Gajah. Hancurkan supaya dia bebas."
        jurus = [f"{p}% HP, {j[0]}: {j[1]}." for p, j in zip([75, 50, 25], m["jurus"])]
        h["monster"][slug(nama_monster(i))] = teks, [["Jurus besar", jurus]] if jurus else []

    h["daerah"] = {slug(p): (f"Bisa didatangi: {area(d)}.", []) for p, d in PROVINSI.items()}
    for j in GAME["jamu"].values():
        h["barang"][slug("Jamu " + j["nama"])] = f"{'Terbuka dari awal' if j['lvl'] <= 1 else 'Terbuka di level ' + str(int(j['lvl']))}, ganti gratis di Warung. {j['teks']}", []
    return h


KARTU_AWAL = {"Satpam", "Petinju", "Driver Ojol", "Dokter / Perawat", "Tukang Las"}
DI_GAME = susun_di_game()


def dari_game(hasil):
    """Entri yang tidak ada di sheet: area, quest, dan monster tambahan."""
    h = []
    peta, mon, npc = GAME["map"], GAME["monster"], GAME["npc"]
    ada = {(e["k"], e["id"]) for e in hasil}
    di = area_dari_monster()
    ke_mon = lambda daftar: [tautan("monster", nama_monster(m)) for m in daftar]
    pulau = lambda p: PULAU_SHEET.get(p, p)
    level = lambda d: f"{d['level'][0]}–{d['level'][1]}"

    # Di sheet hantu itu varian langka per pulau, di game mereka monster biasa.
    hantu = {slug(mon[i]["nama"]): i for i in HANTU}
    for e in hasil:
        if e["k"] == "monster" and e["id"] in hantu:
            tempat = [peta[t] for t in di[hantu[e["id"]]]]
            e["t"] = CATATAN["monster"][e["n"]]
            e["f"] = {"Pulau": list(dict.fromkeys(pulau(d["pulau"]) for d in tempat)), "Jenis": ["Hantu"]}
            e["pd"] = [["Level", ", ".join(level(d) for d in tempat)]]
            e["d"] = []
            e.pop("g", None)

    for i, m in mon.items():
        if i in PENDAMPING or ("monster", slug(nama_monster(i))) in ada:
            continue
        jenis = "Bos area" if m["bos"] else "Elite" if m["elite"] else "Hantu" if i in HANTU else "Biasa"
        tempat = di.get(i, [])
        x = isi("monster", m["nama"], CATATAN["monster"].get(m["nama"]) or f"{'Monster biasa' if jenis == 'Biasa' else 'Penjaga' if jenis == 'Elite' else 'Bos'} di {', '.join(peta[t]['nama'] for t in tempat) or 'Way Kambas'}.",
            {"Pulau": list(dict.fromkeys(pulau(peta[t]["pulau"]) for t in tempat)) or ["Sumatra"], "Jenis": [jenis]}, [["Level", ", ".join(level(peta[t]) for t in tempat)]])
        h.append(x)

    quest_di = {}
    for q in GAME["quest"]:
        for p in dict.fromkeys(q["peta"]):
            if p in peta:
                quest_di.setdefault(p, []).append(tautan("quest", q["nama"]))
    for i, d in peta.items():
        if i == "retakan":
            continue
        biasa, penjaga, bos = isi_area(i)
        prov = [tautan("daerah", p) for p, x in PROVINSI.items() if i in x]
        x = isi("area", d["nama"], d["petunjuk"], {"Pulau": [pulau(d["pulau"])], "Jenis": ["Kota" if d["aman"] else "Dungeon" if d["petunjuk"].startswith("Dungeon") else "Area"]}, [
            ["Level monster", "" if d["aman"] else level(d)], ["Provinsi", prov], ["Monster", ke_mon(biasa)], ["Penjaga", ke_mon(penjaga)], ["Bos", ke_mon([bos] if bos else [])],
            ["Racikan khas", [tautan("racikan", GAME["racikan"][r]["nama"]) for r in d["khas"]]], ["Quest", quest_di.get(i, [])],
            ["Warga", [f"{npc[o][0]}: {npc[o][1]}" for o in d.get("orang", WARGA_JAKARTA) if o in npc] if d["aman"] else ""]])
        x["p"] = ""
        h.append(x)

    babak = {"q2": "Babak 2: Sumatra", "h2": "Babak 2: Sumatra", "q3": "Babak 3: Kalimantan", "h3": "Babak 3: Kalimantan", "q4": "Babak 4: Bali sampai Sulawesi", "h4": "Babak 4: Bali sampai Sulawesi", "q5": "Babak 5: Maluku dan Papua", "h5": "Babak 5: Maluku dan Papua"}
    nama_quest = {q["id"]: q["nama"] for q in GAME["quest"]}
    for q in GAME["quest"]:
        langkah = []
        for t in q["langkah"]:
            for a, b in TOMBOL.items():
                t = t.replace(a, b)
            langkah.append(t)
        w = q["hadiah"]
        hadiah = [f"{int(w['exp'])} EXP", f"{int(w['gold'])} gold"]
        if "racikan" in w:
            hadiah.append("1 racikan acak" if w["racikan"] == "acak" else tautan("racikan", GAME["racikan"][w["racikan"]]["nama"]))
        for k, n in [("kartu", "kartu profesi"), ("inti", "Inti Elite"), ("bahan", "bahan umum"), ("kunci", "Kunci Retakan")]:
            if k in w:
                hadiah.append(f"{int(w[k])} {n}")
        if "gear" in w:
            hadiah.append("Rompi Relawan" if w["gear"] == "rompi_relawan" else "1 gear")
        x = isi("quest", q["nama"], q["jurnal"], {"Babak": [babak.get(q["id"][:2], "Babak 1: Jawa")], "Jenis": ["Harian" if q["harian"] else "Cerita"]},
            [["Dari", npc[q["pemberi"]][0]], ["Langkah", langkah], ["Hadiah", hadiah], ["Setelah quest", [tautan("quest", nama_quest[s]) for s in q["syarat"]]]])
        x["p"] = ""
        h.append(x)
    return h


def main(berkas):
    wb = openpyxl.load_workbook(berkas, data_only=True)
    T = {n: baris(wb, n) for n in ["Skill", "Racikan", "Profesi", "Gear Unik", "Gear Base", "Affix", "Peta", "Pulau & Raid", "Konsumsi & Bahan", "Crafting", "Rumus"]}
    hasil = []
    nama_skill = {r[0] for r in T["Skill"]}
    nama_unik = {tanpa_kurung(r[0]) for r in T["Gear Unik"]}

    # Hubungan antar tabel
    diubah = {}
    for r in T["Profesi"]:
        for b in (r[3] or "").split("\n"):
            m = re.match(r"-?\s*([^:]+):\s*(.+)", b)
            if m and m[1].strip() in nama_skill:
                diubah.setdefault(m[1].strip(), []).append(f"{tautan('profesi', r[0])}: {m[2]}")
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
            ["Damage dasar", f"{angka(r[10])} di skill level 1, {angka(r[16])} di level 5" if angka(r[10]) not in ("", "-") else ""],
            ["Efek dasar", angka(r[11])],
            ["Tenaga", (biaya if "%" in biaya else biaya) + (" (dicadangkan selama dipasang)" if aura else "") if biaya not in ("", "0") else "Gratis"],
            ["Cooldown", f"{angka(r[13])} detik" if r[13] else "Tanpa cooldown"],
            ["Durasi", f"{angka(r[14])} detik" if r[14] else ""], ["Radius", f"{angka(r[15])} m" if r[15] else ""],
            ["Naik level", [f"Lv{i + 2}: {bersih(x)}" for i, x in enumerate(r[17:21]) if x] + ([f"Lv5, efek khas: {bersih(r[21])}"] if r[21] else [])],
            ["Diubah profesi", diubah.get(nama, "")], ["Slot racikan tambahan", slot],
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
             ["Naik level", bersih(r[11])], ["Bahan", bersih(r[2])]], dapat))

    # Profesi
    for r in T["Profesi"]:
        ubah = []
        for b in (r[3] or "").split("\n"):
            m = re.match(r"-?\s*([^:]+):\s*(.+)", b)
            ubah.append(f"{tautan('skill', m[1].strip()) if m[1].strip() in nama_skill else m[1].strip()}: {m[2]}" if m else b.lstrip("- "))
        hasil.append(isi("profesi", r[0], bersih(r[4]), {"Wilayah": pecah(r[1], r"\+"), "Kata kunci": pecah(r[6])},
            [["Menguatkan", bersih(r[2])], ["Mengubah skill", ubah], ["Skill khas", f"{bersih(r[4])} ({r[8]})"], ["Pasif pemulihan", bersih(r[7])]],
            bersih(r[5]) + " Kartu yang belum dipakai juga bisa dibeli dari pemain lain."))

    # Gear unik
    for r in T["Gear Unik"]:
        nama = tanpa_kurung(r[0])
        slot = pecah(r[4])
        hasil.append(isi("unik", nama, bersih(r[3]), {"Slot": [tanpa_kurung(r[1])], "Kata kunci": pecah(r[6])},
            [["Slot", r[1]], ["Level minimal", angka(r[2])], ["Angka", bersih(r[7])], ["Tambahan slot racikan", [tautan("skill", x) if x in nama_skill else x for x in slot]]],
            bersih(r[5]) + "."))

    for r in T["Gear Base"]:
        hasil.append(isi("gear", r[0], bersih(r[4]), {"Slot": [tanpa_kurung(r[1])], "Fokus": [r[2]]}, [["Level minimal", angka(r[3])], ["Bonus tag", bersih(r[5])]],
            f"Jatuh dari monster mulai level {angka(r[3])}. Rarity: Biasa (tanpa affix), Bagus (1 sampai 2), Langka (3 sampai 5)."))
    for r in T["Affix"]:
        hasil.append(isi("affix", r[0], bersih(r[5]) or f"Muncul di: {r[2]}.", {"Kelompok": [r[1]], "Jenis bonus": [r[6]] if r[6] else []}, [["Slot", r[2]], ["Rentang level 1 sampai 10", bersih(r[3])], ["Rentang level 40 sampai 50", bersih(r[4])]],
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
    for r in T["Rumus"]:
        # Lewati kalkulator contoh hitung: judulnya, baris Masukan, dan baris yang isinya angka.
        if r[0].startswith("Contoh hitung") or r[0] == "Masukan" or isinstance(r[1], (int, float)):
            continue
        hasil.append(isi("rumus", re.sub(r"^\d\.\s*", "", r[0]), bersih(r[1]), {}, [["Catatan", bersih(r[2])]]))

    hasil += dari_game(hasil)

    # Aturan profesi dan tampilan ada di Kerangka, bukan di Rumus
    kerangka = {r[0]: r[1] for r in baris(wb, "Kerangka")}
    hasil.append(isi("rumus", "Aturan profesi dan Pengangguran", bersih(kerangka["Profesi"]), {}, [["Cara dapat", bersih(kerangka["Profesi: cara dapat"])]]))
    hasil.append(isi("rumus", "Tampilan karakter", bersih(kerangka["Tampilan karakter"]), {}, []))

    # Tingkat dan sifat monster dari tab Monster
    tingkat = [f"{r[0]} ({r[1].lower()}): HP {angka(r[2])}x, damage {angka(r[3])}x, ukuran {angka(r[4])}x, EXP {angka(r[5])}x. {bersih(r[7])}. {bersih(r[8]).replace('—', '')}".strip() for r in t_tingkat if isinstance(r[2], (int, float))]
    charge = ", ".join(f"{r[0]} +{angka(r[6])}" for r in t_tingkat)
    hasil.append(isi("rumus", "Tingkat monster", bersih(kerangka["Monster: tingkat"]), {}, [["Pengali", tingkat], ["Charge jamu per kill", charge], ["Sebaran", bersih(t_sebaran)]]))
    hasil.append(isi("rumus", "Sifat monster Elite dan Langka", "Elite membawa 1 sampai 2 sifat, Langka 2 sampai 4.", {}, [[r[0], bersih(r[1])] for r in t_sifat]))

    # Pemeriksaan: tautan harus punya tujuan, id harus unik, dan isi game harus punya halaman
    ada = [f"{e['k']}/{e['id']}" for e in hasil]
    galat = [f"id ganda: {x}" for x in set(ada) if ada.count(x) > 1]
    teks = json.dumps(hasil, ensure_ascii=False)
    galat += [f"tautan putus: {x}" for x in set(re.findall(r"\[\[([^|\]\[]+)\|", teks)) - set(ada)]
    galat += [f"isi game tanpa halaman: {k}/{n}" for k, d in DI_GAME.items() for n in d if f"{k}/{n}" not in ada]
    galat += [f"menyebut tab sheet: {x}" for x in re.findall(r".{20}\btab [A-Z]\w+", teks)]
    if galat:
        print("\n".join(sorted(galat)))
        sys.exit(1)
    (AKAR / "data/wiki.json").write_text(json.dumps(hasil, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    for k in dict.fromkeys(e["k"] for e in hasil):
        print(k, sum(e["k"] == k for e in hasil))


if __name__ == "__main__":
    main(sys.argv[1])
