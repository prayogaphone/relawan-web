// Menampilkan versi dan ukuran rilis terbaru. Kalau GitHub tidak bisa dihubungi, teks bawaan di HTML tetap dipakai.
(async () => {
  const tempat = document.querySelector("[data-versi]");
  if (!tempat) return;
  try {
    const r = await fetch("https://api.github.com/repos/prayogaphone/relawan-web/releases/latest");
    if (!r.ok) return;
    const rilis = await r.json();
    const berkas = rilis.assets.find((a) => a.name === "Relawan-windows.zip");
    if (!berkas) return;
    const tanggal = new Date(rilis.published_at).toLocaleDateString("id-ID", { day: "numeric", month: "long", year: "numeric" });
    tempat.textContent = `Versi ${rilis.tag_name.replace(/^v/, "")}, ${Math.round(berkas.size / 1048576)} MB, Windows 64-bit. Rilis ${tanggal}.`;
  } catch {}
})();
