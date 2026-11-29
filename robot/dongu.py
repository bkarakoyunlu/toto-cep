"""Maç saatlerinde Nesine sonuçlarını birkaç dakikada bir okur, değişince depoya yazar.
GitHub'ın zamanlanmış görevleri saatlerce gecikebildiği için tek çalıştırma maç varken ~5,5 saate kadar açık kalır;
yakında maç yoksa bir okumadan sonra hemen biter. Sadece herkese açık sonuç sayfası okunur."""
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sonuc_robot as sr  # noqa: E402

SURE = 5 * 3600 + 30 * 60    # bir çalıştırmanın en uzun süresi (GitHub sınırı 6 saat)
ARALIK = 4 * 60              # maç oynanırken iki okuma arası
ONCE = 5 * 60                # başlama saatinden bu kadar önce "oynanıyor" sayılır
SONRA = 135 * 60             # başlama saatinden bu kadar sonrasına kadar
BEKLE_EN_COK = 5 * 3600      # sıradaki maç en çok bu kadar uzaktaysa beklenir (GitHub robotu saatlerce geç uyanabiliyor)
BASLA = time.time()


def git(*a):
    return subprocess.run(["git", *a], capture_output=True, text=True)


def kaydet():
    if not git("status", "--porcelain", "veri/sonuclar.json").stdout.strip():
        return
    git("add", "veri/sonuclar.json")
    git("commit", "-qm", "Sonuçlar güncellendi")
    for _ in range(4):
        if git("push", "-q").returncode == 0:
            print("gönderildi", flush=True)
            return
        git("pull", "--rebase", "-q")
        time.sleep(5)
    print("uyarı: gönderilemedi", flush=True)


def saatler():
    """Sonucu henüz olmayan maçların başlama zamanları (en yeni 3 hafta)."""
    try:
        d = json.loads(sr.DOSYA.read_text(encoding="utf-8"))
    except Exception:
        return []
    out = []
    for h in list((d.get("haftalar") or {}).values())[:3]:
        for m in h.get("maclar") or []:
            if m.get("sonuc"):
                continue
            try:
                out.append(datetime.strptime(m.get("tarih") or "", "%d.%m.%Y %H:%M").replace(tzinfo=sr.TR).timestamp())
            except ValueError:
                continue
    return out


def main():
    while True:
        try:
            sr.main()
            kaydet()
        except Exception as e:
            print("okuma hatası:", e, flush=True)
        simdi = time.time()
        kalan = SURE - (simdi - BASLA)
        T = saatler()
        if any(t - ONCE <= simdi <= t + SONRA for t in T):
            bekle = ARALIK
        else:
            ileride = [t - ONCE for t in T if t - ONCE > simdi]
            if not ileride or min(ileride) - simdi > BEKLE_EN_COK:
                print("yakında maç yok, bitti", flush=True)
                return
            bekle = min(ileride) - simdi
        if bekle > kalan - 120:
            print("süre doldu, bir sonraki çalıştırma devralır", flush=True)
            return
        print(f"{int(bekle // 60)} dk sonra tekrar", flush=True)
        time.sleep(bekle)


if __name__ == "__main__":
    main()
