# game-tuner

Tool offline để sửa save, cùng guide cho các game single-player trên PC Steam. Dùng trên Windows qua WSL, một số tool chạy được trên Mac qua CrossOver.

| Game | Thư mục | Có gì |
|---|---|---|
| Elden Ring | [elden-ring/](elden-ring/) | Save editor (rune, stat, item, vũ khí), mở grace và map, reset boss, đọc `regulation.bin`, guide build và questline. [Cài đặt và sử dụng](elden-ring/docs/elden-ring-tools-cai-dat-va-su-dung.md) |
| Phantom Blade Zero | [phantom-blade-zero/](phantom-blade-zero/) | Đọc và sửa `PBZSaveGame.sav`: Remnant Dust, nguyên liệu nâng cấp. [Cài đặt và sử dụng](phantom-blade-zero/docs/pbz-tool-cai-dat-va-su-dung.md), [map 1: nhiệm vụ dễ lỡ](phantom-blade-zero/docs/pbz-map-1-weeping-creek-valley-missables.md), [mod: danh sách và cách cài](phantom-blade-zero/docs/pbz-mods-cai-dat.md), [cheatsheet: cơ chế đánh, đồ, nâng cấp, map 2-3](phantom-blade-zero/docs/pbz-cheatsheet.md) |
| Sekiro: Shadows Die Twice | [sekiro/](sekiro/) | Đọc `S0000.sl2`: chỉ số, túi đồ, boss đã hạ, Sculptor's Idol đã thắp. Bỏ cày: sen, skill point, nguyên liệu prosthetic, đồ tiêu hao. [Cài đặt và sử dụng](sekiro/docs/sekiro-tool-cai-dat-va-su-dung.md), [lộ trình và trang bị](sekiro/docs/sekiro-lo-trinh.html), [checklist item](sekiro/docs/sekiro-checklist.html), [mod](sekiro/docs/sekiro-mods-cai-dat.md) |

Repo này đổi tên từ `elden-ring-guides`. Link cũ trên GitHub vẫn tự chuyển về đây.

```bash
mkdir -p ~/game && cd ~/game
git clone https://github.com/duymai1612/game-tuner.git
```

Tất cả là tool cộng đồng, ko liên quan tới nhà phát triển game. Luôn thoát game trước khi sửa và giữ backup.
