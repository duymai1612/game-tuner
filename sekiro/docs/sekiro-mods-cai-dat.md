# Mod Sekiro: danh sách và cách cài

Game ở `D:\SteamLibrary\steamapps\common\Sekiro` (Steam, bản 1.06). File mod để ở repo private `duymai1612/game-tuner-mods`, thư mục `sekiro/`; ko commit file mod vào repo này.

## Đang cài

| Mod | Ở đâu | Ghi chú |
|---|---|---|
| Sekiro Mod Engine (katalash) | `dinput8.dll`, `modengine.ini` trong thư mục game | Cài từ 2023. `modOverrideDirectory="\mods"`, `skipLogos=1`. |
| Việt hoá (font + chữ) | `mods\font\*`, `mods\menu\hi\01_common.sblytbnd.dcx`, `mods\msg\engus\{item,menu}.msgbnd.dcx` | Thay chữ tiếng Anh bằng tiếng Việt, nên game phải để ngôn ngữ English. Bản sao ở `game-tuner-mods/sekiro/viet-hoa-mod-engine/`. |
| Sekiro FPS Unlocker and more 1.2.5.2 (uberhalit, [GitHub](https://github.com/uberhalit/SekiroFpsUnlockAndMore)) | `SekiroFpsUnlockAndMore\` trong thư mục game, shortcut "Sekiro FPS Unlocker" ngoài Desktop | Cài 2026-12-06. Chạy riêng, ko sửa file game. |

## Dùng FPS Unlocker

1. Mở Sekiro qua Steam, vào tới menu chính.
2. Mở shortcut "Sekiro FPS Unlocker". Windows có thể hỏi quyền admin.
3. Tick "Unlock FPS" và nhập tần số màn hình (144, 165...). FOV, độ phân giải, borderless thì tuỳ.
4. Tool nhớ cấu hình trong thư mục của nó. Thoát game hẳn rồi mới đổi cấu hình.

FPS cao làm vài cảnh vật lý lệch (ví dụ cảnh bơi), thấy lạ thì về 60.

## Ko cài và vì sao

- **QoL Mega Merge, Easy Mode Modpack** (Nexus): sửa `menu`/`msg` hoặc `gameparam`. Mod Engine chỉ đọc một bộ file, nên chúng sẽ đè mất chữ Việt hoá hoặc xung đột. Muốn dùng thì phải gộp tay bằng công cụ sửa FMG/param.
- **Mod hiện item trên map**: ko có cho Sekiro (game ko có bản đồ trong game). Thay bằng trang [Checklist item Sekiro](https://claude.ai/artifact/N3ZSREfEJoYTCUQKCSKd4t) đọc từ save.
- **Randomizer, Boss Rush** (thefifthmatt): để dành sau khi phá đảo.

## Gỡ

- FPS Unlocker: xoá thư mục `SekiroFpsUnlockAndMore` và shortcut.
- Việt hoá: xoá `mods\font`, `mods\menu`, `mods\msg`.
- Mod Engine: xoá `dinput8.dll` và `modengine.ini`. Steam "Verify integrity" ko xoá hai file này, phải xoá tay.
