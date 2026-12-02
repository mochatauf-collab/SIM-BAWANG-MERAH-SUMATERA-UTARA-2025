CREATE TABLE IF NOT EXISTS bawang_merah_kabupaten (
 tahun integer NOT NULL CHECK (tahun = 2025),
 kabupaten text NOT NULL,
 produksi_ton numeric(15,3) NOT NULL CHECK (produksi_ton >= 0),
 luas_panen_ha numeric(15,2) NOT NULL CHECK (luas_panen_ha >= 0),
 sumber_produksi text NOT NULL,
 sumber_luas text NOT NULL,
 PRIMARY KEY (tahun,kabupaten)
);
CREATE TABLE IF NOT EXISTS bawang_merah_kecamatan (
 tahun integer NOT NULL CHECK (tahun = 2025),
 kabupaten text NOT NULL,
 kecamatan text NOT NULL,
 produksi_ton numeric(15,3) CHECK (produksi_ton >= 0),
 luas_panen_ha numeric(15,2) CHECK (luas_panen_ha >= 0),
 sumber_produksi text NOT NULL,
 sumber_luas text NOT NULL,
 PRIMARY KEY (tahun,kabupaten,kecamatan),
 FOREIGN KEY (tahun,kabupaten) REFERENCES bawang_merah_kabupaten(tahun,kabupaten)
);
