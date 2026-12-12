# Sekiro save tool

Luật chung của repo ở [../CLAUDE.md](../CLAUDE.md). Đọc [docs/sekiro-tool-cai-dat-va-su-dung.md](docs/sekiro-tool-cai-dat-va-su-dung.md) trước khi chạy tool.

## Luật
- Save PC ko mã hoá, chỉ có MD5 trước mỗi `USER_DATA`. Tool tự tính lại MD5; ko sửa tay bằng hex editor.
- Offset lấy từ save thật, đối chiếu với alfizari/Sekiro-Save-Editor và struct `PlayerInfo` của crate Rust `sekiro`. Tool kiểm offset mỗi lần chạy; báo lệch thì dừng và tra lại, ko nới check cho qua.
- Anh muốn tool bỏ phần cày để tập trung trải nghiệm: sen, skill point, nguyên liệu prosthetic, đồ tiêu hao, Spirit Emblem thì thêm thoải mái. Prayer Bead/Gourd Seed (phần thưởng khám phá) chỉ thêm khi anh hỏi. Ko sửa Healing Gourd, Attack Power, Memory boss hay cờ boss/quest.
- Event flag: layout và thứ tự world block ở doc. Chỉ m10_00 và m11_00 đã kiểm bằng save thật; save tới vùng mới thì đối chiếu cờ tượng với chỗ anh đã tới rồi cập nhật `VERIFIED_WORLD_BLOCKS`.
- Mỗi item có giới hạn mang riêng (menu item hiện dạng `đang có/tối đa`). Đặt số lượng trong giới hạn đó, phần dư game cất vào rương.
- Tên item lấy từ `sekiro_items.json`. Thấy `? <id>` thì tra rồi mới thêm tên, ko đoán.
- Lộ trình chơi và trang bị: https://claude.ai/artifact/HfYDnS4uEaXiyqxBKPYRHZ, nguồn ở `docs/sekiro-lo-trinh.html`. Check save xong thì sửa file rồi publish lại vào cùng link.
- Checklist item: https://claude.ai/artifact/N3ZSREfEJoYTCUQKCSKd4t, nguồn `docs/sekiro-checklist.html`. Cập nhật bằng `checklist --page docs/sekiro-checklist.html` rồi publish lại cùng link. Vị trí item sửa trong `sekiro_checklist.json`, lấy từ wiki, ko viết theo trí nhớ.
- Mod: [docs/sekiro-mods-cai-dat.md](docs/sekiro-mods-cai-dat.md). Anh dùng bản Việt hoá qua Mod Engine: mod nào đụng `menu`/`msg` sẽ đè chữ Việt, hỏi trước khi cài. Tên tiếng Việt đọc từ mod lúc chạy, ko chép vào repo public.
- Save có SteamID trong đường dẫn và trong slot: ko commit save hay output chứa đường dẫn.
