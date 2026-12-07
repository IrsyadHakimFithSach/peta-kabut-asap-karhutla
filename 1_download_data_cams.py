"""
LANGKAH 1 - Download data kabut asap 2026 dari Copernicus Atmosphere Data Store (ADS)

Dataset : CAMS global atmospheric composition forecasts
          -> cams-global-atmospheric-composition-forecasts
          Dipakai tipe "analysis" (leadtime 0) = kondisi atmosfer terbaik hasil
          gabungan model + observasi satelit. Tersedia 2015 s.d. hari ini,
          resolusi 0,4 derajat.
Variabel: - organic_matter_aerosol_optical_depth_550nm  (omaod550)
          - black_carbon_aerosol_optical_depth_550nm    (bcaod550)
          Indeks asap = omaod550 + bcaod550 (makin besar = makin pekat)

PERSIAPAN (sekali saja):
 1. Daftar akun gratis di https://ads.atmosphere.copernicus.eu
 2. Buka dataset "CAMS global atmospheric composition forecasts" -> tab Download
    -> scroll ke bawah, terima "Terms of use / Licence".
 3. Buat file .cdsapirc (Windows: C:\\Users\\<nama>\\.cdsapirc, Linux/Mac: ~/.cdsapirc):
      url: https://ads.atmosphere.copernicus.eu/api
      key: <API-KEY-ADS-ANDA>
 4. pip install cdsapi xarray netCDF4
"""
import glob
import os
import zipfile
from datetime import date, timedelta

import cdsapi
import xarray as xr

# ============== PENGATURAN ==============
# Otomatis 30 hari terakhir. Data analysis hari ini biasanya belum lengkap,
# jadi tanggal akhir = kemarin.
AKHIR = date.today() - timedelta(days=1)
MULAI = AKHIR - timedelta(days=29)          # total 30 hari
TANGGAL_MULAI, TANGGAL_AKHIR = MULAI.isoformat(), AKHIR.isoformat()
JAM = ["00:00", "06:00", "12:00", "18:00"]  # tiap 6 jam (maks. utk analysis) -> animasi halus
AREA = [10, 92, -14, 143]                   # [Utara, Barat, Selatan, Timur] fokus Indonesia
OUTPUT = "cams_asap_30hari.nc"
# ========================================

ZIP = "cams_asap_30hari.zip"
print(f"Mengunduh {TANGGAL_MULAI} s.d. {TANGGAL_AKHIR} ...")
client = cdsapi.Client()
client.retrieve(
    "cams-global-atmospheric-composition-forecasts",
    {
        "type": "analysis",
        "leadtime_hour": "0",
        "variable": [
            "organic_matter_aerosol_optical_depth_550nm",
            "black_carbon_aerosol_optical_depth_550nm",
            "total_aerosol_optical_depth_550nm",          # untuk opsi VARIABEL="total"
        ],
        "date": f"{TANGGAL_MULAI}/{TANGGAL_AKHIR}",
        "time": JAM,
        "area": AREA,
        "data_format": "netcdf_zip",
    },
    ZIP,
)

# Ekstrak zip lalu gabungkan semua file .nc di dalamnya menjadi satu file
folder = "cams_tmp"
with zipfile.ZipFile(ZIP) as z:
    z.extractall(folder)
files = sorted(glob.glob(os.path.join(folder, "*.nc")))
ds = xr.merge([xr.open_dataset(f) for f in files], compat="override")
ds.to_netcdf(OUTPUT)
print("Selesai. File tersimpan:", OUTPUT, "| variabel:", list(ds.data_vars))

# Ingin rentang tanggal manual? Ganti TANGGAL_MULAI / TANGGAL_AKHIR dengan
# string, misal "2026-08-19" dan "2026-09-17".
