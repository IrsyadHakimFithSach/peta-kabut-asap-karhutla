"""
LANGKAH 1 - Download data kabut asap dari Copernicus Atmosphere Data Store (ADS)

Dataset : CAMS global reanalysis (EAC4)  -> cams-global-reanalysis-eac4
Variabel: - organic_matter_aerosol_optical_depth_550nm  (omaod550)
          - black_carbon_aerosol_optical_depth_550nm    (bcaod550)
          Keduanya adalah komponen utama asap kebakaran hutan/lahan (biomass burning).
          Indeks asap = omaod550 + bcaod550  (tanpa satuan, makin besar = makin pekat)

PERSIAPAN (sekali saja):
 1. Daftar akun gratis di https://ads.atmosphere.copernicus.eu
 2. Buka halaman dataset "CAMS global reanalysis (EAC4)" -> tab Download
    -> scroll ke bawah, centang & terima "Terms of use / Licence".
 3. Ambil API key di halaman profil Anda, lalu buat file:
      Windows : C:\\Users\\<nama>\\.cdsapirc
      Linux/Mac: ~/.cdsapirc
    isinya 2 baris:
      url: https://ads.atmosphere.copernicus.eu/api
      key: <API-KEY-ANDA>
 4. pip install cdsapi
"""
import cdsapi

# ============== PENGATURAN ==============
# Contoh: puncak kabut asap Indonesia September 2019 (ganti sesuai kebutuhan,
# misalnya 2015-09-01/2015-10-31 untuk kabut asap besar 2015)
TANGGAL = "2019-09-01/2019-09-30"
JAM = ["00:00", "03:00", "06:00", "09:00", "12:00", "15:00", "18:00", "21:00"]
# Wilayah [Utara, Barat, Selatan, Timur] -> ASEAN + Australia
AREA = [30, 90, -45, 160]
OUTPUT = "cams_asap_2019_09.nc"
# ========================================

client = cdsapi.Client()
client.retrieve(
    "cams-global-reanalysis-eac4",
    {
        "variable": [
            "organic_matter_aerosol_optical_depth_550nm",
            "black_carbon_aerosol_optical_depth_550nm",
        ],
        "date": [TANGGAL],
        "time": JAM,
        "area": AREA,
        "data_format": "netcdf",
    },
    OUTPUT,
)
print("Selesai. File tersimpan:", OUTPUT)
# Catatan: jika file yang terunduh berformat .zip, ekstrak dulu; di dalamnya ada file .nc
