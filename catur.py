# Kode ini diletakkan di C:\Users\User\Downloads\cheat-chess2-main\catur.py

import chess
import chess.engine
import chess.pgn
import os
import time
from configparser import ConfigParser
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.chrome.options import Options

# ==========================================
# PENGATURAN MODE BOT
# False = Hanya memberi saran warna (Kamu gerak manual, ANTI LEMOT!)
# True  = Bot otomatis mengklik bidak
FITUR_KLIK_OTOMATIS = False
# ==========================================

# ==========================================
# PATH FILE
# ==========================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

lokasi_stockfish = os.path.join(BASE_DIR, "engine", "stockfish.exe")
lokasi_akun = os.path.join(BASE_DIR, "akun.txt")
lokasi_chromedriver = os.path.join(BASE_DIR, "chromedriver.exe")
lokasi_notasi = os.path.join(BASE_DIR, "history", "pgn.pgn")
lokasi_config = os.path.join(BASE_DIR, "config.ini")

# Mendapatkan path folder profil Chrome bawaan Windows
PATH_PROFIL_CHROME = os.path.expanduser("~") + r"\AppData\Local\Google\Chrome\User Data"


def Kredensial():
    with open(lokasi_akun, "r") as f:
        pengguna = f.readline().strip()
        kata_sandi = f.readline().strip()
    return [pengguna, kata_sandi]


# Inisialisasi Google Chrome Normal (Bukan Incognito)
def buka_selenium():
    chrome_options = Options()

    # GUNAKAN FOLDER PROFIL BARU (BUKAN PROFIL DEFAULT ANDA)
    # Pastikan folder C:\ChromeBotProfile sudah kamu buat
    PATH_PROFIL_BOT = r"C:\ChromeBotProfile"
    chrome_options.add_argument(f"--user-data-dir={PATH_PROFIL_BOT}")

    # Penyamaran standar
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_argument("--log-level=3")
    chrome_options.add_experimental_option(
        "excludeSwitches", ["enable-automation", "enable-logging"]
    )
    chrome_options.add_experimental_option("useAutomationExtension", False)

    # Inisialisasi driver
    driver = webdriver.Chrome(
        executable_path=lokasi_chromedriver, options=chrome_options
    )

    # Script penyamaran
    driver.execute_cdp_cmd(
        "Network.setUserAgentOverride",
        {
            "userAgent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        },
    )
    driver.execute_script(
        "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
    )

    driver.get("https://www.chess.com/login")
    return driver


def masuk(driver, pengguna, kata_sandi):
    print("--------------------------------------------------")
    print("Google Chrome NORMAL telah terbuka.")
    print("Silakan cek apakah Anda sudah login otomatis ke Chess.com.")
    print("Jika belum, silakan login secara MANUAL (bisa pakai Google SSO).")
    print("--------------------------------------------------")
    input("JIKA SUDAH BERHASIL LOGIN, tekan tombol ENTER di terminal ini...")
    driver.get("https://www.chess.com/live")


def buat_notasi():
    os.makedirs(os.path.dirname(lokasi_notasi), exist_ok=True)
    with open(lokasi_notasi, "w") as f:
        pass
    return lokasi_notasi


def deteksi_gerakan(driver, letak_gerakan):
    timeout = 120
    start_time = time.time()
    print(f"[*] Menunggu langkah ke-{letak_gerakan}...")

    while time.time() - start_time < timeout:
        try:
            data = driver.execute_script(
                """
                let result = { moves: [], gameOver: false };
                let nodes = [];
                
                document.querySelectorAll('.node').forEach(n => nodes.push(n));
                document.querySelectorAll('wc-vertical-move-list, wc-horizontal-move-list').forEach(wc => {
                    if (wc.shadowRoot) {
                        wc.shadowRoot.querySelectorAll('.node').forEach(n => nodes.push(n));
                        let text = wc.shadowRoot.innerHTML;
                        if (text.includes('1-0') || text.includes('0-1') || text.includes('½-½')) result.gameOver = true;
                    }
                    if (wc.innerText.includes('1-0') || wc.innerText.includes('0-1') || wc.innerText.includes('½-½')) result.gameOver = true;
                });

                if (document.querySelector('.game-over-modal, .game-over-dialog, .board-dialog-component, .game-result')) {
                    result.gameOver = true;
                }

                nodes.forEach(node => {
                    let text = "";
                    let icon = node.querySelector('[class*="icon-font-chess"]');
                    if (icon) {
                        let cls = icon.className;
                        if (cls.includes('knight')) text += 'N';
                        else if (cls.includes('bishop')) text += 'B';
                        else if (cls.includes('rook')) text += 'R';
                        else if (cls.includes('queen')) text += 'Q';
                        else if (cls.includes('king')) text += 'K';
                    }
                    
                    let moveText = node.innerText.replace(/\\n/g, '').trim();
                    text += moveText;
                    if (text) result.moves.push(text);
                });
                
                return result;
            """
            )

            notasi_list = data["moves"]
            is_game_over = data["gameOver"]

            if is_game_over:
                print("\n[-] GAME SELESAI (Terdeteksi hasil akhir pertandingan)")
                return "SELESAI"

            if notasi_list and len(notasi_list) >= letak_gerakan:
                notasi = notasi_list[letak_gerakan - 1]

                if not notasi or ("-" in notasi and notasi[0].isdigit()):
                    print("\n[-] GAME SELESAI")
                    return "SELESAI"

                print(f"[+] Terbaca -> Langkah {letak_gerakan}: {notasi}")

                lokasi = (letak_gerakan + 1) // 2
                if letak_gerakan % 2 == 1:
                    return str(lokasi) + "." + notasi + " "
                else:
                    return notasi + " "

        except Exception:
            pass

        time.sleep(1)

    raise Exception(
        "Waktu tunggu habis, lawan tidak melangkah atau papan tidak terdeteksi."
    )


def cari_terbaik(engine, notasi, depth):
    with open(notasi, "r") as f:
        game = chess.pgn.read_game(f)
        papan = chess.Board()
        if game is not None:
            for pindah in game.mainline_moves():
                papan.push(pindah)
        terbaik = engine.play(papan, chess.engine.Limit(depth=depth)).move
    return terbaik


def warna_kotak(driver, best_move):
    kotak_awal = str(best_move)[:2]
    kotak_tujuan = str(best_move)[2:4]

    driver.execute_script(
        """
    var board = document.querySelector('chess-board, wc-chess-board, #game-board');
    if (!board) return;
    
    var old1 = document.getElementById('highlight1'); if (old1) old1.remove();
    var old2 = document.getElementById('highlight2'); if (old2) old2.remove();
    
    function createHighlight(id, sq, color) {
        var file = sq.charCodeAt(0) - 97; 
        var rank = parseInt(sq[1]) - 1;   
        var isFlipped = board.classList.contains('flipped');
        var left = isFlipped ? (7 - file) * 12.5 : file * 12.5;
        var top = isFlipped ? rank * 12.5 : (7 - rank) * 12.5;
        
        var el = document.createElement('div');
        el.setAttribute("id", id);
        el.setAttribute("style", "position: absolute; left: " + left + "%; top: " + top + "%; width: 12.5%; height: 12.5%; background-color: " + color + "; opacity: 0.5; z-index: 9999; pointer-events: none;");
        board.appendChild(el);
    }
    
    createHighlight('highlight1', arguments[0], 'rgb(255,0,0)');
    createHighlight('highlight2', arguments[1], 'rgb(0,255,255)');
    """,
        kotak_awal,
        kotak_tujuan,
    )


def gerakan_otomatis(driver):
    try:
        element1 = driver.find_element(By.XPATH, '//*[@id="highlight1"]')
        element2 = driver.find_element(By.XPATH, '//*[@id="highlight2"]')
        action = ActionChains(driver)
        action.move_to_element(element1).click().perform()
        time.sleep(0.05)
        action.move_to_element(element2).click().perform()
    except Exception:
        pass


def buka_pengaturan():
    pengaturan = ConfigParser()
    pengaturan.read(lokasi_config)

    depth = int(pengaturan["DEFAULT"].get("depth", 7))
    auto_start_raw = pengaturan["DEFAULT"].get(
        "autoStart", pengaturan["DEFAULT"].get("autostart", 0)
    )
    otomatis_main = int(auto_start_raw)

    return depth, otomatis_main


def main_game(driver, engine, otomatis_main, depth):
    notasi = buat_notasi()
    time.sleep(1)
    print("\n=========================================================")
    print("BOT AKTIF! Memantau pertandingan di papan catur Chrome...")
    print("=========================================================")

    try:
        for letak_gerakan in range(1, 500):
            gerakan_selanjutnya = deteksi_gerakan(driver, letak_gerakan)

            if gerakan_selanjutnya == "SELESAI":
                break

            with open(notasi, "a") as f:
                f.write(gerakan_selanjutnya)

            terbaik = cari_terbaik(engine, notasi, depth)

            print(
                f">>> SARAN LANGKAH TERBAIK: {terbaik} "
                f"(dari {str(terbaik)[:2]} ke {str(terbaik)[2:4]})"
            )

            warna_kotak(driver, terbaik)

            if FITUR_KLIK_OTOMATIS:
                gerakan_otomatis(driver)

    except Exception as e:
        print("Bot menghentikan pantauan:", e)
        return
    finally:
        try:
            with open(notasi, "a") as f:
                f.write(" *\n")
        except Exception:
            pass


def main():
    print("Mempersiapkan Google Chrome Normal...")
    driver = buka_selenium()

    pengguna, kata_sandi = Kredensial()
    masuk(driver, pengguna, kata_sandi)

    if not os.path.exists(lokasi_stockfish):
        print(f"[ERROR] Stockfish tidak ditemukan di: {lokasi_stockfish}")
        driver.quit()
        return

    engine = chess.engine.SimpleEngine.popen_uci(lokasi_stockfish)
    depth, otomatis_main = buka_pengaturan()

    print("\n=========================================================")
    print("SILAKAN KLIK 'MULAI' / 'PLAY' SECARA MANUAL DI CHROME.")
    print("=========================================================")
    input(
        "JIKA PAPAN CATUR SUDAH MUNCUL, tekan ENTER di sini untuk mengaktifkan bot..."
    )

    main_lagi = 1
    while main_lagi:
        main_game(driver, engine, otomatis_main, depth)
        masukan = input(
            "\nKetik 'start' untuk lanjut pertandingan berikutnya, atau 'no' untuk keluar: "
        )
        if masukan.lower() == "no":
            main_lagi = 0

    driver.quit()
    engine.quit()


if __name__ == "__main__":
    main()
