extends SceneTree
## Tulis isi game ke satu berkas JSON untuk tools/buat_data.py.
## Jalankan dari folder repo game:
##   godot --headless --path . -s <folder situs>/tools/dump.gd -- <folder situs>/data/game.json

func _init() -> void:
	var h := {"skill": {}, "racikan": {}, "profesi": {}, "unik": {}, "gear": [], "monster": {}, "map": {}, "jamu": Data.JAMU, "mod": Data.MOD_RETAKAN, "quest": [], "npc": {}}
	for id: String in Data.SKILL:
		var s: Dictionary = Data.SKILL[id]
		h.skill[id] = {"nama": s.nama, "lvl": s.lvl, "peran": s.peran, "teks": s.teks, "khas": s.get("khas", ""), "puncak": IsiLevel.PUNCAK.get(id, [""])[0], "t": s.t, "cd": s.cd}
	for id: String in Data.RACIKAN:
		var r: Dictionary = Data.RACIKAN[id]
		var w := {}
		for k: String in r.wujud:
			w[k] = [Data.teks_racikan(id, k, 1), Data.teks_racikan(id, k, 5)]
		h.racikan[id] = {"nama": r.nama, "pulau": Data.pulau_racikan(id), "wujud": w}
	for id: String in Data.PROFESI:
		var p: Dictionary = Data.PROFESI[id]
		h.profesi[id] = {"nama": p.nama, "ubah": p.ubah, "lain": p.lain, "khas": p.khas}
	for id: String in Data.UNIK:
		var u: Dictionary = Data.UNIK[id]
		h.unik[id] = {"nama": u.nama, "lvl": u.lvl, "asal": u.asal, "teks": u.teks}
	for g: Array in Data.GEAR:
		h.gear.append([g[0], g[1], g[2]])
	for id: String in Data.MONSTER:
		var m: Dictionary = Data.MONSTER[id]
		h.monster[id] = {"nama": m.nama, "bos": m.get("bos", false), "elite": m.get("elite", false), "jurus": m.get("jurus", []).map(func(j: Array) -> Array: return [j[1], j[2]])}
	for id: String in Dunia.PETA:
		var d: Dictionary = Dunia.PETA[id]
		h.map[id] = {"nama": d.nama, "level": d.level, "pulau": d.pulau, "aman": d.get("aman", false), "petunjuk": d.get("petunjuk", ""), "khas": Data.racikan_khas(id)}
		if IsiPeta.MAP.has(id):
			var i: Dictionary = IsiPeta.MAP[id]
			h.map[id].merge({"monster": i.get("monster", {}).keys(), "penjaga": i.get("penjaga", []), "bos": i.get("bos", "")})
		elif IsiPeta.KOTA.has(id):
			h.map[id]["orang"] = IsiPeta.KOTA[id].orang
	var cerita: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/cerita.json"))
	for q: Dictionary in cerita.quest:
		h.quest.append({"id": q.id, "nama": q.nama, "pemberi": q.pemberi, "jurnal": q.jurnal, "harian": q.harian, "syarat": q.syarat, "langkah": q.tujuan.map(func(t: Dictionary) -> String: return t.teks), "peta": q.tujuan.map(func(t: Dictionary) -> String: return t.get("peta", t.target if t.jenis == "masuk" else "")), "hadiah": q.hadiah})
	for id: String in cerita.npc:
		h.npc[id] = [cerita.npc[id].nama, cerita.npc[id].peran]
	var f := FileAccess.open(OS.get_cmdline_user_args()[0], FileAccess.WRITE)
	f.store_string(JSON.stringify(h))
	quit()
