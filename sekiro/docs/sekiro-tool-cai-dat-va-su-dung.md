# Tool save Sekiro: cài đặt và sử dụng

`sekiro_save_tool.py` đọc và sửa `S0000.sl2` của Sekiro: Shadows Die Twice bản Steam PC, chạy trong WSL. Ko cần cài thêm gì ngoài Python 3.8+. Mục tiêu là bỏ phần cày (sen, skill point, nguyên liệu, đồ tiêu hao) để anh tập trung chơi.

## Save nằm ở đâu

```
C:\Users\<user>\AppData\Roaming\Sekiro\<SteamID64>\S0000.sl2
```

`S0000.sl2.bak` cạnh đó là bản game tự backup. Steam Auto-Cloud đồng bộ cả thư mục này.

Có mod Việt hoá (`mods\msg\engus\*.msgbnd.dcx`) thì tool đọc tên tiếng Việt từ đó lúc chạy và in dạng `Tên Việt (English)`; tìm item bằng tên Việt cũng được. Thư mục game tự dò ở `/mnt/*/SteamLibrary/steamapps/common/Sekiro`, khác thì đặt `SEKIRO_GAME`. Tên tiếng Việt ko được chép vào repo.

Tool tự tìm save trong `/mnt/c/Users/*/AppData/Roaming/Sekiro/*/`. Nằm chỗ khác thì thêm `--save` hoặc đặt `SEKIRO_SAVE`.

## Lệnh

Chạy từ `sekiro/`:

```bash
python3 sekiro_save_tool.py info                    # máu, posture, Attack Power, sen, XP, skill point, đồ đang lắp
python3 sekiro_save_tool.py progress                # boss đã hạ, Sculptor's Idol đã thắp (đọc từ event flag)
python3 sekiro_save_tool.py items                   # đồ đang mang, key item, rương ở Sculptor's Idol
python3 sekiro_save_tool.py checklist               # Prayer Bead, Gourd Seed, prosthetic, truyền thư, boss
python3 sekiro_save_tool.py checklist --page docs/sekiro-checklist.html   # cập nhật dữ liệu trang checklist
python3 sekiro_save_tool.py addable                 # danh sách item add-item tạo được
python3 sekiro_save_tool.py add-sen 20000           # cộng sen
python3 sekiro_save_tool.py set-sen 50000           # đặt sen
python3 sekiro_save_tool.py skill-points 10         # đặt skill point chưa dùng
python3 sekiro_save_tool.py add-item "Scrap Iron" 30 "Black Gunpowder" 10   # nhiều món, một lần ghi
python3 sekiro_save_tool.py set-qty Pellet 10       # đặt số lượng item đã có
python3 sekiro_save_tool.py set-qty "Spirit Emblem" 200 --where storage     # emblem trong rương
python3 sekiro_save_tool.py add-item --progression "Prayer Bead" 3          # phần thưởng khám phá, phải thêm cờ
python3 sekiro_save_tool.py -n add-sen 5000         # chạy thử, ko ghi
python3 sekiro_save_tool.py restore ~/game/backups/sekiro/S0000-<ngày giờ>.sl2
```

Trước khi ghi, tool:

1. kiểm lại slot sau khi sửa (bộ đếm túi đồ, key item, máu, SteamID, cờ tượng Dilapidated Temple), lệch thì ko ghi;
2. kiểm `sekiro.exe` qua `tasklist.exe`, game còn chạy thì dừng;
3. backup save vào `~/game/backups/sekiro/` (đổi bằng `--backup-dir` hoặc `SEKIRO_BACKUP_DIR`);
4. ghi xong đọc lại, kiểm MD5 và các check trên. Lỗi thì tự chép backup về.

Nhóm item:

- **Bỏ cày** (thêm thoải mái): nguyên liệu prosthetic (Scrap Iron, Scrap Magnetite, Adamantite Scrap, Black/Yellow Gunpowder, Fulminated Mercury, Lump of Fat/Grave Wax), sen, skill point, Spirit Emblem, Pellet, đường, Mibu Balloon, Divine Confetti.
- **Phần thưởng khám phá** (Prayer Bead, Gourd Seed): cần `--progression`, vì thêm vào là bỏ qua miniboss và khám phá, ko phải bỏ cày.
- **Ko sửa**: Healing Gourd (số lần uống đi theo Gourd Seed), Attack Power, Memory của boss, cờ boss/quest.

Spirit Emblem mang theo tối đa bằng `max emblem` (15 lúc đầu, tăng khi nâng prosthetic). Muốn nhiều hơn thì đặt vào rương bằng `--where storage`.

## Chết thì mất gì

- Mất **một nửa sen đang mang** và **một nửa XP trong thanh skill hiện tại**. Skill point đã có, item và tiến độ ko mất.
- Unseen Aid (tỉ lệ ngẫu nhiên) giữ lại cả hai. Mỗi Rot Essence trong túi làm tỉ lệ này giảm.
- Chết hẳn (ko hồi sinh) thì Dragonrot có thể lan sang NPC. Dragon's Blood Droplet chữa được.
- Giảm thiệt hại: cất sen bằng Coin Purse (mua ở merchant), dùng Mibu Balloon of Soul trước khi đánh khó.

## Định dạng save

- `S0000.sl2` là container BND4 gồm 12 `USER_DATA`. Mỗi entry là 16 byte MD5 của phần thân rồi tới thân. Ko mã hoá.
- `USER_DATA000`-`009`: 10 slot nhân vật, mỗi slot 0x100000 byte. `010`: dữ liệu menu. `011`: trống.
- Trong thân slot:

| Offset | Nội dung |
|---|---|
| `0x33E54` | SteamID64 (u64), phải trùng tên thư mục save |
| `0x3446C` | HP, HP tối đa, HP gốc (3 × u32) |
| `0x34488` | Posture, tối đa, gốc |
| `0x3449C` | Attack Power |
| `0x344D0` | Sen đang mang; `0x344D4` tổng sen từng kiếm (u64) |
| `0x3459A` | Số Spirit Emblem mang tối đa (u16) |
| `0x345A8` | Skill level; `0x345AC` tổng XP (u64); `0x345B4` XP trong thanh hiện tại |
| `0x8F698` | 3 ô prosthetic, xen kẽ với ô vũ khí chính ở `0x8F69C` |
| `0x8F6FC` | Index lần nhặt của entry mới nhất (u16) |
| `0x8F700` | Số entry trong túi (u16); `0x8F704` số key item |
| `0x8F70C` | Túi đồ, 0x7000 byte, entry 16 byte: handle, item ID, số lượng, index |
| `0x9670C` | Key item, 0x2000 byte |
| `0x98710` | 10 ô item nhanh (handle, index) |
| `0x987A0` | Rương ở Sculptor's Idol, 0x9000 byte |
| `0xA1954` | Danh sách goods đã từng nhặt: số lượng (u32) rồi các cặp `(0x40000000 \| id, 1)` |

Entry túi đồ trống là `handle 0, id 0xFFFFFFFF`. Trường thứ 4 là `sort id << 12 | index lần nhặt`. Item mới tool lấy sort id từ bản cùng loại trong rương; ko có thì dùng chính item ID, chỉ ảnh hưởng thứ tự trong menu.

Handle `0x8...` là prosthetic/skill/vũ khí, `0x9...` là trang phục (memory), `0xB...` là goods. Skill point chưa dùng nằm ở goods ID 1200.

## Event flag (tiến độ)

Đầu slot là bộ nhớ cờ `FD4VirtualMemoryFlag` của game, chép nguyên: `0x30` là độ dài (0x33E00), dữ liệu từ `0x34`. Đơn vị nhỏ nhất là zone 0x80 byte = 1000 cờ (32 word u32, bit cao trước). 10 zone gộp thành một block.

Cờ ID `RAAGZnnn`: R = region (chữ số hàng chục triệu), AA = area, G = group, Z = zone, nnn = số trong zone.

- Region 0 chỉ có block 0 (cờ chung, boss ở 93xx).
- Region R ≥ 1 có 33 block, bắt đầu từ block `1 + 33*(R-1)`. Block đầu là cờ chung của region, block `k+1` là world block thứ k: m10_00, m11_00, m11_01, m11_02, m13_00, m15_00, m17_00, m20_00, m25_00.
- Vị trí: `0x34 + (block*10 + Z)*0x80 + (nnn/32)*4`, bit `31 - nnn%32` của u32 little-endian.

Đã kiểm với save thật: cờ tượng m10_00 (Hirata) và m11_00 (Ashina Outskirts) khớp key item và chỗ anh đã tới. Thứ tự các world block sau chưa kiểm, `progress` ghi chú ở vùng đó. Khi save tới Ashina Castle, Senpou... thì đối chiếu lại.

ID cờ boss và tượng lấy từ SoulSplitter (`src/SoulMemory/Sekiro/Boss.cs`, `Idol.cs`).

## Checklist

`sekiro_checklist.json` ghi chỗ lấy 40 Prayer Bead, 9 Gourd Seed, 10 prosthetic, 5 truyền thư và 15 boss (theo Sekiro Wiki trên Fandom). `checklist` ghép với save: prosthetic, truyền thư, boss, tượng biết chắc; Prayer Bead và Gourd Seed save chỉ có số lượng nên trang để anh tick tay.

## Nguồn

- [alfizari/Sekiro-Save-Editor](https://github.com/alfizari/Sekiro-Save-Editor): offset túi đồ, rương, bảng tên item (`sekiro_items.json` lấy từ đây).
- Crate Rust [`sekiro`](https://docs.rs/crate/sekiro/latest/source/src/sprj/player_game_data.rs): thứ tự trường trong `PlayerInfo`.
- [FrankvdStam/SoulSplitter](https://github.com/FrankvdStam/SoulSplitter): ID cờ boss và Sculptor's Idol, cách tính block/zone.
- Crate `sekiro` [event_flag.rs](https://docs.rs/crate/sekiro/latest/source/src/sprj/event_flag.rs): cấu trúc `FD4VirtualMemoryFlag`.
- [Sekiro Wiki (Fandom)](https://sekiro.fandom.com): vị trí item trong `sekiro_checklist.json` (CC BY-SA).
- [uberhalit/SimpleSekiroSavegameHelper](https://github.com/uberhalit/SimpleSekiroSavegameHelper): import/backup save.
