# Pemetaan Spasial-Temporal Kabut Asap Karhutla di Indonesia

Visualisasi sebaran dan pergerakan kabut asap kebakaran hutan dan lahan (karhutla) di Indonesia dari data atmosfer Copernicus (CAMS). Kabut asap berdampak langsung pada kesehatan penduduk, sehingga peta ini dapat menjadi dasar untuk mengestimasi paparan asap per wilayah.

## Data

- **Sumber:** Copernicus Atmosphere Monitoring Service (CAMS), diunduh lewat API Atmosphere Data Store (`cdsapi`).
- **Indeks asap:** Aerosol Optical Depth (AOD) 550 nm komponen bahan organik (`omaod550`), opsional ditambah *black carbon* (`bcaod550`). Nilai makin besar berarti asap makin pekat.
- **Periode 2026:** 30 hari hingga 18 September 2026, dataset *CAMS global atmospheric composition forecasts* (tipe *analysis*), resolusi 0,4°, tiap 6 jam.
- **Periode 2019 (folder `2019/`):** episode karhutla September 2019, dataset *CAMS global reanalysis* (EAC4).
- File NetCDF tidak diunggah karena ukurannya besar. Jalankan skrip unduh untuk mendapatkannya.

## Hasil

![Peta kabut asap 18 September 2026](peta_kabut_asap.png)

![Time-lapse 30 hari](timelapse_kabut_asap_30hari.gif)

- Asap paling pekat pada 18 September 2026 terkonsentrasi di Kalimantan bagian tengah–selatan dan Sumatra bagian tengah–selatan.
- Asap tipis menyebar melewati batas negara ke Semenanjung Malaysia dan Laut Natuna, serta terlihat di Papua bagian selatan.
- Versi video: [`timelapse_kabut_asap_30hari.mp4`](timelapse_kabut_asap_30hari.mp4); episode 2019: [`2019/timelapse_kabut_asap_2019.mp4`](2019/timelapse_kabut_asap_2019.mp4).

## Metode

1. `1_download_data_cams.py` mengunduh 30 hari terakhir untuk area Indonesia, lalu menggabungkan file NetCDF dengan `xarray`.
2. `2_visualisasi_kabut_asap.py` menyeragamkan dimensi waktu, menjumlahkan komponen AOD, dan menggambar peta dengan `Cartopy` (garis pantai, batas negara, batas provinsi Indonesia dari Natural Earth).
3. Skala warna transparan ke coklat tua (`PowerNorm`, gamma 0,6) agar asap tipis tetap terlihat; waktu dikonversi ke WIB.
4. Animasi time-lapse dibuat dengan `matplotlib.animation` (GIF, dan MP4 bila `ffmpeg` tersedia).

## Menjalankan

1. Daftar akun gratis di <https://ads.atmosphere.copernicus.eu>, terima lisensi dataset, lalu simpan API key di `~/.cdsapirc`:
   ```
   url: https://ads.atmosphere.copernicus.eu/api
   key: <API-KEY-ANDA>
   ```
2. Pasang dependensi dan jalankan:
   ```bash
   pip install -r requirements.txt
   python 1_download_data_cams.py
   python 2_visualisasi_kabut_asap.py
   ```

## Pengembangan

Menumpangkan grid kepadatan penduduk (misalnya WorldPop) untuk menghitung jumlah penduduk yang terpapar asap per kabupaten/kota.
