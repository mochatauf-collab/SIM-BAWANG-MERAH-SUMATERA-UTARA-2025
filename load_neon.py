"""Validate and load the two CSVs into Neon. Run from project root."""
from pathlib import Path
from decimal import Decimal
import csv
import os
import getpass
import psycopg

ROOT=Path(__file__).resolve().parent

def read_rows(filename, district=False):
    with (ROOT/'data'/filename).open(encoding='utf-8-sig',newline='') as f:
        rows=list(csv.DictReader(f))
    seen=set()
    for row in rows:
        row['tahun']=int(row['tahun']); assert row['tahun']==2025, 'Tahun bukan 2025'
        keys=('tahun','kabupaten','kecamatan') if district else ('tahun','kabupaten')
        for key in keys[1:]:
            row[key]=row[key].strip(); assert row[key], 'Nama wilayah kosong'
        key=tuple(row[k] for k in keys); assert key not in seen, f'Duplikat: {key}'; seen.add(key)
        for col in ('produksi_ton','luas_panen_ha'):
            row[col]=Decimal(row[col]) if row[col].strip() else None
            assert district or row[col] is not None, f'Agregat kosong: {key}'
            assert row[col] is None or row[col]>=0, f'Angka negatif: {key}'
        assert row['sumber_produksi'] and row['sumber_luas'], 'Sumber kosong'
    return rows

def validate():
    kab=read_rows('kabupaten_2025.csv'); kec=read_rows('kecamatan_2025.csv',True)
    assert len(kab)==33, 'Harus ada 33 kabupaten/kota'
    parents={r['kabupaten']:r for r in kab}
    assert all(r['kabupaten'] in parents for r in kec), 'Nama kabupaten kecamatan tidak cocok'
    p=sum(r['produksi_ton'] for r in kab); a=sum(r['luas_panen_ha'] for r in kab)
    assert abs(p-Decimal('52095.305'))<=Decimal('0.05'), f'Produksi tidak cocok: {p}'
    assert abs(a-Decimal('3447.16'))<=Decimal('0.01'), f'Luas tidak cocok: {a}'
    for name,parent in parents.items():
        group=[r for r in kec if r['kabupaten']==name]
        for col in ('produksi_ton','luas_panen_ha'):
            total=sum((r[col] for r in group if r[col] is not None),Decimal(0))
            assert total<=parent[col]+Decimal('0.05'), f'{name}: subtotal {col} melebihi induk'
    print('Validasi CSV lulus:',len(kab),'kabupaten/kota;',len(kec),'baris kecamatan;',p,'ton;',a,'ha')
    return kab,kec

def load(dsn):
    kab,kec=validate()
    with psycopg.connect(dsn,connect_timeout=15) as conn:
        with conn.cursor() as cur:
            cur.execute((ROOT/'schema.sql').read_text())
            # Upsert, bukan append; impor ulang tidak menambah baris ganda.
            for table,rows,keys in [('bawang_merah_kabupaten',kab,['tahun','kabupaten']),('bawang_merah_kecamatan',kec,['tahun','kabupaten','kecamatan'])]:
                if not rows: continue
                cols=keys+['produksi_ton','luas_panen_ha','sumber_produksi','sumber_luas']
                update=', '.join(f'{c}=EXCLUDED.{c}' for c in cols if c not in keys)
                q=f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join(['%s']*len(cols))}) ON CONFLICT ({', '.join(keys)}) DO UPDATE SET {update}"
                cur.executemany(q,[tuple(r[c] for c in cols) for r in rows])
            cur.execute('SELECT COUNT(*), SUM(produksi_ton), SUM(luas_panen_ha) FROM bawang_merah_kabupaten WHERE tahun=2025')
            print('Database:',cur.fetchone())
            cur.execute('SELECT kabupaten, COUNT(*), SUM(produksi_ton), SUM(luas_panen_ha) FROM bawang_merah_kecamatan GROUP BY kabupaten ORDER BY kabupaten')
            for row in cur.fetchall(): print(row)
    print('Transaksi berhasil disimpan.')

if __name__=='__main__':
    dsn=os.getenv('DATABASE_URL') or getpass.getpass('Tempel connection string Neon: ')
    load(dsn)
