# =========================================
# SISTEM RUMAH SAKIT SEDERHANA
# Rumah Sakit Sehat Selalu
# =========================================
# Fitur:
# 1. Pendaftaran pasien + nomor RM otomatis
# 2. Lihat data pasien
# 3. Cari pasien (No. RM / nama)
# 4. Edit data pasien
# 5. Hapus / batalkan pasien
# 6. Antrian & status pasien
# 7. Farmasi (tambah obat)
# 8. Kasir & pembayaran
# 9. Laporan
# 10. Keluar
#
# Data disimpan otomatis ke data_rumah_sakit.json
# =========================================

import json
import os
from datetime import datetime


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FILE_DATA = os.path.join(BASE_DIR, "data_rumah_sakit.json")

# Biaya dasar per poli
POLI = {
    "1": {"nama": "Umum", "biaya": 50000},
    "2": {"nama": "Gigi", "biaya": 75000},
    "3": {"nama": "Anak", "biaya": 60000},
}

# Daftar obat dan harganya
OBAT = {
    "1": {"nama": "Paracetamol", "harga": 5000},
    "2": {"nama": "Amoxicillin", "harga": 12000},
    "3": {"nama": "Antasida", "harga": 8000},
    "4": {"nama": "OBH", "harga": 15000},
    "5": {"nama": "Vitamin C", "harga": 7000},
}

# Data utama program
data_pasien = []
terakhir_rm = 0


# =========================================
# FUNGSI BANTU

# =========================================

def rupiah(nilai):
    """Mengubah angka menjadi format Rupiah, contoh: Rp 50.000."""
    return "Rp " + f"{int(nilai):,}".replace(",", ".")


def potong(teks, lebar):
    """Memotong teks yang terlalu panjang agar tabel tetap rapi."""
    teks = str(teks)
    if len(teks) <= lebar:
        return teks
    return teks[:lebar - 3] + "..."


def input_teks(prompt):
    """Input teks yang tidak boleh kosong."""
    while True:
        nilai = input(prompt).strip()
        if nilai != "":
            return nilai
        print("  ! Input tidak boleh kosong.")


def input_angka(prompt, minimum, maksimum):
    """Input angka dengan validasi rentang."""
    while True:
        try:
            nilai = int(input(prompt))
        except ValueError:
            print("  ! Input harus berupa angka.")
            continue
        if minimum <= nilai <= maksimum:
            return nilai
        print(f"  ! Masukkan angka antara {minimum} dan {maksimum}.")


def input_ya_tidak(prompt):
    """Input konfirmasi y/t."""
    while True:
        jawab = input(prompt).strip().lower()
        if jawab in ("y", "ya"):
            return True
        if jawab in ("t", "tidak", "n", "no"):
            return False
        print("  ! Jawab dengan y atau t.")


def input_uang(prompt, minimum):
    """Input nominal uang, tidak boleh kurang dari minimum."""
    while True:
        try:
            nilai = int(input(prompt))
        except ValueError:
            print("  ! Masukkan angka tanpa titik atau koma.")
            continue
        if nilai < minimum:
            print(f"  ! Uang kurang {rupiah(minimum - nilai)}.")
            continue
        return nilai


def normalisasi_rm(teks):
    """Membuat input No. RM lebih fleksibel.

    Contoh: '1', '001', 'rm-1', 'RM-001' semuanya menjadi 'rm-001'.
    """
    teks = teks.strip().lower()
    if teks.isdigit():
        return f"rm-{int(teks):03d}"
    if not teks.startswith("rm-"):
        teks = "rm-" + teks
    return teks


# =========================================
# FUNGSI DATA (SIMPAN & MUAT)
# =========================================

def muat_data():
    """Membaca data pasien dari file JSON saat program dijalankan."""
    global data_pasien, terakhir_rm

    if not os.path.exists(FILE_DATA):
        data_pasien = []
        terakhir_rm = 0
        return

    try:
        with open(FILE_DATA, "r", encoding="utf-8") as file:
            data = json.load(file)

        if not isinstance(data, dict):
            raise ValueError("Format file tidak sesuai")

        data_pasien = data.get("pasien", [])
        if not isinstance(data_pasien, list):
            raise ValueError("Daftar pasien tidak valid")

        terakhir_rm = data.get("terakhir_rm", 0)
        if not isinstance(terakhir_rm, int):
            terakhir_rm = 0

        # Pastikan nomor RM baru tidak bentrok dengan data yang sudah ada
        for pasien in data_pasien:
            if not isinstance(pasien, dict):
                continue
            try:
                nomor = int(str(pasien["no_rm"]).split("-")[1])
                if nomor > terakhir_rm:
                    terakhir_rm = nomor
            except (KeyError, IndexError, ValueError):
                continue

    except (json.JSONDecodeError, OSError, ValueError):
        print("\n[PERINGATAN] File data tidak bisa dibaca.")
        print("Program dimulai dengan data kosong.")
        data_pasien = []
        terakhir_rm = 0


def simpan_data():
    """Menyimpan seluruh data pasien ke file JSON."""
    data = {
        "terakhir_rm": terakhir_rm,
        "pasien": data_pasien,
    }
    try:
        with open(FILE_DATA, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=2, ensure_ascii=False)
    except OSError:
        print("\n[PERINGATAN] Gagal menyimpan data ke file.")


def buat_no_rm():
    """Membuat nomor rekam medis baru, contoh: RM-001."""
    global terakhir_rm
    terakhir_rm += 1
    return f"RM-{terakhir_rm:03d}"


def cari_index_pasien(no_rm):
    """Mencari posisi pasien di list berdasarkan No. RM."""
    kunci = normalisasi_rm(no_rm)
    for i in range(len(data_pasien)):
        if normalisasi_rm(data_pasien[i]["no_rm"]) == kunci:
            return i
    return -1


def pilih_pasien():
    """Meminta No. RM pasien. Mengembalikan -1 jika dibatalkan."""
    while True:
        no_rm = input("Masukkan No. RM pasien (kosong = batal): ").strip()
        if no_rm == "":
            return -1
        index = cari_index_pasien(no_rm)
        if index != -1:
            return index
        print(f"  ! Pasien dengan No. RM {no_rm} tidak ditemukan.")


def hitung_biaya(pasien):
    """Menghitung ulang biaya obat, biaya BPJS, dan total tagihan."""
    biaya_obat = 0
    for item in pasien["obat"]:
        biaya_obat += item["harga"] * item["qty"]

    pasien["biaya_obat"] = biaya_obat

    # BPJS menanggung biaya poli, obat tetap dibayar pasien
    if pasien["penjamin"] == "BPJS":
        pasien["ditanggung_bpjs"] = pasien["biaya_poli"]
    else:
        pasien["ditanggung_bpjs"] = 0

    pasien["total_biaya"] = (
        pasien["biaya_poli"] + biaya_obat - pasien["ditanggung_bpjs"]
    )


def reset_pembayaran(pasien):
    """Mengembalikan status pembayaran menjadi belum bayar."""
    pasien["status_bayar"] = "Belum Bayar"
    pasien["dibayar"] = 0
    pasien["kembalian"] = 0


# =========================================
# FUNGSI TAMPILAN
# =========================================

def tampil_menu():
    print("\n" + "=" * 50)
    print("        SISTEM RUMAH SAKIT SEHAT SELALU")
    print("=" * 50)
    print("-" * 22 + " PASIEN " + "-" * 22)
    print("1.  Daftar Pasien Baru")
    print("2.  Lihat Semua Pasien")
    print("3.  Cari Pasien")
    print("4.  Edit Data Pasien")
    print("5.  Hapus / Batalkan Pasien")
    print("6.  Antrian & Status Pasien")
    print("-" * 22 + " APOTEK " + "-" * 22)
    print("7.  Farmasi (Tambah Obat)")
    print("8.  Kasir & Pembayaran")
    print("9.  Laporan")
    print("10. Keluar")
    print("=" * 50)


def tampilkan_tabel(daftar):
    """Menampilkan data pasien dalam bentuk tabel."""
    if not daftar:
        print("Belum ada data pasien.")
        return

    print("-" * 99)
    print(
        f"{'No RM':<8}"
        f"{'Nama':<20}"
        f"{'Umur':<6}"
        f"{'JK':<11}"
        f"{'Poli':<7}"
        f"{'Penjamin':<10}"
        f"{'Status':<11}"
        f"{'Bayar':<13}"
        f"{'Tagihan':>13}"
    )
    print("-" * 99)

    for pasien in daftar:
        print(
            f"{pasien['no_rm']:<8}"
            f"{potong(pasien['nama'], 19):<20}"
            f"{pasien['umur']:<6}"
            f"{pasien['jk']:<11}"
            f"{pasien['poli']:<7}"
            f"{pasien['penjamin']:<10}"
            f"{pasien['status']:<11}"
            f"{pasien['status_bayar']:<13}"
            f"{rupiah(pasien['total_biaya']):>13}"
        )

    print("-" * 99)
    print(f"Total: {len(daftar)} pasien")


def tampilkan_detail(pasien):
    """Menampilkan rincian satu pasien."""
    print("-" * 50)
    print(f"{'No. RM':<18}: {pasien['no_rm']}")
    print(f"{'Nama':<18}: {pasien['nama']}")
    print(f"{'Umur':<18}: {pasien['umur']}")
    print(f"{'Jenis kelamin':<18}: {pasien['jk']}")
    print(f"{'Poli':<18}: {pasien['poli']}")
    print(f"{'Penjamin':<18}: {pasien['penjamin']}")
    print(f"{'Status':<18}: {pasien['status']}")
    print(f"{'Status bayar':<18}: {pasien['status_bayar']}")
    print(f"{'Tanggal daftar':<18}: {pasien['tanggal']}")
    print(f"{'Biaya poli':<18}: {rupiah(pasien['biaya_poli'])}")
    print(f"{'Biaya obat':<18}: {rupiah(pasien['biaya_obat'])}")

    if pasien["obat"]:
        print(f"{'Obat':<18}:")
        for item in pasien["obat"]:
            subtotal = item["harga"] * item["qty"]
            print(f"  - {item['nama']} x{item['qty']} = {rupiah(subtotal)}")

    if pasien["ditanggung_bpjs"] > 0:
        print(f"{'Ditanggung BPJS':<18}: -{rupiah(pasien['ditanggung_bpjs'])}")

    print(f"{'Total bayar':<18}: {rupiah(pasien['total_biaya'])}")

    if pasien["status_bayar"] == "Lunas":
        print(f"{'Dibayar':<18}: {rupiah(pasien['dibayar'])}")
        print(f"{'Kembalian':<18}: {rupiah(pasien['kembalian'])}")

    print("-" * 50)


def tampil_daftar_obat():
    print("\nDaftar Obat:")
    print("-" * 42)
    for kode, info in OBAT.items():
        print(f"  {kode}. {info['nama']:<15} {rupiah(info['harga'])}")
    print("-" * 42)


def cetak_struk(pasien):
    """Mencetak struk pembayaran sederhana."""
    print("\n" + "=" * 50)
    print("         RUMAH SAKIT SEHAT SELALU")
    print("            STRUK PEMBAYARAN")
    print("=" * 50)
    print(f"{'No. RM':<14}: {pasien['no_rm']}")
    print(f"{'Nama':<14}: {pasien['nama']}")
    print(f"{'Poli':<14}: {pasien['poli']}")
    print(f"{'Penjamin':<14}: {pasien['penjamin']}")
    print(f"{'Tanggal':<14}: {pasien['tanggal']}")
    print("-" * 50)
    print(f"{'Biaya poli':<30}{rupiah(pasien['biaya_poli']):>20}")

    for item in pasien["obat"]:
        subtotal = item["harga"] * item["qty"]
        label = f"{item['nama']} x{item['qty']}"
        print(f"{potong(label, 29):<30}{rupiah(subtotal):>20}")

    if pasien["ditanggung_bpjs"] > 0:
        print(
            f"{'Ditanggung BPJS':<30}"
            f"{'-' + rupiah(pasien['ditanggung_bpjs']):>20}"
        )

    print("-" * 50)
    print(f"{'TOTAL BAYAR':<30}{rupiah(pasien['total_biaya']):>20}")
    print(f"{'TUNAI':<30}{rupiah(pasien['dibayar']):>20}")
    print(f"{'KEMBALIAN':<30}{rupiah(pasien['kembalian']):>20}")
    print("=" * 50)
    print("      Terima kasih, semoga lekas sembuh")
    print("=" * 50)


# =========================================
# FUNGSI PILIHAN
# =========================================

def pilih_jk():
    while True:
        jk = input("Jenis kelamin [L/P] : ").strip().upper()
        if jk == "L":
            return "Laki-laki"
        if jk == "P":
            return "Perempuan"
        print("  ! Masukkan L atau P.")


def pilih_poli():
    print("\nPilih Poli:")
    for kode, info in POLI.items():
        print(f"  {kode}. {info['nama']:<6} ({rupiah(info['biaya'])})")
    pilihan = input_angka("Pilih poli [1-3]: ", 1, 3)
    return str(pilihan)


def pilih_penjamin():
    print("\nJenis pembayaran:")
    print("  1. BPJS (biaya poli ditanggung, obat tetap dibayar)")
    print("  2. Umum / Mandiri")
    pilihan = input_angka("Pilih [1-2]: ", 1, 2)
    if pilihan == 1:
        return "BPJS"
    return "Umum"


# =========================================
# MENU 1: DAFTAR PASIEN
# =========================================

def menu_daftar_pasien():
    print("\n--- PENDAFTARAN PASIEN ---")
    nama = input_teks("Nama pasien        : ")
    umur = input_angka("Umur pasien        : ", 0, 150)
    jk = pilih_jk()
    kode_poli = pilih_poli()
    penjamin = pilih_penjamin()

    pasien = {
        "no_rm": buat_no_rm(),
        "nama": nama,
        "umur": umur,
        "jk": jk,
        "poli": POLI[kode_poli]["nama"],
        "penjamin": penjamin,
        "status": "Menunggu",
        "status_bayar": "Belum Bayar",
        "obat": [],
        "biaya_poli": POLI[kode_poli]["biaya"],
        "biaya_obat": 0,
        "ditanggung_bpjs": 0,
        "total_biaya": 0,
        "dibayar": 0,
        "kembalian": 0,
        "tanggal": datetime.now().strftime("%d-%m-%Y %H:%M"),
    }

    hitung_biaya(pasien)
    data_pasien.append(pasien)
    simpan_data()

    print("\nPendaftaran berhasil!")
    tampilkan_detail(pasien)


# =========================================
# MENU 2: LIHAT PASIEN
# =========================================

def menu_lihat_pasien():
    print("\n--- DATA PASIEN ---")
    tampilkan_tabel(data_pasien)


# =========================================
# MENU 3: CARI PASIEN
# =========================================

def menu_cari_pasien():
    print("\n--- CARI PASIEN ---")
    kata_kunci = input_teks("Masukkan No. RM atau nama: ").lower()

    hasil = []
    for pasien in data_pasien:
        if (
            kata_kunci in pasien["no_rm"].lower()
            or kata_kunci in pasien["nama"].lower()
        ):
            hasil.append(pasien)

    if not hasil:
        print("Pasien tidak ditemukan.")
    elif len(hasil) == 1:
        print("\nData ditemukan:")
        tampilkan_detail(hasil[0])
    else:
        print(f"\nDitemukan {len(hasil)} pasien:")
        tampilkan_tabel(hasil)


# =========================================
# MENU 4: EDIT PASIEN
# =========================================

def menu_edit_pasien():
    print("\n--- EDIT DATA PASIEN ---")

    if not data_pasien:
        print("Belum ada pasien terdaftar.")
        return

    tampilkan_tabel(data_pasien)
    index = pilih_pasien()

    if index == -1:
        print("Edit dibatalkan.")
        return

    pasien = data_pasien[index]

    while True:
        print("\nData pasien saat ini:")
        tampilkan_detail(pasien)
        print("Field yang bisa diubah:")
        print("1. Nama")
        print("2. Umur")
        print("3. Jenis kelamin")
        print("4. Poli")
        print("5. Penjamin")
        print("0. Selesai edit")

        pilihan = input_angka("Pilih field [0-5]: ", 0, 5)

        if pilihan == 0:
            break

        biaya_berubah = False

        if pilihan == 1:
            pasien["nama"] = input_teks("Nama baru          : ")
        elif pilihan == 2:
            pasien["umur"] = input_angka("Umur baru          : ", 0, 150)
        elif pilihan == 3:
            pasien["jk"] = pilih_jk()
        elif pilihan == 4:
            kode_poli = pilih_poli()
            pasien["poli"] = POLI[kode_poli]["nama"]
            pasien["biaya_poli"] = POLI[kode_poli]["biaya"]
            biaya_berubah = True
        elif pilihan == 5:
            pasien["penjamin"] = pilih_penjamin()
            biaya_berubah = True

        if biaya_berubah:
            if pasien["status_bayar"] == "Lunas":
                reset_pembayaran(pasien)
                print("  i Status pembayaran direset ke Belum Bayar karena biaya berubah.")
            hitung_biaya(pasien)

        simpan_data()
        print("  Data berhasil diubah.")

    print("Selesai edit.")


# =========================================
# MENU 5: HAPUS PASIEN
# =========================================

def menu_hapus_pasien():
    print("\n--- HAPUS / BATALKAN PASIEN ---")

    if not data_pasien:
        print("Belum ada pasien terdaftar.")
        return

    tampilkan_tabel(data_pasien)
    index = pilih_pasien()

    if index == -1:
        print("Penghapusan dibatalkan.")
        return

    pasien = data_pasien[index]

    print("\nData yang akan dihapus:")
    tampilkan_detail(pasien)

    if input_ya_tidak("Yakin ingin menghapus? (y/t): "):
        del data_pasien[index]
        simpan_data()
        print(f"Pasien {pasien['no_rm']} - {pasien['nama']} berhasil dihapus.")
    else:
        print("Penghapusan dibatalkan.")


# =========================================
# MENU 6: ANTRIAN & STATUS
# =========================================

def menu_antrian():
    print("\n--- ANTRIAN & STATUS PASIEN ---")

    while True:
        print("\n1. Panggil antrian berikutnya")
        print("2. Tandai pasien selesai diperiksa")
        print("3. Lihat daftar antrian")
        print("0. Kembali ke menu utama")

        pilihan = input_angka("Pilih [0-3]: ", 0, 3)

        if pilihan == 0:
            return

        if pilihan == 1:
            berikutnya = None
            for pasien in data_pasien:
                if pasien["status"] == "Menunggu":
                    berikutnya = pasien
                    break

            if berikutnya is None:
                print("Tidak ada pasien dengan status Menunggu.")
            else:
                berikutnya["status"] = "Diperiksa"
                simpan_data()
                print("\n" + "*" * 50)
                print(f"  PANGGILAN ANTRIAN: {berikutnya['no_rm']}")
                print(f"  Nama : {berikutnya['nama']}")
                print(f"  Poli : {berikutnya['poli']}")
                print("*" * 50)

        elif pilihan == 2:
            pasien_diperiksa = [
                pasien for pasien in data_pasien
                if pasien["status"] == "Diperiksa"
            ]

            if not pasien_diperiksa:
                print("Tidak ada pasien yang sedang diperiksa.")
            else:
                tampilkan_tabel(pasien_diperiksa)
                index = pilih_pasien()

                if index != -1:
                    pasien = data_pasien[index]
                    if pasien["status"] != "Diperiksa":
                        print(
                            f"  ! Pasien {pasien['no_rm']} berstatus "
                            f"{pasien['status']}, bukan Diperiksa."
                        )
                    else:
                        pasien["status"] = "Selesai"
                        simpan_data()
                        print(
                            f"Pasien {pasien['no_rm']} - {pasien['nama']} "
                            "selesai diperiksa."
                        )

        elif pilihan == 3:
            antrian_aktif = [
                pasien for pasien in data_pasien
                if pasien["status"] in ("Menunggu", "Diperiksa")
            ]

            print("\nDaftar antrian aktif:")
            if not antrian_aktif:
                print("Tidak ada antrian aktif.")
            else:
                tampilkan_tabel(antrian_aktif)


# =========================================
# MENU 7: FARMASI
# =========================================

def menu_farmasi():
    print("\n--- FARMASI / TAMBAH OBAT ---")

    if not data_pasien:
        print("Belum ada pasien terdaftar.")
        return

    tampilkan_tabel(data_pasien)
    index = pilih_pasien()

    if index == -1:
        print("Farmasi dibatalkan.")
        return

    pasien = data_pasien[index]

    if pasien["status_bayar"] == "Lunas":
        print("Pasien ini sudah lunas, obat tidak bisa ditambahkan lagi.")
        return

    while True:
        print(
            f"\nPasien: {pasien['no_rm']} - {pasien['nama']} "
            f"| Biaya obat saat ini: {rupiah(pasien['biaya_obat'])}"
        )
        tampil_daftar_obat()

        kode = input("Pilih kode obat (0 untuk selesai): ").strip()

        if kode == "0":
            break

        if kode not in OBAT:
            print("  ! Kode obat tidak valid.")
            continue

        qty = input_angka("Jumlah obat        : ", 1, 99)
        nama_obat = OBAT[kode]["nama"]
        harga_obat = OBAT[kode]["harga"]

        # Kalau obat yang sama sudah ada, tambahkan jumlahnya saja
        ketemu = False
        for item in pasien["obat"]:
            if item["nama"] == nama_obat:
                item["qty"] += qty
                ketemu = True
                break

        if not ketemu:
            pasien["obat"].append({
                "nama": nama_obat,
                "harga": harga_obat,
                "qty": qty,
            })

        hitung_biaya(pasien)
        simpan_data()

        print(
            f"  + {nama_obat} x{qty} ditambahkan. "
            f"Biaya obat: {rupiah(pasien['biaya_obat'])}"
        )

    hitung_biaya(pasien)
    simpan_data()
    print(f"\nTotal obat untuk {pasien['nama']}: {rupiah(pasien['biaya_obat'])}")


# =========================================
# MENU 8: KASIR
# =========================================

def menu_kasir():
    print("\n--- KASIR & PEMBAYARAN ---")

    if not data_pasien:
        print("Belum ada pasien terdaftar.")
        return

    tampilkan_tabel(data_pasien)
    index = pilih_pasien()

    if index == -1:
        print("Pembayaran dibatalkan.")
        return

    pasien = data_pasien[index]
    hitung_biaya(pasien)

    if pasien["status_bayar"] == "Lunas":
        print(f"Pasien {pasien['no_rm']} - {pasien['nama']} sudah LUNAS.")
        return

    print("\nRincian pembayaran:")
    print("-" * 50)
    label_poli = "Biaya poli (" + pasien["poli"] + ")"
    print(f"{label_poli:<30}{rupiah(pasien['biaya_poli']):>20}")

    for item in pasien["obat"]:
        subtotal = item["harga"] * item["qty"]
        label = f"{item['nama']} x{item['qty']}"
        print(f"{potong(label, 29):<30}{rupiah(subtotal):>20}")

    if pasien["ditanggung_bpjs"] > 0:
        print(
            f"{'Ditanggung BPJS':<30}"
            f"{'-' + rupiah(pasien['ditanggung_bpjs']):>20}"
        )

    print("-" * 50)
    print(f"{'TOTAL DIBAYAR':<30}{rupiah(pasien['total_biaya']):>20}")
    print("-" * 50)

    # Kalau BPJS dan tidak ada obat, totalnya nol
    if pasien["total_biaya"] == 0:
        print("\nTotal yang harus dibayar Rp 0 (ditanggung BPJS penuh).")
        pasien["dibayar"] = 0
        pasien["kembalian"] = 0
        pasien["status_bayar"] = "Lunas"
        simpan_data()
        cetak_struk(pasien)
        return

    uang_bayar = input_uang("Uang bayar (Rp)    : ", pasien["total_biaya"])

    pasien["dibayar"] = uang_bayar
    pasien["kembalian"] = uang_bayar - pasien["total_biaya"]
    pasien["status_bayar"] = "Lunas"
    simpan_data()

    print("\nPembayaran berhasil.")
    cetak_struk(pasien)


# =========================================
# MENU 9: LAPORAN
# =========================================

def menu_laporan():
    print("\n--- LAPORAN ---")

    if not data_pasien:
        print("Belum ada data pasien.")
        return

    total_pasien = len(data_pasien)
    jumlah_status = {"Menunggu": 0, "Diperiksa": 0, "Selesai": 0}
    jumlah_poli = {}
    jumlah_penjamin = {"BPJS": 0, "Umum": 0}

    for info in POLI.values():
        jumlah_poli[info["nama"]] = 0

    for pasien in data_pasien:
        status = pasien["status"]
        jumlah_status[status] = jumlah_status.get(status, 0) + 1

        poli = pasien["poli"]
        jumlah_poli[poli] = jumlah_poli.get(poli, 0) + 1

        penjamin = pasien["penjamin"]
        jumlah_penjamin[penjamin] = jumlah_penjamin.get(penjamin, 0) + 1

    total_tagihan = 0
    sudah_dibayar = 0
    ditanggung_bpjs = 0
    nilai_belum_bayar = 0
    jumlah_belum_bayar = 0

    for pasien in data_pasien:
        total_tagihan += pasien["total_biaya"]
        ditanggung_bpjs += pasien["ditanggung_bpjs"]

        if pasien["status_bayar"] == "Lunas":
            # Pendapatan dihitung dari tagihan, bukan uang tunai
            # (uang tunai sudah dikurangi kembalian)
            sudah_dibayar += pasien["total_biaya"]
        else:
            nilai_belum_bayar += pasien["total_biaya"]
            jumlah_belum_bayar += 1

    print("\n--- RINGKASAN PASIEN ---")
    print(f"{'Total pasien':<20}: {total_pasien}")
    print(f"{'Menunggu':<20}: {jumlah_status.get('Menunggu', 0)}")
    print(f"{'Diperiksa':<20}: {jumlah_status.get('Diperiksa', 0)}")
    print(f"{'Selesai':<20}: {jumlah_status.get('Selesai', 0)}")

    print("\n--- PASIEN PER POLI ---")
    for nama_poli, jumlah in jumlah_poli.items():
        print(f"{nama_poli:<20}: {jumlah} pasien")

    print("\n--- PENJAMIN ---")
    print(f"{'BPJS':<20}: {jumlah_penjamin.get('BPJS', 0)} pasien")
    print(f"{'Umum':<20}: {jumlah_penjamin.get('Umum', 0)} pasien")

    print("\n--- KEUANGAN ---")
    print(f"{'Total tagihan':<20}: {rupiah(total_tagihan)}")
    print(f"{'Sudah dibayar':<20}: {rupiah(sudah_dibayar)}")
    print(
        f"{'Belum dibayar':<20}: {rupiah(nilai_belum_bayar)} "
        f"({jumlah_belum_bayar} pasien)"
    )
    print(f"{'Ditanggung BPJS':<20}: {rupiah(ditanggung_bpjs)}")


# =========================================
# PROGRAM UTAMA
# =========================================

def main():
    muat_data()

    print("\nSelamat datang di Sistem Informasi RS. Kota Hujan")
    if data_pasien:
        print(f"{len(data_pasien)} data pasien berhasil dimuat.")
    else:
        print("Belum ada data pasien.")

    while True:
        tampil_menu()
        pilihan = input_angka("Pilih menu [1-10]: ", 1, 10)

        if pilihan == 1:
            menu_daftar_pasien()
        elif pilihan == 2:
            menu_lihat_pasien()
        elif pilihan == 3:
            menu_cari_pasien()
        elif pilihan == 4:
            menu_edit_pasien()
        elif pilihan == 5:
            menu_hapus_pasien()
        elif pilihan == 6:
            menu_antrian()
        elif pilihan == 7:
            menu_farmasi()
        elif pilihan == 8:
            menu_kasir()
        elif pilihan == 9:
            menu_laporan()
        elif pilihan == 10:
            simpan_data()
            print("\nTerima kasih. Data telah disimpan. Program selesai.")
            break


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        simpan_data()
        print("\n\nProgram dihentikan. Data telah disimpan.")