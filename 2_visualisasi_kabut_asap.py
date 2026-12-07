"""
LANGKAH 2 - Visualisasi kabut asap sekitar Indonesia (peta statis + time-lapse 30 hari)

Gaya peta (mengikuti contoh):
  - area dipotong sekitar Indonesia (Sumatra s.d. perbatasan Papua)
  - laut putih, daratan abu-abu, batas negara & pantai hitam, batas provinsi abu tua
  - asap coklat muda -> coklat tua (makin pekat asap, makin pekat coklatnya)

pip install xarray netCDF4 matplotlib cartopy numpy pandas
(untuk MP4 perlu ffmpeg; kalau tidak ada, GIF tetap dibuat)
"""
import os
import urllib.request
import pandas as pd
import xarray as xr
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap, PowerNorm
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import cartopy.io.shapereader as shpreader

# ============== PENGATURAN ==============
FILE_NC = "cams_asap_30hari.nc"       # hasil dari 1_download_data_cams.py
EXTENT = [93, 142, -13, 9]            # [Barat, Timur, Selatan, Utara] fokus Indonesia
VARIABEL = "om"                       # "om"    = organic matter AOD (dipakai CAMS utk asap)
                                      # "om+bc" = organic matter + black carbon
                                      # "total" = total AOD (semua aerosol; lebih luas & pekat)
VMIN, VMAX = 0.08, 1.5                # rentang warna: >= VMAX sudah coklat paling tua
GAMMA = 0.6                           # < 1 = asap tipis lebih terlihat (1 = linear)
TAMPILKAN_PROVINSI = True             # garis batas provinsi Indonesia (seperti contoh)
FPS = 8                               # frame per detik -> 30 hari x 4 frame = 15 detik
FONT_JUDUL = "Poppins-Bold.ttf"       # otomatis diunduh sekali dari Google Fonts
LEBAR_PX = 1080                       # = lebar feed IG -> tempel mentok kiri-kanan (GIF 2/3-nya)
SAFE_X_PX = 60                        # area kosong kiri & kanan di luar safe area (px);
                                      # grid profil IG memotong ~34 px tiap sisi (3:4)
DPI = 120
# ========================================

# tinggi figure mengikuti isi saja (judul + peta + playhead), tanpa ruang kosong
ATAS, BAWAH = 90, 120                 # ruang judul di atas & playhead di bawah peta (px)
LEBAR_PETA = LEBAR_PX - 2 * SAFE_X_PX
TINGGI_PETA = LEBAR_PETA * (EXTENT[3] - EXTENT[2]) / (EXTENT[1] - EXTENT[0])
TINGGI_PX = round((ATAS + TINGGI_PETA + BAWAH) / 2) * 2   # genap (syarat MP4 H.264)

if not os.path.exists(FONT_JUDUL):
    urllib.request.urlretrieve(
        "https://github.com/google/fonts/raw/main/ofl/poppins/Poppins-Bold.ttf",
        FONT_JUDUL)
font_manager.fontManager.addfont(FONT_JUDUL)            # -> fontfamily="Poppins"

# ---------- 1. Baca data ----------
ds = xr.open_dataset(FILE_NC)
# Struktur waktu berbeda antar dataset CAMS -> samakan jadi dimensi "waktu"
if "forecast_reference_time" in ds.dims:          # dataset forecasts (analysis)
    if "forecast_period" in ds.dims:
        ds = ds.isel(forecast_period=0)
    ds = ds.drop_vars("valid_time", errors="ignore")
    ds = ds.rename({"forecast_reference_time": "waktu"})
else:                                             # dataset reanalysis EAC4
    tdim = "valid_time" if "valid_time" in ds.dims else "time"
    ds = ds.rename({tdim: "waktu"})
ds = ds.squeeze(drop=True).sortby("waktu")

pilihan = {"om": ["omaod550"], "om+bc": ["omaod550", "bcaod550"],
           "total": ["aod550"]}[VARIABEL]
asap = sum(ds[v] for v in pilihan).sortby("latitude")
asap = asap.transpose("waktu", "latitude", "longitude")
# potong hanya 30 hari terakhir yang ada di file
akhir = pd.Timestamp(asap["waktu"].values[-1])
asap = asap.sel(waktu=slice(akhir - pd.Timedelta(days=29, hours=23), akhir))

lon, lat = asap["longitude"].values, asap["latitude"].values
print(f"Data: {asap.sizes['waktu']} frame "
      f"({pd.Timestamp(asap.waktu.values[0]):%d %b} - {akhir:%d %b %Y}), "
      f"indeks asap maks = {float(asap.max()):.2f}")
# Diagnostik: bantu menentukan VMAX (samakan dengan skala visualisasi pembanding)
q = asap.quantile([0.5, 0.9, 0.99]).values
print(f"Sebaran nilai ({VARIABEL}): median={q[0]:.2f}, p90={q[1]:.2f}, "
      f"p99={q[2]:.2f} | VMIN={VMIN}, VMAX={VMAX}")

# ---------- 2. Colormap asap: transparan -> coklat muda -> coklat tua ----------
cmap_asap = LinearSegmentedColormap.from_list(
    "asap",
    [
        (0.00, (0.93, 0.84, 0.72, 0.12)),   # sangat tipis: krem samar
        (0.20, (0.88, 0.70, 0.50, 0.50)),   # coklat muda
        (0.45, (0.78, 0.50, 0.25, 0.85)),   # coklat oranye
        (0.75, (0.50, 0.28, 0.10, 0.95)),   # coklat tua
        (1.00, (0.22, 0.11, 0.03, 1.00)),   # coklat kehitaman (paling pekat)
    ],
)
cmap_asap.set_under((1, 1, 1, 0))
norm = PowerNorm(gamma=GAMMA, vmin=VMIN, vmax=VMAX)

# batas provinsi khusus Indonesia (Natural Earth 10m)
_prov = shpreader.Reader(shpreader.natural_earth(
    "10m", "cultural", "admin_1_states_provinces_lines"))
PROVINSI = cfeature.ShapelyFeature(
    [r.geometry for r in _prov.records()
     if r.attributes.get("ADM0_NAME") == "Indonesia"],
    ccrs.PlateCarree(), facecolor="none")


def buat_peta():
    fig = plt.figure(figsize=(LEBAR_PX / DPI, TINGGI_PX / DPI))
    # peta tepat selebar safe area
    ax = fig.add_axes([SAFE_X_PX / LEBAR_PX, BAWAH / TINGGI_PX,
                       LEBAR_PETA / LEBAR_PX, TINGGI_PETA / TINGGI_PX],
                      projection=ccrs.PlateCarree())
    ax.set_extent(EXTENT, crs=ccrs.PlateCarree())
    ax.set_facecolor("white")                                        # laut putih
    ax.add_feature(cfeature.LAND.with_scale("50m"),
                   facecolor="#b5b5b5", edgecolor="none", zorder=0)   # darat abu
    if TAMPILKAN_PROVINSI:
        ax.add_feature(PROVINSI, edgecolor="#555555", linewidth=0.35, zorder=3)
    ax.add_feature(cfeature.COASTLINE.with_scale("50m"),
                   edgecolor="black", linewidth=0.6, zorder=3)
    ax.add_feature(cfeature.BORDERS.with_scale("50m"),
                   edgecolor="black", linewidth=0.9, zorder=3)
    return fig, ax


BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
         "Agustus", "September", "Oktober", "November", "Desember"]


def label_waktu(t):
    t = pd.Timestamp(t) + pd.Timedelta(hours=7)   # UTC -> WIB
    return f"{t.day} {BULAN[t.month - 1]} {t.year}"  # jam tidak ditampilkan


def gambar(ax, data):
    # imshow + interpolasi bilinear = asap halus tanpa pola kotak/bintik
    dx, dy = abs(lon[1] - lon[0]) / 2, abs(lat[1] - lat[0]) / 2
    return ax.imshow(data, origin="lower", cmap=cmap_asap, norm=norm,
                     extent=[lon.min() - dx, lon.max() + dx,
                             lat.min() - dy, lat.max() + dy],
                     interpolation="bilinear", transform=ccrs.PlateCarree(),
                     zorder=2)


# ---------- 3. Peta statis (hari terakhir) ----------
fig, ax = buat_peta()
gambar(ax, asap.isel(waktu=-1).values)
ax.set_title(label_waktu(akhir), fontsize=20, fontweight="bold",
             fontfamily="Poppins", pad=12)
fig.savefig("peta_kabut_asap.png", dpi=DPI)
plt.close(fig)
print("Peta statis tersimpan: peta_kabut_asap.png")

# ---------- 4. Time-lapse 30 hari ----------
fig, ax = buat_peta()
mesh = gambar(ax, asap.isel(waktu=0).values)
judul = ax.set_title("", fontsize=20, fontweight="bold", fontfamily="Poppins",
                     pad=12)
# playhead: garis waktu (awal - tengah - akhir) + penanda bulat yang bergerak,
# tepat di bawah peta & selebar safe area
n = asap.sizes["waktu"]
titik = [0, n // 2, n - 1]
ax.apply_aspect()                                        # posisi peta sebenarnya
p = ax.get_position()
r = 12 / 72 * DPI / LEBAR_PX            # jari-jari kepala playhead (12 pt) -> fraksi lebar
# garis playhead 45 px di bawah peta (kotak setinggi 40 px)
tl = fig.add_axes([p.x0 + r, p.y0 - 65 / TINGGI_PX, p.width - 2 * r, 40 / TINGGI_PX],
                  facecolor="none")
tl.set_xlim(0, n - 1)
tl.set_ylim(-1, 1)
tl.set_yticks([])
tl.spines[:].set_visible(False)
tl.spines["bottom"].set_position(("data", 0))             # tick menempel di garis
tl.axhline(0, color="#c8c8c8", linewidth=6, solid_capstyle="round", zorder=1)
tl.set_xticks(titik, [label_waktu(asap["waktu"].values[i])
                      for i in titik])                   # "19 Agustus 2026"
tl.tick_params(length=0, pad=9, labelsize=14, labelcolor="#222222")
for lbl, ha in zip(tl.get_xticklabels(), ["left", "center", "right"]):
    lbl.set_ha(ha)                             # tanggal ujung tidak keluar safe area
tl.plot(titik, [0] * 3, "o", markersize=7, color="#9a9a9a", zorder=2,
        clip_on=False)                                    # 3 titik tanggal
kepala, = tl.plot([0], [0], "o", markersize=20, color="#7a4a1e",
                  markeredgecolor="white", markeredgewidth=2.5, zorder=3,
                  clip_on=False)


def update(i):
    mesh.set_data(asap.isel(waktu=i).values)
    judul.set_text(label_waktu(asap["waktu"].values[i]))
    kepala.set_xdata([i])
    return mesh, judul, kepala


anim = animation.FuncAnimation(fig, update, frames=asap.sizes["waktu"],
                               interval=1000 / FPS, blit=False)
if animation.writers.is_available("ffmpeg"):
    anim.save("timelapse_kabut_asap_30hari.mp4", writer="ffmpeg", fps=FPS, dpi=DPI)
    print("Time-lapse tersimpan: timelapse_kabut_asap_30hari.mp4")
anim.save("timelapse_kabut_asap_30hari.gif", writer="pillow", fps=FPS, dpi=80)
print("Time-lapse tersimpan: timelapse_kabut_asap_30hari.gif")
plt.close(fig)
