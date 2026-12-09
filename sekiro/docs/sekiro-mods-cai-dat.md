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

## Đã tải, chưa cài

Hai gói nằm trong `game-tuner-mods/sekiro/`, kiểm bằng `shasum -a 256 -c SHA256SUMS`. Cả hai là DLL, ko thay file chữ nên giữ được Việt hoá. Thoát game hẳn trước khi chép. Chưa ai chạy chung Mod Engine, Weapon Wheel và FPS Native; game crash lúc mở thì gỡ FPS Native trước.

### Sekiro Weapon Wheel 1.2.1

Tmsrise, [Nexus mod 1058](https://www.nexusmods.com/sekiro/mods/1058). Vòng chọn combat art và prosthetic, 6 đến 10 ô. Tay cầm: giữ D-pad xuống rồi gạt cần phải. Chọn đồ cho vòng ở mục mới trong menu pause. Chỉ chạy trên bản 1.06.

1. Giải nén zip, chép thư mục `WeaponWheelResources` vào thư mục game.
2. Chép `dinput8.dll` của mod vào thư mục game nhưng đổi tên thành `WeaponWheel.dll`. Ko chép đè `dinput8.dll` đang có: đó là Mod Engine, mất nó là mất Việt hoá.
3. Trong `modengine.ini`, sửa `chainDInput8DLLPath=""` thành `chainDInput8DLLPath="\WeaponWheel.dll"`.
4. Game báo thiếu `MSVCP140.dll` thì cài Microsoft Visual C++ Redistributable x64.

Tên đồ trên vòng đọc từ chữ trong game, chưa thử với Việt hoá. Gỡ: xoá `WeaponWheel.dll` và `WeaponWheelResources`, trả `chainDInput8DLLPath=""`.

### Sekiro FPS Unlock and More Native 1.9.6

rootBrz, [Nexus mod 2942](https://www.nexusmods.com/sekiro/mods/2942), nguồn trên [GitHub](https://github.com/rootBrz/SekiroFPSUnlockAndMoreNative). Làm việc của FPS Unlocker 1.2.5.2 nhưng chỉnh ngay trong menu Settings của game, nên ko phải mở tool riêng mỗi lần. Dùng một trong hai, ko chạy cùng lúc.

1. Giải nén 7z, chép `d3dcompiler_43.dll` vào cạnh `sekiro.exe`.
2. Vào game: Graphics Options có FPS Limit, VSync, tỉ lệ màn hình. Camera Options có FOV, tắt camera tự xoay. Game Options có tự nhặt đồ (bật sẵn), tắt phạt khi chết và tắt Dragonrot (hai cái này mặc định ko bật).
3. Cấu hình lưu ở `SekiroFPSUnlockAndMoreNative.ini` trong thư mục game.

Mod mới đăng ngày 27/10/2026, tác giả ghi một phần viết bằng AI. Gỡ: xoá `d3dcompiler_43.dll` và file ini.

## Ko cài và vì sao

- **QoL Mega Merge, Easy Mode Modpack** (Nexus): sửa `menu`/`msg` hoặc `gameparam`. Mod Engine chỉ đọc một bộ file, nên chúng sẽ đè mất chữ Việt hoá hoặc xung đột. Muốn dùng thì phải gộp tay bằng công cụ sửa FMG/param.
- **Mod hiện item trên map**: ko có cho Sekiro (game ko có bản đồ trong game). Thay bằng trang [Checklist item Sekiro](https://claude.ai/artifact/N3ZSREfEJoYTCUQKCSKd4t) đọc từ save.
- **Randomizer, Boss Rush** (thefifthmatt): để dành sau khi phá đảo.

## Gỡ

- FPS Unlocker: xoá thư mục `SekiroFpsUnlockAndMore` và shortcut.
- Việt hoá: xoá `mods\font`, `mods\menu`, `mods\msg`.
- Mod Engine: xoá `dinput8.dll` và `modengine.ini`. Steam "Verify integrity" ko xoá hai file này, phải xoá tay.
