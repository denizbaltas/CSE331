# CSE331 Phase II – Stride Scheduler (Linux 2.4.27)

Bu repo, Linux 2.4.27 kernel'ine **Stride scheduling** eklediğimiz dönem projesinin (Phase II) kodunu ve notlarını içerir.

| Part | Konu | Sorumlu | Durum |
|---|---|---|---|
| **A** | Stride scheduler çekirdeği | 1. kişi | ✅ **Tamamlandı, VM'de test edildi** |
| **B** | `set_stride` / `get_ticket` system call'ları, wrapper'lar, test programı | 2. kişi |✅ **Tamamlandı, VM'de test edildi** |
| **C** | Ölçüm (instrumentation), deneyler, grafikler, rapor | 3. kişi | ✅ **Deneyler ve analiz tamamlandı** (rapor bölümü ekipte) |

Ayrıntılı görev listesi: [docs/TODO.md](docs/TODO.md)

---

## 1. Stride scheduling nedir? (kısaca)

- Her süreç **bilet** (ticket) sahibidir. CPU payı bilet sayısıyla orantılıdır: 2 kat bilet, 2 kat CPU.
- `stride = multiplier / tickets` (bizde `multiplier = 120000`). Çok bileti olanın adımı küçüktür.
- Her sürecin bir **pass** değeri (sanal zamanı) vardır. Scheduler her seferinde **pass'i en küçük** olanı çalıştırır. Eşitlik olursa **PID'i küçük** olan seçilir.
- Seçilen süreç bir quantum çalışınca `pass += stride` olur.

Örnek (PDF'teki gibi): A=2, B=1, C=5 bilet ile 8 quantum içinde A 2, B 1, C 5 kez çalışır.

---

## 2. Part A'da ne yaptık?

Değişen 4 kernel dosyası var. Değişikliklerin hepsi [patches/partA-stride.patch](patches/partA-stride.patch) içinde, değiştirilmiş dosyaların tamamı [linux/](linux/) altında, orijinalleri ise [orig/](orig/) altında.

| Dosya | Değişiklik |
|---|---|
| [include/linux/sched.h](linux/include/linux/sched.h) | `task_struct`'ın **sonuna** `tickets`, `stride`, `pass` alanları eklendi. Ayrıca `INIT_TASK` varsayılanları, `STRIDE_MULTIPLIER = 120000`, `STRIDE_MAX_TICKETS = 100` ve fonksiyon bildirimleri. |
| [kernel/fork.c](linux/kernel/fork.c) | `do_fork()` içinde her yeni sürece `stride_init_task(p)`: 1–100 arası rastgele bilet, `stride = 120000 / tickets`. Stride kapalı olsa bile çalışır (PDF şartı). |
| [kernel/sched.c](linux/kernel/sched.c) | Stride çekirdeği (`stride_enabled`, `stride_init_task`, `stride_tick`, `stride_set_enabled`). `schedule()` içine stride seçim dalı. `add_to_runqueue()` içinde global-pass düzeltmesi. `setscheduler()` engeli. |
| [kernel/timer.c](linux/kernel/timer.c) | `update_process_times()`: stride açıkken her timer tick'inde `stride_tick()` çağrılır. |

### Nasıl çalışıyor?

1. **Bilet ataması:** `fork` sırasında her sürece 1–100 arası rastgele bilet verilir ve `stride` hesaplanır.
2. **Seçim (`schedule()`):** `stride_enabled == 1` ise runqueue taranır; en küçük `pass`, eşitlikte en küçük PID seçilir. Idle task (pid 0) aday olmaz, yalnızca hiç hazır süreç yoksa çalışır. Bu dalda Linux'un `goodness()` hesabı ve counter yenilemesi atlanır.
3. **Quantum = 1 timer tick** (HZ=100 → 10 ms). Her tick'te çalışan sürece `pass += stride` uygulanır ve `need_resched = 1` yapılır, böylece bir sonraki seçim yeniden yapılır.
4. **`sched_setscheduler()` etkisiz:** stride açıkken `setscheduler()` hiçbir şey yapmadan `0` döner.
5. **Stride kapalıyken** orijinal Linux scheduler'ı hiç değişmeden çalışır. Bu sayede iki scheduler aynı kernel'de karşılaştırılabilir (Part C için şart).
6. **Açma/kapama:** `stride_set_enabled(on)` gerekli kilitleri alır, açılışta tüm `pass` değerlerini 0'lar ve önceki durumu döner. 2. kişinin syscall'ı bunu çağıracak.

### Önemli tasarım kararları (rapora girecek)

- **Alanlar `task_struct`'ın sonunda:** `entry.S`, struct'ın başındaki alanlara (`state`, `flags`, `need_resched`...) sabit offset ile erişir. Araya alan eklemek kernel'i bozardı.
- **Global pass:** Uzun süre uyuyan ya da yeni doğan bir süreç küçük bir `pass` ile runqueue'ya döner ve diğerlerine yetişene kadar CPU'yu tekelleştirir. Bunu önlemek için `add_to_runqueue()` içinde `pass = max(pass, global_pass)` yapılır (Waldspurger'in "global pass" fikri).
- **`get_random_bytes()` kullanılmadı:** İlk süreçler (init, kswapd...) random sürücüsü başlatılmadan fork edilir, bu fonksiyon boot'ta çökmeye yol açardı. Yerine TSC + jiffies ile karıştırılmış basit bir LCG kullanıldı.
- **`pass` 64-bit:** Taşmayı önlemek için. Üzerinde yalnızca toplama ve karşılaştırma yapılır; i386'da 64-bit bölme (`__udivdi3`) kernel'de link hatası verir.
- **Bilinen sınırlama:** Ücretlendirme tick örneklemesiyle yapılıyor. Tick gelmeden bloklanan (I/O-bound) bir süreç o dilim için `pass` ödemez.
- **Tek CPU (UP) varsayımı:** VM tek çekirdekli. SMP'de `pass` güncellemesi için ek kilit gerekirdi.

---

## 3. Elde ettiğimiz sonuçlar

Testler ders VM'inde (QEMU, Debian, kernel `2.4.27-10`) yapıldı.

| Test | Sonuç |
|---|---|
| Patch'in VM kaynağına uygulanması | ✅ Hatasız (`fork.c`'de 1 satırlık offset, patch kendisi ayarladı) |
| Tam derleme (`make dep … modules_install`) | ✅ `kod: 0` |
| Stride **kapalı** boot | ✅ Sistem normal açıldı; `dmesg`'de Oops/panic yok |
| Stride **açık** boot | ✅ Sistem stride scheduler ile açıldı, kabuk sorunsuz çalıştı |
| 3 adet `yes > /dev/null` ile CPU paylaşımı | ✅ Paylar **eşit değil**, biletlerle orantılı |

![top çıktısı – stride açık](docs/img/partA_top_stride.png)

| PID | %CPU | TIME+ |
|---|---|---|
| 602 | 49.3 | 3.62 s |
| 603 | 38.6 | 2.83 s |
| 604 | 12.0 | 0.83 s |

Normal Linux scheduler'ında üç süreç yaklaşık %33'er alırdı. Stride ile paylar yaklaşık **4 : 3 : 1** oranında; bu da rastgele biletlerle orantılı paylaşımla uyumlu. Biletlerin bu orana gerçekten denk geldiğini sayısal olarak göstermek Part B (`get_ticket()`) ve Part C'nin işi.

> Test sonrası VM'deki kaynakta `stride_enabled` tekrar **0** yapıldı. Kernel açılışta Linux scheduler ile başlar; stride çalışma anında Part B'nin syscall'ı ile açılacak.

### Part C: ölçüm ve deneyler (3. kişi)

**Instrumentation:** `task_struct`'a `sched_dispatches`, `sched_wait_start`, `sched_wait_total` alanları eklendi ([linux/include/linux/sched.h](linux/include/linux/sched.h)). Sayaçlar `schedule()` içindeki `stride_picked` noktasında ve `add_to_runqueue()` içinde güncellenir, böylece hem Linux hem Stride scheduler'ında çalışır ([linux/kernel/sched.c](linux/kernel/sched.c)). Değişiklikler [patches/partC-instrumentation.patch](patches/partC-instrumentation.patch) içinde.

**`/proc/stride_stats`:** [module/stride_stats.c](module/stride_stats.c) her süreç için `pid tickets stride pass utime stime dispatches wait comm` satırı yazar. Derleme: `gcc -D__KERNEL__ -DMODULE -I/usr/src/kernel-source-2.4.27/include -O2 -c stride_stats.c`, yükleme: `insmod ./stride_stats.o`.

**Karşılaştırma deneyi (Linux vs Stride, 10 süreç, 30 s, 10 tekrar):** [user/loadgen.c](user/loadgen.c) çocukları pipe bariyeriyle aynı anda başlatır ve CPU süresini `ITIMER_VIRTUAL`/`ITIMER_PROF` ile ölçer. Kullanım: `./loadgen 10 30 <0|1> <outdir>` (`1` için root gerekir). Analiz: `python3 analysis/analyze.py results/linux results/stride` (grafikler `analysis/results/figures/`).

**TR01 testleri (test durumu 1: U1 → P1, U2 → P2,P3; test durumu 2: U1 → 4 süreç, U2 → 6 süreç):** süreçler sıradan kullanıcılarla başlatılır ([user/run_tc1.sh](user/run_tc1.sh), [user/run_tc2.sh](user/run_tc2.sh)), scheduler root ile [user/switch.c](user/switch.c) üzerinden değiştirilir, örnekleme `top -n 100 -d 1 -b` ile yapılır. MSE analizi: `python3 analysis/tr01_mse.py analysis/tr01 tc1` (ve `tc2`).

Özet sonuçlar (ayrıntı rapor bölümünde):

| Test | Linux | Stride |
|---|---|---|
| Part C karşılaştırması: CPU payı ortalama mutlak hata | 0.15 puan | 0.03 puan |
| TR01 test durumu 1 (3 süreç), MSE | 8.67 | 3.39 |
| TR01 test durumu 2 (10 süreç), MSE | 9.85 | 2.84 |

Stride, CPU süresini biletlerle orantılı dağıttı ve iki test durumunda da daha düşük MSE verdi. Mutlak sayılar Apple Silicon üzerinde QEMU emülasyonunda ölçüldü.

---

## 4. Sıradaki işler

### 2. kişi – Part B: System call'lar
1. ✅ [linux/kernel/stride_syscalls.c](linux/kernel/stride_syscalls.c):
   - `sys_set_stride(int on)`: `on` 0 ya da 1 değilse `-EINVAL`, çağıranın `CAP_SYS_NICE` yetkisi yoksa (root değilse) `-EPERM`, aksi halde `return stride_set_enabled(on);` (önceki durumu döner).
   - `sys_get_ticket(pid_t pid)`: `tasklist_lock` altında `find_task_by_pid()`; bulamazsa `-ESRCH`. `pid == 0` ise çağıran süreç.
2. ✅ `kernel/Makefile` → `obj-y += stride_syscalls.o` eklendi.
3. ✅ `arch/i386/kernel/entry.S` → 259 (`getProcessInfoF26`) arkasına **260** `sys_set_stride`, **261** `sys_get_ticket` eklendi.
4. ✅ `include/asm-i386/unistd.h` ve VM'deki `/usr/include/asm/unistd.h` → `__NR_set_stride 260`, `__NR_get_ticket 261` tanımlandı.
5. ✅ [user/stride.h](user/stride.h): `_syscall1` ile `set_stride()` ve `get_ticket()` wrapper'ları.
6. ✅ [user/stride_test.c](user/stride_test.c): iki syscall'ı kullanan 7 test (root ile çalıştırılır):
   1. `get_ticket(0)` ve `get_ticket(getpid())` aynı değeri döner (1–100)
   2. `get_ticket(1)` init'in biletini döner
   3. Olmayan PID → `-1`, `errno = ESRCH`
   4. 3 çocuk fork edilir, her birinin bileti 1–100 arası
   5. Art arda iki `set_stride(1)` → önceki durum `0`, sonra `1`
   6. Stride açıkken `sched_setscheduler(0, SCHED_FIFO, ...)` etkisiz, policy `SCHED_OTHER` kalır
   7. `set_stride(0)` → `1` döner (Linux'a geri döner), `set_stride(5)` → `-1`, `errno = EINVAL`
7. ✅ VM'de derlendi, boot edilip test edildi (7/7 PASS) ve değişiklikler [patches/partB-syscalls.patch](patches/partB-syscalls.patch) olarak kaydedildi.

### 3. kişi – Part C: Ölçüm ve rapor
1. ✅ [user/loadgen.c](user/loadgen.c): 10 çocuk süreç, pipe bariyeri, `ITIMER` ile CPU ölçümü.
2. ✅ Kernel instrumentation: `sched.h` ve `sched.c` içinde (dispatch sayısı, bekleme süresi), her iki scheduler için.
3. ✅ [module/stride_stats.c](module/stride_stats.c): `/proc/stride_stats`.
4. ✅ Deneyler: Linux ve Stride, 10 tekrar; TR01 test durumları 1 ve 2.
5. ✅ [analysis/analyze.py](analysis/analyze.py) ve [analysis/tr01_mse.py](analysis/tr01_mse.py): grafikler ve MSE tabloları.
6. ⬜ Rapor (Word) ve teslim zip'i: ekip tarafından tamamlanacak. Teorik soruların notları [docs/TODO.md](docs/TODO.md)'de.

**Test sırası:** Kodlar paralel yazılabilir, ama VM'de test için önce Part A (hazır) → Part B → Part C deneyleri.

---

## 5. VM'de çalışma rehberi

Ders VM'i (CSE331VM) **QEMU** ile çalıştırılır (AMD işlemcilerde VirtualBox yerine).

| Ne | Nasıl |
|---|---|
| VM'i başlat | `qemu-system-i386.exe -nodefaults -smp cores=1 -m 256 -vga std -net nic -net user,hostfwd=tcp::2222-:22 -drive media=disk,file=CSE331VM.vdi` |
| Komut satırı | PuTTY → `127.0.0.1`, port `2222`, kullanıcı `root`, şifre `1234` |
| Dosya gönder | `pscp -P 2222 dosya root@127.0.0.1:/root/` (PuTTY ile gelir) ya da FileZilla 3.68 (`sftp://127.0.0.1`) |
| Kernel seçimi | `reboot` sonrası **QEMU penceresindeki** GRUB menüsünden: `2.4.27-3-386` (orijinal) ya da `2.4.27-10` (bizim) |
| Kapatma | Pencereyi kapatmadan önce PuTTY'de `halt` |

**Kaynak klasörü:** `/usr/src/kernel-source-2.4.27`

### Part A'yı kendi VM'ine uygulamak (2. ve 3. kişi için)
```sh
# patch dosyasını /root/'a gönderdikten sonra:
cd /usr/src/kernel-source-2.4.27
cp kernel/sched.c kernel/sched.c.orig; cp kernel/fork.c kernel/fork.c.orig
cp kernel/timer.c kernel/timer.c.orig; cp include/linux/sched.h include/linux/sched.h.orig
patch -p1 --dry-run < /root/partA-stride.patch     # FAILED yoksa:
patch -p1 < /root/partA-stride.patch
```

### Derleme ve kurulum
```sh
(make dep && make clean && make bzImage && make modules && make modules_install) > /root/derleme.log 2>&1; echo "BITTI, kod: $?"
cp arch/i386/boot/bzImage /boot/bzImage-2.4.27-10
cp System.map /boot/System.map-2.4.27-10
mkinitrd -o /boot/initrd-2.4.27-10 /lib/modules/2.4.27-10
reboot        # QEMU'da 2.4.27-10'u seç
```
- `kod: 0` değilse: `tail -40 /root/derleme.log`
- ⚠️ `make mrproper` ve `make menuconfig` **çalıştırma**, `.config` silinir.
- Sadece `.c` dosyası değiştiyse `make bzImage` + `cp bzImage` yeterli. `task_struct` (sched.h) değişirse modüller de yeniden derlenmeli.
- Yeni kernel açılmazsa GRUB'dan orijinal kernel ile aç ve düzelt.

---

## 6. Repo yapısı

```
331PHASE2/
├── README.md                  ← bu dosya
├── docs/TODO.md               ← kişi bazlı görev listesi + teorik soru notları
├── docs/img/                  ← ekran görüntüleri
├── patches/partA-stride.patch ← Part A (VM'de patch -p1 ile uygulanır)
├── orig/                      ← vanilla 2.4.27 dosyaları (diff tabanı)
├── linux/                     ← değiştirilmiş kernel dosyaları (kernel ağacı düzeninde)
│   └── kernel/stride_syscalls.c   ← Part B iskeleti
├── user/                      ← wrapper'lar, test programı, yük üreteci
├── module/                    ← /proc/stride_stats modülü (Part C)
└── analysis/                  ← host'ta çalışan analiz/grafik scripti
```

Yeni bir patch üretmek için: değiştireceğin orijinal dosyayı önce `orig/`'a, sonra `linux/`'a kopyala, `linux/` altında düzenle, ardından:
```sh
diff -ruN orig linux > patches/partX-....patch
```
