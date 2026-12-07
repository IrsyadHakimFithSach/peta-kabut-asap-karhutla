"""
LANGKAH 2 - Visualisasi kabut asap (peta statis + time-lapse)

Gaya peta:
  - laut putih, daratan abu-abu, garis pantai & batas negara hitam
  - asap coklat muda -> coklat tua (makin pekat asap, makin pekat coklatnya)
  - asap tipis dibuat transparan supaya daratan tetap terlihat

pip install xarray netCDF4 matplotlib cartopy numpy
(untuk MP4 perlu ffmpeg; kalau tidak ada, GIF tetap dibuat)
"""
import numpy as np
import pandas as pd
import xarray as xr
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from matplotlib.colors import LinearSegmentedColormap, Normalize
import cartopy.crs as ccrs
import cartopy.feature as cfeature

# ============== PENGATURAN ==============
FILE_NC = "cams_asap_2019_09.nc"      # hasil dari 1_download_data_cams.py
EXTENT = [90, 160, -45, 30]           # [Barat, Timur, Selatan, Utara]
VMIN, VMAX = 0.10, 3.0                # rentang indeks asap (AOD 550 nm)
RATA2_HARIAN = False                  # True = 1 frame per hari (rata-rata harian)
FPS = 8                               # kecepatan time-lapse (frame per detik)
TANGGAL_PETA_STATIS = "2019-09-15"    # tanggal untuk peta statis (rata-rata harian)
# ========================================

# ---------- 1. Baca data ----------
ds = xr.open_dataset(FILE_NC)
tdim = "valid_time" if "valid_time" in ds.dims else "time"
ds = ds.rename({tdim: "waktu"})
ds = ds.squeeze(drop=True)                        # buang dimensi ekstra jika ada
asap = (ds["omaod550"] + ds["bcaod550"]).sortby("latitude")
asap = asap.transpose("waktu", "latitude", "longitude")
if RATA2_HARIAN:
    asap = asap.resample(waktu="1D").mean()

lon, lat = asap["longitude"].values, asap["latitude"].values
print(f"Data: {asap.sizes['waktu']} waktu, grid {len(lat)} x {len(lon)}, "
      f"indeks asap maks = {float(asap.max()):.2f}")

# ---------- 2. Colormap asap: transparan -> coklat muda -> coklat tua ----------
cmap_asap = LinearSegmentedColormap.from_list(
    "asap",
    [
        (0.00, (0.87, 0.78, 0.63, 0.00)),   # tipis sekali: transparan
        (0.10, (0.87, 0.78, 0.63, 0.55)),   # coklat muda
        (0.35, (0.72, 0.53, 0.30, 0.80)),   # coklat sedang
        (0.65, (0.50, 0.32, 0.13, 0.92)),   # coklat tua
        (1.00, (0.28, 0.15, 0.04, 1.00)),   # coklat sangat pekat
    ],
)
cmap_asap.set_under((1, 1, 1, 0))            # di bawah VMIN = tidak digambar
norm = Normalize(vmin=VMIN, vmax=VMAX)


def buat_peta():
    fig = plt.figure(figsize=(9, 10))
    fig.subplots_adjust(left=0.07, right=0.97, top=0.93, bottom=0.06)
    ax = plt.axes(projection=ccrs.PlateCarree())
    ax.set_extent(EXTENT, crs=ccrs.PlateCarree())
    ax.set_facecolor("white")                                       # laut putih
    ax.add_feature(cfeature.LAND.with_scale("50m"),
                   facecolor="#b5b5b5", edgecolor="none", zorder=0)  # darat abu
    ax.add_feature(cfeature.COASTLINE.with_scale("50m"),
                   edgecolor="black", linewidth=0.6, zorder=3)
    ax.add_feature(cfeature.BORDERS.with_scale("50m"),
                   edgecolor="black", linewidth=0.6, zorder=3)
    gl = ax.gridlines(draw_labels=True, linewidth=0.3, color="gray",
                      alpha=0.5, linestyle="--")
    gl.top_labels = gl.right_labels = False
    return fig, ax


def tambah_colorbar(fig, ax, mesh):
    cb = fig.colorbar(mesh, ax=ax, orientation="horizontal", pad=0.05,
                      fraction=0.04, extend="max")
    cb.set_label("Indeks kabut asap (AOD 550 nm: organic matter + black carbon)")
    fig.text(0.5, 0.02, "Sumber data: Copernicus Atmosphere Monitoring Service "
             "(CAMS) Global Reanalysis EAC4", ha="center", fontsize=8,
             color="dimgray")


def label_waktu(t):
    t = pd.Timestamp(t)
    return (f"{t:%d %b %Y %H:%M} UTC  "
            f"({(t + pd.Timedelta(hours=7)):%H:%M} WIB)")


# ---------- 3. Peta statis (rata-rata harian satu tanggal) ----------
harian = asap.sel(waktu=TANGGAL_PETA_STATIS).mean("waktu")
fig, ax = buat_peta()
mesh = ax.pcolormesh(lon, lat, harian.values, cmap=cmap_asap, norm=norm,
                     shading="gouraud", transform=ccrs.PlateCarree(), zorder=2)
tambah_colorbar(fig, ax, mesh)
ax.set_title(f"Kabut Asap Indonesia & Sekitarnya\n"
             f"Rata-rata harian {pd.Timestamp(TANGGAL_PETA_STATIS):%d %B %Y}",
             fontsize=14, fontweight="bold")
fig.savefig("peta_kabut_asap.png", dpi=200, bbox_inches="tight")
plt.close(fig)
print("Peta statis tersimpan: peta_kabut_asap.png")

# ---------- 4. Time-lapse ----------
fig, ax = buat_peta()
mesh = ax.pcolormesh(lon, lat, asap.isel(waktu=0).values, cmap=cmap_asap,
                     norm=norm, shading="gouraud", transform=ccrs.PlateCarree(),
                     zorder=2)
tambah_colorbar(fig, ax, mesh)
judul = ax.set_title("", fontsize=14, fontweight="bold")


def update(i):
    mesh.set_array(asap.isel(waktu=i).values.ravel())
    t = asap["waktu"].values[i]
    teks = (f"{pd.Timestamp(t):%d %B %Y} (rata-rata harian)" if RATA2_HARIAN
            else label_waktu(t))
    judul.set_text(f"Kabut Asap Indonesia & Sekitarnya\n{teks}")
    return mesh, judul


anim = animation.FuncAnimation(fig, update, frames=asap.sizes["waktu"],
                               interval=1000 / FPS, blit=False)

if animation.writers.is_available("ffmpeg"):
    anim.save("timelapse_kabut_asap.mp4", writer="ffmpeg", fps=FPS, dpi=120)
    print("Time-lapse tersimpan: timelapse_kabut_asap.mp4")
anim.save("timelapse_kabut_asap.gif", writer="pillow", fps=FPS, dpi=80)
print("Time-lapse tersimpan: timelapse_kabut_asap.gif")
plt.close(fig)
