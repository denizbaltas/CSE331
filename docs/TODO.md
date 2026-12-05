# CSE331 Phase II – Stride Scheduler: Durum ve Görevler

Kernel: **Debian kernel-source-2.4.27** (VM: `/usr/src/kernel-source-2.4.27`, EXTRAVERSION `-10`).
Bu klasördeki `orig/` dosyaları kernel.org'daki vanilla 2.4.27'dir.

## Klasör yapısı
| Yol | İçerik |
|---|---|
| `orig/` | Dokunulmamış 2.4.27 dosyaları (diff tabanı) |
| `linux/` | Değiştirilmiş kernel dosyaları (kernel ağacıyla aynı yollar) |
| `patches/partA-stride.patch` | Part A değişikliklerinin tamamı (`orig` → `linux`) |
| `user/` | Syscall wrapper'ları, test programı, yük üreteci |
| `module/` | `/proc/stride_stats` modülü (Part C) |
| `analysis/` | Host'ta çalışan grafik/analiz scripti |

---

## ✅ 1. Kişi – Part A (TAMAMLANDI ve VM'de TEST EDİLDİ)

Sonuçlar: patch uygulandı, derleme `kod: 0`, stride kapalı ve açık boot sorunsuz. 3 `yes` süreci CPU'yu ~%49 / %39 / %12 paylaştı (ayrıntı: [README.md](../README.md#3-elde-ettiğimiz-sonuçlar)). Testten sonra VM'de `stride_enabled` tekrar 0 yapıldı.

**Değişen dosyalar** (`grep -n CSE331\|stride` ile bulunur):

- `include/linux/sched.h`
  - `task_struct` **sonuna** `tickets`, `stride`, `pass` alanları eklendi (entry.S baştaki alanlara sabit offset ile eriştiği için sona eklendi).
  - `INIT_TASK`'e varsayılanlar, `STRIDE_MULTIPLIER = 120000`, `STRIDE_MAX_TICKETS = 100`, fonksiyon bildirimleri eklendi.
- `kernel/fork.c` – `do_fork()` içinde `get_pid()`'den hemen sonra `stride_init_task(p)`: 1–100 arası rastgele bilet, `stride = 120000 / tickets`. Stride kapalı olsa bile çalışır.
- `kernel/sched.c`
  - Stride çekirdeği: `stride_enabled`, `stride_init_task()`, `stride_tick()`, `stride_set_enabled()`.
  - `schedule()`: stride açıksa runqueue'daki **en küçük pass** seçilir, eşitlikte **küçük PID** kazanır. Idle (pid 0) asla aday olmaz. `goodness()` ve counter recalculation atlanır. Stride kapalıyken orijinal kod hiç değişmeden çalışır.
  - `add_to_runqueue()`: yeni doğan ya da uyanan süreç için `pass = max(pass, global_pass)`. Böylece uzun uyuyan bir süreç dönünce CPU'yu tekelleştiremez.
  - `setscheduler()`: stride açıkken hiçbir şey yapmadan `0` döner (`sched_setscheduler()` etkisiz).
- `kernel/timer.c` – `update_process_times()`: stride açıkken her tick'te `pass += stride` ve `need_resched = 1`. **Quantum = 1 tick** (HZ=100 → 10 ms).

**Tasarım notları (rapor için):**
- `get_random_bytes()` kullanılmadı. İlk süreçler (init, kswapd...) random sürücüsü başlatılmadan fork edildiği için boot'ta çökerdi. Yerine TSC + jiffies ile karıştırılmış bir LCG kullanıldı.
- `pass` 64-bit. Üzerinde yalnızca toplama ve karşılaştırma yapılıyor; i386'da 64-bit bölme (`__udivdi3`) kernel'de link hatası verir.
- Stride açıldığında tüm `pass` değerleri 0'lanır, deneyler eşit başlar.
- Bilinen sınırlama: tick örneklemesi. Tick gelmeden bloklanan (I/O-bound) süreç o dilim için ücretlendirilmez.
- UP (tek CPU) için düşünüldü. SMP'de `pass` güncellemesi kilitsiz olduğundan ek kilit gerekir.

### VM'de uygulama
```sh
cd /usr/src/kernel-source-2.4.27        # Debian kaynağı
cp kernel/sched.c kernel/sched.c.orig   # PDF'in önerdiği yedek (fork.c, timer.c, sched.h için de)
patch -p1 --dry-run < partA-stride.patch    # önce dene
patch -p1 < partA-stride.patch
```
Debian kaynağı vanilla'dan küçük farklarla ayrılırsa patch "offset/fuzz" ile yine uygulanır. Bir "hunk FAILED" çıkarsa o parçayı `linux/` altındaki dosyaya bakarak elle ekleyin.
Derleme lab PDF'iyle aynı: `make dep && make clean && make bzImage && make modules && make modules_install`, ardından `/boot`'a kopyala + `mkinitrd`. `task_struct` değiştiği için **modüller de mutlaka yeniden derlenmeli**.

### Adım adım test (PDF uyarısı: küçük adımlarla) – üçü de yapıldı ✅
1. Patch'i uygula, `stride_enabled = 0` iken boot et. Sistem normal açılmalı (yalnızca fork'ta bilet atanıyor).
2. **Geçici test:** `kernel/sched.c` içinde `int stride_enabled = 1;` yapıp boot et. Kabuk açılıyor ve `top` ile birkaç `while(1);` döngüsü çalışıyorsa scheduler çalışıyor demektir. Sonra tekrar `0` yap. (Syscall gelene kadar tek açma yolu bu.)
3. Part B syscall'ları gelince stride çalışma anında açılıp kapatılır.

---

## ⬜ 2. Kişi – Part B: System call'lar
- [ ] `linux/kernel/stride_syscalls.c` içindeki TODO'ları doldur (`sys_set_stride`, `sys_get_ticket`). Gerekli kilitleri ve sıfırlamayı yapan `stride_set_enabled()` hazır.
- [ ] `kernel/Makefile`: `obj-y += stride_syscalls.o`
- [ ] `arch/i386/kernel/entry.S`: 259'un (getProcessInfoF26) arkasına 260 `sys_set_stride`, 261 `sys_get_ticket`
- [ ] `include/asm-i386/unistd.h` **ve** VM'deki `/usr/include/asm/unistd.h`: `__NR_set_stride 260`, `__NR_get_ticket 261` (`NR_syscalls` = 270, yer var)
- [ ] `user/stride.h` wrapper'ları kontrol et, `user/stride_test.c`'yi tamamla (içindeki 7 maddelik kontrol listesi)
- [ ] Değişiklikleri `patches/partB-syscalls.patch` olarak kaydet: `diff -ruN orig linux`. Bunun için önce değiştirilecek orijinal dosyaları `orig/`'a kopyala.
- [ ] VM'de derleme + boot + `stride_test` çıktısını rapora ekle

## ⬜ 3. Kişi – Part C: Ölçüm ve rapor
- [ ] `user/loadgen.c`: 10 çocuk, `i = (i + 1) % 1000`, `getitimer()` + `get_ticket()`, süreç başına sonuç dosyası. Çocuklar aynı anda başlatılmalı (pipe bariyeri).
- [ ] Kernel instrumentation: `sched.h`'teki TODO alanları (dispatch sayısı, bekleme süresi). `sched.c`'de `stride_picked:` etiketindeki ve `stride_init_task()` içindeki TODO'lar. Bu kod **her iki scheduler** için de çalışmalı ki karşılaştırma yapılabilsin.
- [ ] `module/stride_stats.c`: `/proc/stride_stats`. Gerekirse `kernel/ksyms.c`'ye `EXPORT_SYMBOL`.
- [ ] Deneyler: Linux scheduler (`set_stride(0)`) ve Stride (`set_stride(1)`) ile aynı yük, birkaç tekrar.
- [ ] `analysis/analyze.py`: CPU-time histogramı, beklenen (`tickets/Σtickets`) ve gerçek pay karşılaştırması + hata, throughput, ortalama bekleme süresi.
- [ ] Rapor + teslim zip'i (`linux/`, `user/`, `module/`, `patches/`)

### Rapordaki teorik sorular için notlar (2.4.27 `sched.c`'den)
- **Mevcut mekanizma:** SCHED_FIFO/RR için `goodness = 1000 + rt_priority`. SCHED_OTHER için `goodness = counter + 20 - nice` (+1 aynı mm, +PROC_CHANGE_PENALTY aynı CPU), `counter == 0` ise 0. En yüksek goodness seçilir. Runqueue'daki herkesin counter'ı 0 olunca **tüm** süreçler için `counter = counter/2 + NICE_TO_TICKS(nice)` hesaplanır. Her tick'te `--counter`, 0'a inince `need_resched`.
- **Starvation:** Evet. Hazırda bekleyen bir SCHED_FIFO/RR süreci varken SCHED_OTHER süreçleri hiç çalışamaz. SCHED_OTHER kendi içinde starvation'sız.
- **Aging:** Evet. Recalculation uyuyan süreçleri de kapsar. Uyuyanın counter'ı `c → c/2 + T` serisiyle `2T`'ye yakınsar.
- **I/O-bound favoritism:** Evet. Az CPU kullananın counter'ı birikir, goodness'i yüksek olur, uyandığında öne geçer.
- **Hepsi CPU-bound ve SCHED_OTHER ise:** pay_i = `NICE_TO_TICKS(nice_i) / Σ NICE_TO_TICKS(nice_j)`, burada `NICE_TO_TICKS(n) = TICK_SCALE(20 - n) + 1`. `TICK_SCALE` **HZ**'ye bağlı (HZ=100 → `x >> 2`, yani nice 0 → 6 tick).
