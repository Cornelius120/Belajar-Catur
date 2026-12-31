import datetime
import os
import tkinter as tk
from tkinter import messagebox
import chess
import chess.engine
import chess.pgn
import io
from PIL import Image, ImageTk

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
lokasi_stockfish = os.path.join(BASE_DIR, "engine", "stockfish.exe")
folder_gambar = os.path.join(BASE_DIR, "images")

# ==========================================
# KONFIGURASI VISUAL
# ==========================================
UKURAN_KOTAK_AWAL = 70
WARNA_PILIH = "#829769"
WARNA_SARAN = "#A0C4FF"


class AplikasiCatur:
    # ==========================================
    # FITUR PGN (COPY & EXPORT)
    # ==========================================
    def buat_pgn(self):
        """Membuat string PGN dari permainan saat ini."""
        # 1. Buat objek Game kosong
        game = chess.pgn.Game()

        # 2. Atur header PGN
        game.headers["Event"] = "Catur Offline - Analisis Stockfish"
        game.headers["Site"] = "Lokal"
        game.headers["Date"] = datetime.date.today().strftime("%Y.%m.%d")
        game.headers["Round"] = "1"
        game.headers["White"] = self.info_pemain["putih"]
        game.headers["Black"] = self.info_pemain["hitam"]
        game.headers["Result"] = self._hasil_pgn()

        # 3. Tambahkan semua langkah dari self.papan ke dalam game
        node = game
        for move in self.papan.move_stack:
            node = node.add_variation(move)

        # 4. Ekspor menjadi string PGN
        exporter = chess.pgn.StringExporter(
            headers=True, variations=True, comments=True
        )
        return game.accept(exporter)

    def _hasil_pgn(self):
        """Menentukan hasil akhir PGN (1-0, 0-1, 1/2-1/2, atau *)."""
        if self.papan.is_checkmate():
            if self.papan.turn == chess.WHITE:
                return "0-1"  # Hitam menang
            else:
                return "1-0"  # Putih menang
        elif (
            self.papan.is_stalemate()
            or self.papan.is_insufficient_material()
            or self.papan.is_seventyfive_moves()
            or self.papan.is_fivefold_repetition()
        ):
            return "1/2-1/2"
        else:
            return "*"

    def tampilkan_dialog_pgn(self):
        """Menampilkan dialog dengan teks PGN yang bisa di-copy."""
        pgn_teks = self.buat_pgn()

        dialog = tk.Toplevel(self.root)
        dialog.title("PGN Permainan - Copy untuk Analisis")
        dialog.configure(bg="#2b2b2b")
        dialog.geometry("600x500")
        dialog.transient(self.root)
        dialog.grab_set()

        tk.Label(
            dialog,
            text="📋 PGN Permainan (salin teks di bawah ini):",
            font=("Arial", 12, "bold"),
            fg="white",
            bg="#2b2b2b",
        ).pack(pady=10)

        frame_teks = tk.Frame(dialog, bg="#2b2b2b")
        frame_teks.pack(fill=tk.BOTH, expand=True, padx=15, pady=5)

        scrollbar = tk.Scrollbar(frame_teks)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        text_widget = tk.Text(
            frame_teks,
            font=("Courier", 11),
            bg="#1e1e1e",
            fg="#e0e0e0",
            insertbackground="white",
            wrap=tk.WORD,
            yscrollcommand=scrollbar.set,
        )
        text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=text_widget.yview)

        text_widget.insert(tk.END, pgn_teks)
        text_widget.config(state=tk.NORMAL)

        def copy_semua():
            dialog.clipboard_clear()
            dialog.clipboard_append(pgn_teks)
            dialog.update()
            status_label.config(
                text="✅ PGN berhasil disalin ke clipboard!", fg="#5cb85c"
            )

        def simpan_file():
            from tkinter import filedialog

            path = filedialog.asksaveasfilename(
                defaultextension=".pgn",
                filetypes=[("PGN Files", "*.pgn"), ("All Files", "*.*")],
                initialfile=f"catur_{datetime.date.today().strftime('%Y%m%d_%H%M%S')}.pgn",
            )
            if path:
                try:
                    with open(path, "w", encoding="utf-8") as f:
                        f.write(pgn_teks)
                    status_label.config(
                        text=f"✅ PGN disimpan ke: {os.path.basename(path)}",
                        fg="#5cb85c",
                    )
                except Exception as e:
                    status_label.config(text=f"❌ Gagal menyimpan: {e}", fg="#d9534f")

        frame_tombol = tk.Frame(dialog, bg="#2b2b2b")
        frame_tombol.pack(pady=10)

        tk.Button(
            frame_tombol,
            text="📋 Copy Semua PGN",
            font=("Arial", 11, "bold"),
            bg="#5cb85c",
            fg="white",
            width=20,
            command=copy_semua,
        ).pack(side=tk.LEFT, padx=5)

        tk.Button(
            frame_tombol,
            text="💾 Simpan ke File .pgn",
            font=("Arial", 11, "bold"),
            bg="#337ab7",
            fg="white",
            width=20,
            command=simpan_file,
        ).pack(side=tk.LEFT, padx=5)

        tk.Button(
            frame_tombol,
            text="Tutup",
            font=("Arial", 11),
            bg="#777777",
            fg="white",
            width=10,
            command=dialog.destroy,
        ).pack(side=tk.LEFT, padx=5)

        status_label = tk.Label(
            dialog, text="", font=("Arial", 10), bg="#2b2b2b", fg="white"
        )
        status_label.pack(pady=5)

    def __init__(self, root):
        self.root = root
        self.root.title("Catur Offline - Analisis Stockfish")
        self.root.configure(bg="#2b2b2b")

        self.papan = chess.Board()
        self.warna_pemain = chess.WHITE
        self.pilihan_kotak = None
        self.gerakan_sah = []
        self.langkah_terakhir = None
        self.saran_stockfish = None

        # List untuk menyimpan riwayat langkah (untuk fitur Undo)
        self.riwayat_papan = []

        # Untuk PGN
        self.pgn_terakhir = ""
        self.info_pemain = {"putih": "Aku", "hitam": "Lawan"}

        self.mode_editor = False
        self.bidak_palet = None
        self.hapus_bidak = False

        self.ukuran_kotak_sekarang = UKURAN_KOTAK_AWAL
        self.img_bidak_cache = {}
        self.img_papan_cache = None
        self.img_bidak_palet = {}

        self.load_gambar_asli()

        if not os.path.exists(lokasi_stockfish):
            messagebox.showerror(
                "Error", f"Stockfish tidak ditemukan di:\n{lokasi_stockfish}"
            )
            self.root.destroy()
            return
        self.engine = chess.engine.SimpleEngine.popen_uci(lokasi_stockfish)

        self.root.bind("<Configure>", self.on_resize)
        self.buat_menu_awal()

    def load_gambar_asli(self):
        self.raw_bidak = {}
        bidak_map = {
            "P": "wp",
            "N": "wn",
            "B": "wb",
            "R": "wr",
            "Q": "wq",
            "K": "wk",
            "p": "bp",
            "n": "bn",
            "b": "bb",
            "r": "br",
            "q": "bq",
            "k": "bk",
        }
        for simbol, nama_file in bidak_map.items():
            path = os.path.join(folder_gambar, f"{nama_file}.png")
            if os.path.exists(path):
                self.raw_bidak[simbol] = Image.open(path)

        path_papan = os.path.join(folder_gambar, "board.jpg")
        if os.path.exists(path_papan):
            self.raw_papan = Image.open(path_papan)
        else:
            self.raw_papan = None

    def resize_gambar(self, ukuran_kotak):
        self.img_bidak_cache.clear()
        for simbol, img in self.raw_bidak.items():
            self.img_bidak_cache[simbol] = ImageTk.PhotoImage(
                img.resize((ukuran_kotak, ukuran_kotak), Image.Resampling.LANCZOS)
            )

        ukuran_palet = int(ukuran_kotak * 0.8)
        self.img_bidak_palet.clear()
        for simbol, img in self.raw_bidak.items():
            self.img_bidak_palet[simbol] = ImageTk.PhotoImage(
                img.resize((ukuran_palet, ukuran_palet), Image.Resampling.LANCZOS)
            )

        if self.raw_papan:
            self.img_papan_cache = ImageTk.PhotoImage(
                self.raw_papan.resize(
                    (ukuran_kotak * 8, ukuran_kotak * 8), Image.Resampling.LANCZOS
                )
            )

    def on_resize(self, event):
        if event.widget == self.root and hasattr(self, "canvas"):
            tinggi_tersedia = event.height - 180
            if tinggi_tersedia < 200:
                tinggi_tersedia = 200
            kotak_baru = tinggi_tersedia // 8

            if abs(kotak_baru - self.ukuran_kotak_sekarang) > 5:
                self.ukuran_kotak_sekarang = kotak_baru
                self.resize_gambar(self.ukuran_kotak_sekarang)
                self.canvas.config(
                    width=self.ukuran_kotak_sekarang * 8,
                    height=self.ukuran_kotak_sekarang * 8,
                )
                self.gambar_papan()
                self.update_tombol_palet()

    # ==========================================
    # MANAJEMEN LAYAR (MENU & BERSIH-BERSIH)
    # ==========================================
    def _bersihkan_layar(self):
        if hasattr(self, "frame_menu"):
            self.frame_menu.destroy()
        if hasattr(self, "frame_papan"):
            self.frame_papan.destroy()
        if hasattr(self, "frame_kontrol"):
            self.frame_kontrol.destroy()
        if hasattr(self, "frame_palet"):
            self.frame_palet.destroy()
        if hasattr(self, "canvas"):
            del self.canvas

    def buat_menu_awal(self):
        self._bersihkan_layar()
        self.mode_editor = False
        self.papan = chess.Board()
        self.riwayat_papan = []

        self.frame_menu = tk.Frame(self.root, bg="#2b2b2b", padx=50, pady=50)
        self.frame_menu.pack(expand=True)

        tk.Label(
            self.frame_menu,
            text="Pilih Mode Permainan",
            font=("Arial", 20, "bold"),
            fg="white",
            bg="#2b2b2b",
        ).pack(pady=20)

        tk.Button(
            self.frame_menu,
            text="Main dari Awal (Putih)",
            font=("Arial", 12),
            width=25,
            command=lambda: self.mulai_game(chess.WHITE),
        ).pack(pady=5)

        tk.Button(
            self.frame_menu,
            text="Main dari Awal (Hitam)",
            font=("Arial", 12),
            width=25,
            command=lambda: self.mulai_game(chess.BLACK),
        ).pack(pady=5)

        tk.Label(self.frame_menu, text="", bg="#2b2b2b").pack(pady=5)

        tk.Button(
            self.frame_menu,
            text="⚙️ Atur Posisi Bebas (Editor)",
            font=("Arial", 12, "bold"),
            width=25,
            bg="#4CAF50",
            fg="white",
            command=self.buka_editor,
        ).pack(pady=5)

    def buat_antarmuka_papan(self):
        self.frame_papan = tk.Frame(self.root, bg="#2b2b2b")
        self.frame_papan.pack(side=tk.TOP, expand=True, padx=10, pady=10)

        self.canvas = tk.Canvas(
            self.frame_papan,
            width=self.ukuran_kotak_sekarang * 8,
            height=self.ukuran_kotak_sekarang * 8,
            highlightthickness=0,
        )
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self.klik_papan)

    def buat_kontrol_bawah(self, is_editor=False):
        self.frame_kontrol = tk.Frame(self.root, bg="#2b2b2b", pady=10)
        self.frame_kontrol.pack(fill=tk.X, side=tk.BOTTOM)

        self.label_status = tk.Label(
            self.frame_kontrol,
            text="Menganalisis...",
            font=("Arial", 14, "bold"),
            fg="white",
            bg="#2b2b2b",
        )
        self.label_status.pack()

        self.label_saran = tk.Label(
            self.frame_kontrol, text="", fg="#A0C4FF", bg="#2b2b2b", font=("Arial", 12)
        )
        self.label_saran.pack(pady=5)

        if not is_editor:
            # Frame horizontal untuk menampung semua tombol agar sejajar
            frame_tombol = tk.Frame(self.frame_kontrol, bg="#2b2b2b")
            frame_tombol.pack(pady=5)

            tk.Button(
                frame_tombol,
                text="⏪ Undo 2x (Saya & Lawan)",
                bg="#f0ad4e",
                fg="black",
                font=("Arial", 10, "bold"),
                command=lambda: self.undo_langkah(2),
            ).pack(side=tk.LEFT, padx=5)

            tk.Button(
                frame_tombol,
                text="↩ Undo 1x",
                bg="#5bc0de",
                fg="black",
                font=("Arial", 10, "bold"),
                command=lambda: self.undo_langkah(1),
            ).pack(side=tk.LEFT, padx=5)

            tk.Button(
                frame_tombol,
                text="🏠 Kembali ke Menu",
                command=self.buat_menu_awal,
            ).pack(side=tk.LEFT, padx=5)

            tk.Button(
                frame_tombol,
                text="📋 Copy PGN",
                bg="#9b59b6",
                fg="white",
                font=("Arial", 10, "bold"),
                command=self.tampilkan_dialog_pgn,
            ).pack(side=tk.LEFT, padx=5)

    # ==========================================
    # ALUR GAME & EDITOR
    # ==========================================
    def mulai_game(self, warna):
        self._bersihkan_layar()
        self.mode_editor = False
        self.warna_pemain = warna
        self.info_pemain = {
            "putih": "Aku" if warna == chess.WHITE else "Lawan",
            "hitam": "Aku" if warna == chess.BLACK else "Lawan",
        }
        self.papan = chess.Board()
        self.riwayat_papan = []

        self.resize_gambar(self.ukuran_kotak_sekarang)
        self.buat_antarmuka_papan()
        self.buat_kontrol_bawah(is_editor=False)

        self.reset_state_visual()
        self.gambar_papan()
        self.minta_saran_stockfish()

    def buka_editor(self):
        self._bersihkan_layar()
        self.mode_editor = True
        self.papan = chess.Board(None)
        self.warna_pemain = chess.WHITE
        self.giliran_editor = tk.StringVar(value="Putih")
        self.riwayat_papan = []

        self.resize_gambar(self.ukuran_kotak_sekarang)
        self.buat_antarmuka_papan()
        self.buat_palet_editor()
        self.buat_kontrol_bawah(is_editor=True)

        self.reset_state_visual()
        self.gambar_papan()

    def buat_palet_editor(self):
        self.frame_palet = tk.Frame(self.root, bg="#333333", pady=5)
        self.frame_palet.pack(fill=tk.X, side=tk.BOTTOM)

        btn_kembali = tk.Button(
            self.frame_palet,
            text="↩ Kembali",
            bg="#d9534f",
            fg="white",
            font=("Arial", 10, "bold"),
            command=self.buat_menu_awal,
        )
        btn_kembali.pack(side=tk.LEFT, padx=10, fill=tk.Y)

        btn_selesai = tk.Button(
            self.frame_palet,
            text="▶ Mulai Analisis",
            font=("Arial", 10, "bold"),
            bg="#5cb85c",
            fg="white",
            command=self.selesai_edit,
        )
        btn_selesai.pack(side=tk.RIGHT, padx=10, fill=tk.Y)

        frame_giliran = tk.Frame(self.frame_palet, bg="#333333")
        frame_giliran.pack(side=tk.RIGHT, padx=10, fill=tk.Y)
        tk.Label(
            frame_giliran,
            text="Giliran Jalan:",
            fg="white",
            bg="#333333",
            font=("Arial", 10),
        ).pack(side=tk.LEFT)
        dropdown = tk.OptionMenu(frame_giliran, self.giliran_editor, "Putih", "Hitam")
        dropdown.config(bg="#444444", fg="white", font=("Arial", 10), width=6)
        dropdown["menu"].config(bg="#444444", fg="white")
        dropdown.pack(side=tk.LEFT, padx=5)

        scroll_frame = tk.Frame(self.frame_palet, bg="#333333")
        scroll_frame.pack(side=tk.LEFT, expand=True, fill=tk.BOTH, padx=5)

        self.canvas_palet = tk.Canvas(
            scroll_frame, bg="#333333", height=60, highlightthickness=0
        )
        scrollbar = tk.Scrollbar(
            scroll_frame, orient=tk.HORIZONTAL, command=self.canvas_palet.xview
        )
        self.canvas_palet.configure(xscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        self.canvas_palet.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        self.frame_dalam_palet = tk.Frame(self.canvas_palet, bg="#333333")
        self.canvas_palet.create_window(
            (0, 0), window=self.frame_dalam_palet, anchor="nw"
        )

        tk.Label(
            self.frame_dalam_palet,
            text="Pilih Bidak:",
            fg="white",
            bg="#333333",
            font=("Arial", 10),
        ).pack(side=tk.LEFT, padx=5)

        urutan_bidak = ["K", "Q", "R", "B", "N", "P", "k", "q", "r", "b", "n", "p"]
        self.tombol_palet = {}

        for simbol in urutan_bidak:
            if simbol in self.img_bidak_palet:
                btn = tk.Button(
                    self.frame_dalam_palet,
                    image=self.img_bidak_palet[simbol],
                    bd=0,
                    bg="#444444",
                    relief="flat",
                    command=lambda s=simbol: self.pilih_palet(s),
                )
                btn.pack(side=tk.LEFT, padx=2, pady=5)
                self.tombol_palet[simbol] = btn

        self.btn_hapus = tk.Button(
            self.frame_dalam_palet,
            text="❌ Hapus",
            font=("Arial", 10),
            bg="#d9534f",
            fg="white",
            command=self.pilih_penghapus,
        )
        self.btn_hapus.pack(side=tk.LEFT, padx=10, pady=5)

        self.frame_dalam_palet.update_idletasks()
        self.canvas_palet.config(scrollregion=self.canvas_palet.bbox("all"))

    def update_tombol_palet(self):
        if hasattr(self, "tombol_palet"):
            for simbol, btn in self.tombol_palet.items():
                if simbol in self.img_bidak_palet:
                    btn.config(image=self.img_bidak_palet[simbol])
            if hasattr(self, "canvas_palet") and self.canvas_palet.winfo_exists():
                self.frame_dalam_palet.update_idletasks()
                self.canvas_palet.config(scrollregion=self.canvas_palet.bbox("all"))

    def pilih_palet(self, simbol):
        self.bidak_palet = simbol
        self.hapus_bidak = False
        self.btn_hapus.config(bg="#d9534f")

    def pilih_penghapus(self):
        self.bidak_palet = None
        self.hapus_bidak = True
        self.btn_hapus.config(bg="#ffc107")

    def selesai_edit(self):
        if not self.papan.pieces(chess.KING, chess.WHITE) or not self.papan.pieces(
            chess.KING, chess.BLACK
        ):
            messagebox.showwarning(
                "Peringatan", "Papan harus memiliki 1 Raja Putih dan 1 Raja Hitam!"
            )
            return

        papan_edit = self.papan.copy()
        giliran_pilihan = self.giliran_editor.get()

        self._bersihkan_layar()
        self.mode_editor = False

        self.papan = papan_edit
        self.papan.turn = chess.WHITE if giliran_pilihan == "Putih" else chess.BLACK
        self.info_pemain = {"putih": "Putih", "hitam": "Hitam"}
        self.riwayat_papan = []  # Reset history karena ini posisi baru

        self.buat_antarmuka_papan()
        self.buat_kontrol_bawah(is_editor=False)
        self.reset_state_visual()
        self.gambar_papan()

        self.label_status.config(text="Posisi Siap. Menghitung...")
        self.root.after(500, self.minta_saran_stockfish)

    # ==========================================
    # FITUR UNDO (MUNDUR LANGKAH)
    # ==========================================
    def undo_langkah(self, jumlah):
        if self.mode_editor:
            return  # Tidak bisa undo di mode editor (gunakan tombol hapus)

        berhasil = 0
        for _ in range(jumlah):
            if len(self.riwayat_papan) > 0:
                self.papan.pop()  # Kembalikan state papan
                self.riwayat_papan.pop()  # Hapus dari riwayat
                berhasil += 1
            else:
                break

        if berhasil > 0:
            self.reset_state_visual()
            self.gambar_papan()
            self.minta_saran_stockfish()
        else:
            messagebox.showinfo("Info", "Tidak ada langkah yang bisa dibatalkan.")

    # ==========================================
    # LOGIKA VISUAL & INTERAKSI
    # ==========================================
    def reset_state_visual(self):
        self.pilihan_kotak = None
        self.gerakan_sah = []
        self.langkah_terakhir = None
        self.saran_stockfish = None

    def gambar_papan(self):
        if not hasattr(self, "canvas"):
            return
        self.canvas.delete("all")
        if self.img_papan_cache:
            self.canvas.create_image(0, 0, anchor=tk.NW, image=self.img_papan_cache)

        balik = (self.warna_pemain == chess.BLACK) and not self.mode_editor
        ukuran = self.ukuran_kotak_sekarang

        for baris in range(8):
            for kolom in range(8):
                if balik:
                    papan_baris = baris
                    papan_kolom = 7 - kolom
                else:
                    papan_baris = 7 - baris
                    papan_kolom = kolom

                sq = chess.square(papan_kolom, papan_baris)
                warna_highlight = None
                if self.pilihan_kotak == sq:
                    warna_highlight = WARNA_PILIH
                elif self.langkah_terakhir and sq in [
                    self.langkah_terakhir.from_square,
                    self.langkah_terakhir.to_square,
                ]:
                    warna_highlight = WARNA_PILIH
                elif self.saran_stockfish and sq in [
                    self.saran_stockfish.from_square,
                    self.saran_stockfish.to_square,
                ]:
                    warna_highlight = WARNA_SARAN

                if warna_highlight:
                    x1, y1 = kolom * ukuran, baris * ukuran
                    self.canvas.create_rectangle(
                        x1,
                        y1,
                        x1 + ukuran,
                        y1 + ukuran,
                        fill=warna_highlight,
                        stipple="gray50",
                        outline="",
                    )

                bidak = self.papan.piece_at(sq)
                if bidak and bidak.symbol() in self.img_bidak_cache:
                    x, y = kolom * ukuran, baris * ukuran
                    self.canvas.create_image(
                        x, y, anchor=tk.NW, image=self.img_bidak_cache[bidak.symbol()]
                    )

        if not self.mode_editor and hasattr(self, "label_status"):
            giliran_teks = "PUTIH" if self.papan.turn == chess.WHITE else "HITAM"
            self.label_status.config(text=f"Giliran: {giliran_teks}")
            if self.papan.is_game_over():
                self.label_status.config(text="PERMAINAN SELESAI")

    def tanya_promosi(self):
        pilihan = {"nilai": None}
        popup = tk.Toplevel(self.root)
        popup.title("Pilih Promosi")
        popup.configure(bg="#2b2b2b")
        popup.resizable(False, False)

        tk.Label(
            popup,
            text="Pilih bidak promosi:",
            font=("Arial", 12),
            bg="#2b2b2b",
            fg="white",
        ).pack(pady=10)
        frame_pilihan = tk.Frame(popup, bg="#2b2b2b")
        frame_pilihan.pack(padx=20, pady=10)

        bidak_promosi = [
            (chess.QUEEN, "Q"),
            (chess.ROOK, "R"),
            (chess.BISHOP, "B"),
            (chess.KNIGHT, "N"),
        ]

        for tipe, simbol in bidak_promosi:
            img = self.img_bidak_palet[simbol]

            def pilih(t=tipe):
                pilihan["nilai"] = t
                popup.destroy()

            btn = tk.Button(frame_pilihan, image=img, bd=0, bg="#444444", command=pilih)
            btn.pack(side=tk.LEFT, padx=5)

        popup.transient(self.root)
        popup.grab_set()
        self.root.wait_window(popup)
        return pilihan["nilai"]

    def klik_papan(self, event):
        if not self.mode_editor and self.papan.is_game_over():
            return

        ukuran = self.ukuran_kotak_sekarang
        kolom, baris = event.x // ukuran, event.y // ukuran

        balik = (self.warna_pemain == chess.BLACK) and not self.mode_editor
        if balik:
            papan_baris, papan_kolom = baris, 7 - kolom
        else:
            papan_baris, papan_kolom = 7 - baris, kolom

        sq = chess.square(papan_kolom, papan_baris)

        if self.mode_editor:
            if self.hapus_bidak:
                self.papan.remove_piece_at(sq)
            elif self.bidak_palet:
                self.papan.remove_piece_at(sq)
                warna_bidak = chess.WHITE if self.bidak_palet.isupper() else chess.BLACK
                bidak_baru = chess.Piece.from_symbol(self.bidak_palet.lower())
                bidak_baru.color = warna_bidak
                self.papan.set_piece_at(sq, bidak_baru)
            self.gambar_papan()
            return

        if self.pilihan_kotak is None:
            bidak = self.papan.piece_at(sq)
            if bidak:
                self.pilihan_kotak = sq
                self.gerakan_sah = [
                    m.to_square for m in self.papan.legal_moves if m.from_square == sq
                ]
                self.gambar_papan()
        else:
            if self.pilihan_kotak == sq:
                self.reset_state_visual()
                self.gambar_papan()
                return

            gerakan = chess.Move(self.pilihan_kotak, sq)

            # Cek Promosi
            if (
                self.papan.piece_at(self.pilihan_kotak)
                and self.papan.piece_at(self.pilihan_kotak).symbol().lower() == "p"
            ):
                if (self.papan.turn == chess.WHITE and chess.square_rank(sq) == 7) or (
                    self.papan.turn == chess.BLACK and chess.square_rank(sq) == 0
                ):
                    bidak_pilih = self.tanya_promosi()
                    if bidak_pilih:
                        gerakan = chess.Move(
                            self.pilihan_kotak, sq, promotion=bidak_pilih
                        )
                    else:
                        self.reset_state_visual()
                        self.gambar_papan()
                        return

            if gerakan in self.papan.legal_moves:
                # Simpan state papan ke riwayat SEBELUM melangkah
                self.riwayat_papan.append(self.papan.copy())

                self.papan.push(gerakan)
                self.langkah_terakhir = gerakan
                self.reset_state_visual()
                self.langkah_terakhir = gerakan
                self.gambar_papan()
                if not self.papan.is_game_over():
                    self.root.after(100, self.minta_saran_stockfish)
            else:
                self.reset_state_visual()
                self.gambar_papan()

    def minta_saran_stockfish(self):
        if self.papan.is_game_over():
            return
        self.label_saran.config(text="Menganalisis langkah terbaik...")

        def hitung():
            try:
                hasil = self.engine.analyse(self.papan, chess.engine.Limit(depth=12))
                if "pv" in hasil and len(hasil["pv"]) > 0:
                    gerakan_terbaik = hasil["pv"][0]
                    notasi_san = self.papan.san(gerakan_terbaik)
                    self.saran_stockfish = gerakan_terbaik
                    self.root.after(
                        0, lambda: self.update_saran_ui(notasi_san, gerakan_terbaik)
                    )
            except Exception as e:
                print("Engine error:", e)

        import threading

        threading.Thread(target=hitung, daemon=True).start()

    def update_saran_ui(self, notasi_san, gerakan):
        if not hasattr(self, "canvas") or not self.canvas.winfo_exists():
            return
        asal = chess.square_name(gerakan.from_square).upper()
        tujuan = chess.square_name(gerakan.to_square).upper()
        self.label_saran.config(
            text=f"⭐ Saran Stockfish: {notasi_san}  (dari {asal} ke {tujuan})"
        )
        self.gambar_papan()

    def on_closing(self):
        try:
            self.engine.quit()
        except:
            pass
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    root.geometry("700x800")
    app = AplikasiCatur(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()
