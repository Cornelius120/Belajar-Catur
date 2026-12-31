import os
import time
from configparser import ConfigParser
import chess
import chess.engine
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

# ==========================================
# PENGATURAN MODE BOT
# ==========================================
FITUR_KLIK_OTOMATIS = False  # Tetap manual / saran visual saja

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

lokasi_stockfish = os.path.join(BASE_DIR, "engine", "stockfish.exe")
lokasi_chromedriver = os.path.join(BASE_DIR, "chromedriver.exe")
lokasi_notasi = os.path.join(BASE_DIR, "history", "pgn_lichess.pgn")
lokasi_config = os.path.join(BASE_DIR, "config.ini")
PATH_PROFIL_BOT = r"C:\ChromeBotProfile"


def buka_selenium():
    chrome_options = Options()
    chrome_options.add_argument(f"--user-data-dir={PATH_PROFIL_BOT}")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_argument("--log-level=3")
    chrome_options.add_experimental_option(
        "excludeSwitches", ["enable-automation", "enable-logging"]
    )
    chrome_options.add_experimental_option("useAutomationExtension", False)

    try:
        driver = webdriver.Chrome(
            executable_path=lokasi_chromedriver, options=chrome_options
        )
    except TypeError:
        from selenium.webdriver.chrome.service import Service

        service = Service(executable_path=lokasi_chromedriver)
        driver = webdriver.Chrome(service=service, options=chrome_options)

    driver.execute_cdp_cmd(
        "Network.setUserAgentOverride",
        {
            "userAgent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
        },
    )
    driver.execute_script(
        "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
    )

    driver.get("https://lichess.org/")
    return driver


def info_awal():
    print("--------------------------------------------------")
    print("Google Chrome telah membuka Lichess.org.")
    print("Silakan pilih waktu / mode di Chrome secara MANUAL.")
    print("Tunggu sampai lawan ditemukan dan papan catur muncul.")
    print("--------------------------------------------------")


def buat_notasi():
    os.makedirs(os.path.dirname(lokasi_notasi), exist_ok=True)
    with open(lokasi_notasi, "w", encoding="utf-8") as f:
        pass
    return lokasi_notasi


def bersihkan_notasi(raw_move: str) -> str:
    notasi = raw_move.strip()
    simbol_map = {
        "♔": "K",
        "♕": "Q",
        "♖": "R",
        "♗": "B",
        "♘": "N",
        "♚": "K",
        "♛": "Q",
        "♜": "R",
        "♝": "B",
        "♞": "N",
    }
    for simbol, huruf in simbol_map.items():
        notasi = notasi.replace(simbol, huruf)
    notasi = notasi.replace("0-0-0", "O-O-O").replace("0-0", "O-O")
    return notasi


def ambil_notasi_dan_status(driver):
    return driver.execute_script(
        """
        let moves = [];
        let candidates = document.querySelectorAll('aux8');
        candidates.forEach(el => {
            let text = (el.innerText || '').trim();
            if (text && !/^\\d+\\.$/.test(text)) {
                moves.push(text);
            }
        });

        let gameOver = false;
        let reasonText = '';

        // Perluas pencarian ke seluruh body untuk mencari kata kunci menyerah
        let bodyText = document.body.innerText.toLowerCase();
        
        let kataKunci = [
            'resign', 'menyerah', '1-0', '0-1', '½-½', '1/2-1/2', 
            'draw', 'time out', 'waktu habis', 'checkmate', 
            'skakmat', 'is victorious', 'aborted'
        ];

        for (let kata of kataKunci) {
            if (bodyText.includes(kata)) {
                gameOver = true;
                reasonText = "Pertandingan berakhir (" + kata + ")";
                break;
            }
        }

        // Cek juga elemen pop-up spesifik Lichess
        let statusEl = document.querySelector('.status, .result, .game-end, .fbt');
        if (statusEl && statusEl.innerText.trim() !== '') {
            let txt = statusEl.innerText.trim();
            let low = txt.toLowerCase();
            if (low.includes('resign') || low.includes('victorious') || low.includes('draw')) {
                gameOver = true;
                reasonText = txt.replace(/\\s+/g, ' ');
            }
        }

        return {
            moves: moves,
            gameOver: gameOver,
            reason: reasonText
        };
        """
    )


def dapatkan_warna_pemain(driver) -> str:
    """Mendeteksi apakah pemain bermain sebagai 'putih' atau 'hitam'."""
    try:
        is_black = driver.execute_script(
            """
            let wrap = document.querySelector('.cg-wrap');
            if (wrap && wrap.classList.contains('orientation-black')) {
                return true;
            }
            let orientationEl = document.querySelector('.cg-container');
            if (orientationEl && orientationEl.classList.contains('orientation-black')) {
                return true;
            }
            return false;
            """
        )
        return "hitam" if is_black else "putih"
    except Exception:
        return "putih"


def cari_terbaik(engine, list_langkah, depth):
    papan = chess.Board()
    for langkah_san in list_langkah:
        try:
            pindah = papan.parse_san(langkah_san)
            papan.push(pindah)
        except ValueError:
            pass

    if papan.is_game_over():
        return None

    hasil = engine.play(papan, chess.engine.Limit(depth=depth))
    return hasil.move


def warna_kotak(driver, best_move, warna_pemain):
    if best_move is None:
        return
    kotak_awal = str(best_move)[:2]
    kotak_tujuan = str(best_move)[2:4]

    driver.execute_script(
        """
        var board = document.querySelector('cg-board');
        if (!board) return;

        var old1 = document.getElementById('highlight1'); if (old1) old1.remove();
        var old2 = document.getElementById('highlight2'); if (old2) old2.remove();

        function createHighlight(id, sq, color, isHitam) {
            var file = sq.charCodeAt(0) - 97;
            var rank = parseInt(sq[1]) - 1;

            var left = isHitam ? (7 - file) * 12.5 : file * 12.5;
            var top = isHitam ? rank * 12.5 : (7 - rank) * 12.5;

            var el = document.createElement('div');
            el.setAttribute("id", id);
            el.setAttribute(
                "style",
                "position: absolute; left: " + left + "%; top: " + top +
                "%; width: 12.5%; height: 12.5%; background-color: " + color +
                "; opacity: 0.5; z-index: 9999; pointer-events: none;"
            );
            board.appendChild(el);
        }

        createHighlight('highlight1', arguments[0], 'rgb(255,0,0)', arguments[2]);
        createHighlight('highlight2', arguments[1], 'rgb(0,255,255)', arguments[2]);
        """,
        kotak_awal,
        kotak_tujuan,
        warna_pemain == "hitam",
    )


def hapus_highlight(driver):
    try:
        driver.execute_script(
            """
            var old1 = document.getElementById('highlight1'); if (old1) old1.remove();
            var old2 = document.getElementById('highlight2'); if (old2) old2.remove();
            """
        )
    except Exception:
        pass


def buka_pengaturan():
    pengaturan = ConfigParser()
    if os.path.exists(lokasi_config):
        pengaturan.read(lokasi_config, encoding="utf-8")
    section = pengaturan["DEFAULT"] if "DEFAULT" in pengaturan else {}
    depth = int(section.get("depth", 7))
    auto_start_raw = section.get("autoStart", section.get("autostart", 0))
    otomatis_main = int(auto_start_raw)
    return depth, otomatis_main


def main_game(driver, engine, otomatis_main, depth):
    notasi = buat_notasi()
    time.sleep(1)

    warna_pemain = dapatkan_warna_pemain(driver)

    print("\n=========================================================")
    print(f"Warna bidak Anda terdeteksi: {warna_pemain.upper()}")
    print("BOT AKTIF! Memantau papan catur Lichess...")
    print("=========================================================")

    list_langkah = []
    giliran_terakhir_dihitung = -1

    try:
        while True:
            status_data = ambil_notasi_dan_status(driver)
            raw_moves = status_data.get("moves", [])
            is_game_over = status_data.get("gameOver", False)
            reason = status_data.get("reason", "")

            # 1. SINKRONISASI PAPAN (Mendeteksi langkah baru DAN undo)
            jumlah_layar = len(raw_moves)
            jumlah_memori = len(list_langkah)

            if jumlah_layar > jumlah_memori:
                # Ada langkah baru
                langkah_baru = raw_moves[jumlah_memori:]
                for notasi_baru in langkah_baru:
                    notasi_bersih = bersihkan_notasi(notasi_baru)
                    if not notasi_bersih:
                        continue

                    list_langkah.append(notasi_bersih)
                    nomor_langkah = len(list_langkah)
                    penjalan = "Putih" if nomor_langkah % 2 == 1 else "Hitam"
                    print(
                        f"[+] Terbaca -> Langkah {nomor_langkah} ({penjalan}): {notasi_bersih}"
                    )

                    with open(notasi, "a", encoding="utf-8") as f:
                        f.write(notasi_bersih + " ")

            elif jumlah_layar < jumlah_memori:
                # TERJADI UNDO / TAKEBACK
                print(
                    f"\n[!] UNDO/TAKEBACK TERDETEKSI! (Layar: {jumlah_layar} langkah, Memori: {jumlah_memori} langkah)"
                )
                print("    Menyelaraskan ulang papan catur...")

                # Potong memori agar sama persis dengan layar
                list_langkah = list_langkah[:jumlah_layar]
                giliran_terakhir_dihitung = -1  # Reset agar Stockfish menghitung ulang

                # Kosongkan highlight lama karena posisinya sudah tidak valid
                hapus_highlight(driver)

            # 2. PRIORITAS UTAMA: CEK GAME OVER
            if is_game_over:
                print("\n=========================================================")
                print("[!] GAME BERAKHIR / MENYERAH (RESIGNED) TERDETEKSI!")
                if reason:
                    print(f"    Keterangan: {reason}")
                print("    Pemantauan pertandingan ini dihentikan di terminal.")
                print("=========================================================")
                break

            # 3. CEK GILIRAN DAN HITUNG
            total_langkah = len(list_langkah)
            giliran_kita = (warna_pemain == "putih" and total_langkah % 2 == 0) or (
                warna_pemain == "hitam" and total_langkah % 2 == 1
            )

            if giliran_kita and giliran_terakhir_dihitung != total_langkah:
                langkah_ke = total_langkah + 1
                print(
                    f"[*] Giliran {warna_pemain.upper()} (Langkah ke-{langkah_ke}). Menghitung (depth={depth})..."
                )

                terbaik = cari_terbaik(engine, list_langkah, depth)

                if terbaik is not None:
                    asal = str(terbaik)[:2]
                    tujuan = str(terbaik)[2:4]
                    print(
                        f">>> SARAN LANGKAH KUAT ({warna_pemain.upper()}): {terbaik}  [dari {asal} ke {tujuan}]"
                    )
                    warna_kotak(driver, terbaik, warna_pemain)
                else:
                    print("[i] Posisi sudah mencapai akhir permainan.")

                giliran_terakhir_dihitung = total_langkah

            time.sleep(0.2)

    except KeyboardInterrupt:
        print("\n[!] Pemantauan dihentikan manual oleh pengguna (Ctrl+C).")
    except Exception as e:
        print(f"\n[!] Bot menghentikan pantauan: {e}")
    finally:
        hapus_highlight(driver)
        try:
            with open(notasi, "a", encoding="utf-8") as f:
                f.write(" *\n")
        except Exception:
            pass


def main():
    print("Mempersiapkan Google Chrome untuk Lichess...")
    driver = buka_selenium()
    info_awal()

    if not os.path.exists(lokasi_stockfish):
        print(f"[ERROR] Stockfish tidak ditemukan di: {lokasi_stockfish}")
        driver.quit()
        return

    engine = chess.engine.SimpleEngine.popen_uci(lokasi_stockfish)
    depth, otomatis_main = buka_pengaturan()

    print("\n=========================================================")
    print("PILIH WAKTU (MISAL 1+0) DI CHROME DAN TUNGGU LAWAN DATANG.")
    print("=========================================================")
    input(
        "JIKA PAPAN CATUR SUDAH MUNCUL, tekan ENTER di sini untuk mengaktifkan bot..."
    )

    try:
        while True:
            # Jalankan game (Fungsi main_game Anda sebelumnya)
            main_game(driver, engine, otomatis_main, depth)

            print("\nPertandingan telah dihentikan.")
            pilihan = (
                input(
                    "Apakah ingin bermain game baru lagi? "
                    "Tekan ENTER untuk lanjut, atau ketik 'no' untuk keluar: "
                )
                .strip()
                .lower()
            )

            if pilihan in ("no", "n", "exit", "keluar", "q"):
                print("Keluar dari program. Sampai jumpa!")
                break

            # PENGAMAN KONEKSI CHROME
            print("Memeriksa koneksi ke Google Chrome...")
            try:
                # Coba pindah ke tab terakhir jika ada tab baru
                tabs = driver.window_handles
                if tabs:
                    driver.switch_to.window(tabs[-1])
            except Exception as e:
                # Jika koneksi terputus, Chrome tidak bisa dihubungi
                print("\n[!] KONEKSI KE CHROME TERPUTUS (Chromedriver hang).")
                print("    Hal ini sering terjadi jika Chrome dibiarkan terlalu lama.")
                print(
                    "    Silakan TUTUP jendela Chrome, lalu jalankan ulang program ini."
                )
                break

            input(
                "Siapkan pertandingan baru di Chrome, lalu tekan ENTER "
                "jika papan catur baru sudah muncul..."
            )

    except KeyboardInterrupt:
        print("\n[!] Program dihentikan paksa (Ctrl+C).")
    except Exception as e:
        print(f"\n[!] Terjadi kesalahan pada program: {e}")
    finally:
        print("Membersihkan sesi...")
        try:
            driver.quit()
        except Exception:
            pass
        try:
            engine.quit()
        except Exception:
            pass


if __name__ == "__main__":
    main()
