#!/usr/bin/env python3
"""
Sekiro: Shadows Die Twice save tool (PC Steam, offline).

Reads and edits S0000.sl2. Aimed at skipping the grind, not the game:
  info            stats, sen, XP, skill points, emblems, equipped tools
  progress        bosses beaten and Sculptor's Idols lit (from event flags)
  items           held items, key items and storage (Sculptor's Idol chest)
  addable         items `add-item` knows how to create
  checklist       Prayer Beads, Gourd Seeds, prosthetics, texts, bosses vs where to find them
  set-sen/add-sen sen you carry
  skill-points    set unspent skill points
  set-qty         quantity of an item you already own
  add-item        add an item (material, consumable, Prayer Bead, Gourd Seed...)
  restore         copy a backup back

The PC save is a BND4 container with 12 USER_DATA entries. They are NOT
encrypted: each entry is a 16-byte MD5 of its body followed by the body
(USER_DATA000..009 = character slots of 0x100000 bytes, 010 = menu data,
011 = unused). The tool recomputes the MD5 after an edit.

Offsets were checked against a real save, alfizari/Sekiro-Save-Editor, the
PlayerInfo/event-flag layout in the `sekiro` Rust crate, and the flag IDs in
SoulSplitter. They are validated on every run; the tool refuses to write when
the file does not look the way it expects.

No third-party dependencies. Python 3.8+.
"""

import argparse
import glob
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------- layout
BND4_MAGIC = b"BND4"
SLOT_COUNT = 10
SLOT_LEN = 0x100000
SLOT_STRIDE = 0x100010           # md5(0x10) + body
FIRST_SLOT = 0x300               # md5 of USER_DATA000

# Event flags: the game's FD4VirtualMemoryFlag buffer, dumped as-is.
FLAGS_LEN_OFF = 0x30             # u32 = 0x33E00
FLAGS_START = 0x34
FLAGS_LEN = 0x33E00
ZONE_LEN = 0x80                  # 1000 flags (32 u32 words, MSB first)
ZONES_PER_BLOCK = 10
BLOCKS_PER_REGION = 33           # region 0 has a single block, regions 1-5 have 33
# World blocks in the order the game numbers them. Verified for m10_00 and
# m11_00 against a real save (idol flags match the items); the rest follow
# the map numbering and still need a save that reaches them.
WORLD_BLOCKS = [(10, 0), (11, 0), (11, 1), (11, 2), (13, 0), (15, 0), (17, 0), (20, 0), (25, 0)]
VERIFIED_WORLD_BLOCKS = {(10, 0), (11, 0)}

STEAM_ID_OFF = 0x33E54           # u64, must match the save's folder name

# PlayerInfo (see `sekiro` crate sprj/player_game_data.rs) starts here.
PI = 0x34464
PI_HP = PI + 0x08                # hp, max_hp, base_max_hp
PI_POSTURE = PI + 0x24           # sp, max_sp, base_max_sp (posture)
PI_ATTACK = PI + 0x38            # "attunement" slot = Attack Power level
PI_SOUL_LEVEL = PI + 0x68        # always 1 in Sekiro
PI_SEN = PI + 0x6C
PI_SEN_TOTAL = PI + 0x70         # u64, sen ever earned
PI_MAX_EMBLEMS = PI + 0x136      # u16
PI_SKILL_LEVEL = PI + 0x144
PI_XP_TOTAL = PI + 0x148         # u64
PI_XP_BAR = PI + 0x150           # XP in the current skill-point bar (half is lost on death)

# EquipInventoryData
EQUIP_PROSTHETIC = (0x8F698, 0x8F6A0, 0x8F6A8)   # 3 prosthetic tool slots
EQUIP_WEAPON = 0x8F69C                          # Kusabimaru + equipped combat art
INV_LAST_INDEX = 0x8F6FC         # u16, acquisition index of the newest held entry
INV_COUNT = 0x8F700              # u16, number of held entries
KEY_COUNT = 0x8F704              # u16, number of key-item entries
INV_START = 0x8F70C
INV_LEN = 0x7000
KEY_START = 0x9670C
KEY_LEN = 0x2000
QUICK_START = 0x98710            # quick item wheel: (handle u32, inv index u32) x 10
QUICK_SLOTS = 10
STORAGE_START = 0x987A0
STORAGE_LEN = 0x9000
ENTRY_LEN = 16                   # handle u32 | item id u32 | qty u32 | (sort id << 12 | acquisition index)
SEEN_COUNT = 0xA1954             # u32, entries in the "items seen" list below
SEEN_START = 0xA1958             # (0x40000000 | goods id, 1) pairs
SEEN_MAX = 0x400

CAT_WEAPON, CAT_ARMOR, CAT_GOODS = 0x8, 0x9, 0xB
GOODS_SKILL_POINT = 1200
GOODS_SPIRIT_EMBLEM = 1000
GOODS_HEALING_GOURD = 3000       # charges come from Gourd Seeds, not a stack
MAX_SEN = 999_999_999
MAX_SKILL_POINTS = 999
MAX_GOODS_QTY = 99               # hold cap for most consumables

# Items add-item may create: id -> (list, cap). "held" = normal inventory,
# "key" = key items. Lists come from where the game puts them in a real save.
ADDABLE = {
    # skip the farming: prosthetic upgrade materials
    6000: ("held", 99),    # Scrap Iron
    6010: ("held", 99),    # Scrap Magnetite
    6020: ("held", 99),    # Adamantite Scrap
    6100: ("held", 99),    # Black Gunpowder
    6200: ("held", 99),    # Yellow Gunpowder
    6210: ("held", 99),    # Fulminated Mercury
    6300: ("held", 99),    # Lump of Fat Wax
    6310: ("held", 99),    # Lump of Grave Wax
    # consumables you would otherwise buy or grind
    1000: ("held", None),  # Spirit Emblem (cap = max emblems)
    3020: ("held", 99),    # Pellet
    3400: ("held", 99),    # Ako's Sugar
    3410: ("held", 99),    # Yashariku's Sugar
    3420: ("held", 99),    # Ungo's Sugar
    3430: ("held", 99),    # Gokan's Sugar
    3440: ("held", 99),    # Gachiin's Sugar
    3450: ("held", 99),    # Divine Confetti
    3500: ("held", 99),    # Ceramic Shard
    3510: ("held", 99),    # Fistful of Ash
    3520: ("held", 99),    # Oil
    3530: ("held", 99),    # Snap Seed
    3600: ("held", 99),    # Mibu Balloon of Wealth
    3610: ("held", 99),    # Mibu Balloon of Soul
    3630: ("held", 99),    # Mibu Balloon of Spirit
    3640: ("held", 99),    # Mibu Pilgrimage Balloon
    3200: ("held", 99),    # Antidote Powder
    3210: ("held", 99),    # Dousing Powder
    # progression rewards (ask before using: these skip exploration, not grind)
    4000: ("key", 99),     # Prayer Bead
    4400: ("key", 9),      # Gourd Seed
    10000: ("key", 999),   # Treasure Carp Scale
}
PROGRESSION_ITEMS = {4000, 4400}

BOSS_FLAGS = [
    (9301, "Gyoubu Masataka Oniwa"), (9302, "Lady Butterfly"), (9303, "Genichiro Ashina"),
    (9304, "Guardian Ape"), (9305, "Folding Screen Monkeys"), (9306, "Corrupted Monk (ghost)"),
    (9307, "Headless Ape"), (9308, "Great Shinobi Owl"), (9309, "True Corrupted Monk"),
    (9310, "Divine Dragon"), (9313, "Demon of Hatred"), (9315, "Emma, the Gentle Blade"),
    (9316, "Isshin Ashina"), (9317, "Owl (Father)"), (9312, "Isshin, the Sword Saint"),
]
IDOL_FLAGS = [
    ("Ashina Outskirts", [(11100000, "Dilapidated Temple"), (11100001, "Outskirts Wall - Gate Path"),
                          (11100002, "Outskirts Wall - Stairway"), (11100006, "Ashina Outskirts"),
                          (11100003, "Underbridge Valley"), (11100004, "Ashina Castle Fortress"),
                          (11100005, "Ashina Castle Gate"), (11100007, "Flames of Hatred")]),
    ("Hirata Estate", [(11000000, "Dragonspring - Hirata Estate"), (11000001, "Estate Path"),
                       (11000002, "Bamboo Thicket Slope"), (11000003, "Hirata Estate - Main Hall"),
                       (11000004, "Hirata Estate - Hidden Temple"), (11000005, "Hirata Audience Chamber")]),
    ("Ashina Castle", [(11110000, "Ashina Castle"), (11110001, "Upper Tower - Antechamber"),
                       (11110002, "Castle Tower Lookout"), (11110003, "Upper Tower - Kuro's Room"),
                       (11110004, "Great Serpent Shrine"), (11110005, "Abandoned Dungeon Entrance"),
                       (11110006, "Old Grave"), (11110007, "Upper Tower - Ashina Dojo"),
                       (11120000, "Near Secret Passage"), (11120001, "Ashina Reservoir")]),
    ("Abandoned Dungeon", [(11300000, "Underground Waterway"), (11300001, "Bottomless Hole")]),
    ("Senpou Temple", [(12000000, "Senpou Temple, Mt. Kongo"), (12000001, "Shugendo"),
                       (12000002, "Temple Grounds"), (12000003, "Main Hall"), (12000004, "Inner Sanctum"),
                       (12000005, "Sunken Valley Cavern"), (12000006, "Bell Demon's Temple")]),
    ("Sunken Valley", [(11700000, "Sunken Valley"), (11700001, "Gun Fort"), (11700002, "Riven Cave"),
                       (11700003, "Guardian Ape's Watering Hole"), (11700007, "Under-Shrine Valley"),
                       (11700008, "Bodhisattva Valley")]),
    ("Ashina Depths", [(11700004, "Poison Pool"), (11700005, "Ashina Depths"), (11700006, "Guardian Ape's Burrow"),
                       (11500000, "Hidden Forest"), (11500001, "Mibu Village"), (11500002, "Water Mill"),
                       (11500003, "Wedding Cave Door")]),
    ("Fountainhead Palace", [(12500000, "Fountainhead Palace"), (12500001, "Vermilion Bridge"),
                             (12500006, "Mibu Manor"), (12500002, "Flower Viewing Stage"),
                             (12500003, "Great Sakura"), (12500004, "Palace Grounds"),
                             (12500007, "Feeding Grounds"), (12500008, "Near Pot Noble"),
                             (12500005, "Sanctuary")]),
]

DEFAULT_BACKUP_DIR = os.path.expanduser("~/game/backups/sekiro")


def die(msg):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(1)


# ---------------------------------------------------------------- names
def load_names():
    path = os.path.join(HERE, "sekiro_items.json")
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    names = {
        CAT_WEAPON: {int(k): v for k, v in raw["weapons"].items()},
        CAT_ARMOR: {int(k): v for k, v in raw["armor"].items()},
        CAT_GOODS: {int(k): v for k, v in raw["goods"].items()},
    }
    # Entries the source table leaves blank.
    names[CAT_WEAPON].update({5000: "Kusabimaru", 110000: "(tay không / ô trống)"})
    names[CAT_GOODS].setdefault(3520, "Oil")
    return names


NAMES = load_names()


def item_name(cat, item_id):
    return NAMES.get(cat, {}).get(item_id, f"? {item_id}")


# ---------------------------------------------------------------- Vietnamese names
# If the Việt hoá mod is installed through Mod Engine, its text archives hold
# the names the player sees. Read them at run time; never copy them into git.
def find_game_dir():
    env = os.environ.get("SEKIRO_GAME")
    if env:
        return env
    for pat in ("/mnt/*/SteamLibrary/steamapps/common/Sekiro",
                "/mnt/c/Program Files (x86)/Steam/steamapps/common/Sekiro"):
        hits = sorted(glob.glob(pat))
        if hits:
            return hits[0]
    return None


def _dcx(path):
    import zlib
    with open(path, "rb") as f:
        d = f.read()
    if d[:4] != b"DCX\0" or d[0x28:0x2C] != b"DFLT":
        raise ValueError("not a DFLT DCX")
    return zlib.decompress(d[0x4C:])


def _bnd4(raw):
    n = struct.unpack_from("<I", raw, 0x0C)[0]
    es = struct.unpack_from("<Q", raw, 0x20)[0]
    out = {}
    for i in range(n):
        o = 0x40 + i * es
        size = struct.unpack_from("<Q", raw, o + 0x08)[0]
        off = struct.unpack_from("<I", raw, o + 0x18)[0]
        noff = struct.unpack_from("<I", raw, o + (0x20 if es >= 0x24 else 0x1C))[0]
        e = noff
        while raw[e:e + 2] != b"\0\0":
            e += 2
        out[raw[noff:e].decode("utf-16le").split("\\")[-1]] = raw[off:off + size]
    return out


def _fmg(b):
    groups = struct.unpack_from("<I", b, 0x0C)[0]
    table = struct.unpack_from("<Q", b, 0x18)[0]
    res = {}
    for g in range(groups):
        idx, first, last = struct.unpack_from("<iii", b, 0x28 + g * 16)
        for k, id_ in enumerate(range(first, last + 1)):
            so = struct.unpack_from("<Q", b, table + (idx + k) * 8)[0]
            if not so:
                continue
            e = so
            while b[e:e + 2] != b"\0\0":
                e += 2
            res[id_] = b[so:e].decode("utf-16le")
    return res


def load_vi_names():
    game = find_game_dir()
    vi = {CAT_GOODS: {}, CAT_WEAPON: {}, "idol": {}}
    if not game:
        return vi
    msg = os.path.join(game, "mods", "msg", "engus")
    try:
        item = _bnd4(_dcx(os.path.join(msg, "item.msgbnd.dcx")))
        vi[CAT_GOODS] = _fmg(item["アイテム名.fmg"])
        vi[CAT_WEAPON] = _fmg(item["武器名.fmg"])
        menu = _bnd4(_dcx(os.path.join(msg, "menu.msgbnd.dcx")))
        vi["idol"] = {k: v for k, v in _fmg(menu["NTC_メニューテキスト.fmg"]).items() if 201000 <= k < 203000}
    except (OSError, KeyError, ValueError, struct.error):
        pass
    return vi


VI = load_vi_names()


def vi_name(cat, item_id):
    v = VI.get(cat, {}).get(item_id)
    return None if not v or v.startswith("<?") or v.strip("- ") == "" else v


def show_name(cat, item_id):
    """English name, plus the in-game Vietnamese one when the mod is installed."""
    en = item_name(cat, item_id)
    v = vi_name(cat, item_id)
    return f"{v} ({en})" if v and v != en else en


def idol_vi(flag):
    # idol flag 1AAG0NNN <-> menu text 20AAGN (e.g. 11100003 -> 201103)
    area, group, n = flag // 100_000 % 100, flag // 10_000 % 10, flag % 1000
    return VI["idol"].get(200000 + area * 100 + group * 10 + n)


def goods_by_query(query, pool):
    """Resolve a goods name or id among `pool` (iterable of ids)."""
    pool = list(pool)
    if query.isdigit():
        hits = [i for i in pool if i == int(query)]
    else:
        q = query.lower()
        names = {i: (item_name(CAT_GOODS, i).lower(), (vi_name(CAT_GOODS, i) or "").lower()) for i in pool}
        hits = [i for i, ns in names.items() if q in ns] or \
               [i for i, ns in names.items() if any(q in n for n in ns if n)]
    if not hits:
        return None
    if len(hits) > 1:
        die("several matches: " + ", ".join(f"{i} {item_name(CAT_GOODS, i)}" for i in hits))
    return hits[0]


# ---------------------------------------------------------------- event flags
def flag_location(flag):
    """(byte offset in slot, bit mask) of an event flag, or None if not mapped."""
    region = flag // 10_000_000
    area = flag // 100_000 % 100
    group = flag // 10_000 % 10
    zone = flag // 1000 % 10
    if area >= 90 or area + group == 0:
        block = 0 if region == 0 else 1 + BLOCKS_PER_REGION * (region - 1)
    else:
        if region == 0 or (area, group) not in WORLD_BLOCKS:
            return None
        block = 1 + BLOCKS_PER_REGION * (region - 1) + WORLD_BLOCKS.index((area, group)) + 1
    off = FLAGS_START + (block * ZONES_PER_BLOCK + zone) * ZONE_LEN + (flag % 1000) // 32 * 4
    return off, 1 << (31 - flag % 32)


def flag_verified(flag):
    area, group = flag // 100_000 % 100, flag // 10_000 % 10
    return area >= 90 or area + group == 0 or (area, group) in VERIFIED_WORLD_BLOCKS


# ---------------------------------------------------------------- save file
def find_save(arg):
    if arg:
        return arg
    env = os.environ.get("SEKIRO_SAVE")
    if env:
        return env
    hits = sorted(glob.glob("/mnt/c/Users/*/AppData/Roaming/Sekiro/*/S0000.sl2"))
    if not hits:
        die("no S0000.sl2 under /mnt/c/Users/*/AppData/Roaming/Sekiro; pass --save or set SEKIRO_SAVE")
    if len(hits) > 1:
        die("several saves found, pick one with --save:\n  " + "\n  ".join(hits))
    return hits[0]


class Entry:
    __slots__ = ("off", "handle", "raw_id", "qty", "index")

    def __init__(self, off, handle, raw_id, qty, index):
        self.off, self.handle, self.raw_id, self.qty, self.index = off, handle, raw_id, qty, index

    @property
    def cat(self):
        return self.handle >> 28

    @property
    def item_id(self):
        # goods are stored as 0x4000_0000 | id, armor as 0x1000_0000 | id
        return self.raw_id & 0x0FFFFFFF

    @property
    def name(self):
        return item_name(self.cat, self.item_id)


class Slot:
    def __init__(self, data, n):
        self.n = n
        self.md5_off = FIRST_SLOT + n * SLOT_STRIDE
        self.body_off = self.md5_off + 0x10
        self.body = bytearray(data[self.body_off:self.body_off + SLOT_LEN])

    def u16(self, off):
        return struct.unpack_from("<H", self.body, off)[0]

    def u32(self, off):
        return struct.unpack_from("<I", self.body, off)[0]

    def u64(self, off):
        return struct.unpack_from("<Q", self.body, off)[0]

    def put_u16(self, off, v):
        struct.pack_into("<H", self.body, off, v)

    def put_u32(self, off, v):
        struct.pack_into("<I", self.body, off, v)

    def used(self):
        return any(self.body[:0x40])

    def flag(self, flag):
        loc = flag_location(flag)
        if loc is None:
            return None
        off, mask = loc
        return bool(self.u32(off) & mask)

    def entries(self, start, length):
        out = []
        for off in range(start, start + length, ENTRY_LEN):
            h, rid, q, idx = struct.unpack_from("<IIII", self.body, off)
            if h in (0, 0xFFFFFFFF):
                continue
            out.append(Entry(off, h, rid, q, idx))
        return out

    def held(self):
        return self.entries(INV_START, INV_LEN)

    def keys(self):
        return self.entries(KEY_START, KEY_LEN)

    def storage(self):
        return self.entries(STORAGE_START, STORAGE_LEN)

    def by_handle(self):
        return {e.handle: e for e in self.held()}

    def goods(self, where):
        lst = {"held": self.held, "key": self.keys, "storage": self.storage}[where]()
        return [e for e in lst if e.cat == CAT_GOODS]

    def max_emblems(self):
        return self.u16(PI_MAX_EMBLEMS)

    def free_entry(self, start, length):
        for off in range(start, start + length, ENTRY_LEN):
            # empty entries are handle 0, id 0xFFFFFFFF, qty 0, index 0
            if self.u32(off) == 0 and self.u32(off + 4) in (0, 0xFFFFFFFF) and not any(self.body[off + 8:off + 16]):
                return off
        return None

    def mark_seen(self, item_id):
        n = self.u32(SEEN_COUNT)
        raw = 0x40000000 | item_id
        for i in range(n):
            if self.u32(SEEN_START + 8 * i) == raw:
                return
        if n >= SEEN_MAX:
            return
        self.put_u32(SEEN_START + 8 * n, raw)
        self.put_u32(SEEN_START + 8 * n + 4, 1)
        self.put_u32(SEEN_COUNT, n + 1)

    def new_goods(self, item_id, qty, where):
        """Create a goods entry in the held or key list."""
        start, length, count_off = (INV_START, INV_LEN, INV_COUNT) if where == "held" else (KEY_START, KEY_LEN, KEY_COUNT)
        off = self.free_entry(start, length)
        if off is None:
            die(f"no free {where} entry left")
        existing = self.entries(start, length)
        last = max((e.index & 0xFFF for e in existing), default=0x100 if where == "held" else -1)
        if where == "held":
            last = max(last, self.u16(INV_LAST_INDEX))
        low = last + 1
        if low > 0xFFF:
            die("acquisition index overflow")
        # Upper bits are the menu sort id; reuse the game's value when the same
        # item sits in storage, otherwise sort by item id.
        sort = next((e.index >> 12 for e in self.storage() if e.item_id == item_id and e.cat == CAT_GOODS), item_id)
        struct.pack_into("<IIII", self.body, off, 0xB0000000 | item_id, 0x40000000 | item_id, qty, (sort << 12) | low)
        self.put_u16(count_off, self.u16(count_off) + 1)
        if where == "held":
            self.put_u16(INV_LAST_INDEX, low)
        self.mark_seen(item_id)
        return off


class Save:
    def __init__(self, path):
        self.path = path
        with open(path, "rb") as f:
            self.data = bytearray(f.read())
        self.check_container()

    def check_container(self):
        d = self.data
        if d[:4] != BND4_MAGIC:
            die("not a PC BND4 save (PS4 saves are not supported)")
        count = struct.unpack_from("<I", d, 0x0C)[0]
        if count != 12:
            die(f"expected 12 USER_DATA entries, found {count}")
        for n in range(SLOT_COUNT):
            off = FIRST_SLOT + n * SLOT_STRIDE
            entry = 0x40 + n * 0x20
            size, data_off = struct.unpack_from("<QI", d, entry + 0x08)
            if size != SLOT_STRIDE or data_off != off:
                die(f"USER_DATA{n:03} header says size {size:#x} at {data_off:#x}, expected {SLOT_STRIDE:#x} at {off:#x}")
            body = bytes(d[off + 0x10:off + 0x10 + SLOT_LEN])
            if hashlib.md5(body).digest() != bytes(d[off:off + 0x10]):
                die(f"USER_DATA{n:03} MD5 mismatch: the file is damaged or not a Sekiro save")

    def slot(self, n):
        return Slot(self.data, n)

    def used_slots(self):
        return [n for n in range(SLOT_COUNT) if self.slot(n).used()]

    def commit(self, slot):
        body = bytes(slot.body)
        self.data[slot.body_off:slot.body_off + SLOT_LEN] = body
        self.data[slot.md5_off:slot.md5_off + 0x10] = hashlib.md5(body).digest()


def validate_slot(save, slot):
    """Refuse to trust the offsets unless the slot looks like a real character."""
    problems = []
    folder = os.path.basename(os.path.dirname(os.path.abspath(save.path)))
    sid = slot.u64(STEAM_ID_OFF)
    if folder.isdigit() and int(folder) != sid:
        problems.append(f"SteamID in slot ({sid}) != save folder ({folder})")
    if slot.u32(FLAGS_LEN_OFF) != FLAGS_LEN:
        problems.append(f"event flag length {slot.u32(FLAGS_LEN_OFF):#x}, expected {FLAGS_LEN:#x}")
    hp, max_hp, base_hp = struct.unpack_from("<III", slot.body, PI_HP)
    if not (0 < max_hp <= 100000 and hp <= max_hp and base_hp <= 100000):
        problems.append(f"HP looks wrong ({hp}/{max_hp}/{base_hp})")
    sp, max_sp, _ = struct.unpack_from("<III", slot.body, PI_POSTURE)
    if not (0 < max_sp <= 100000 and sp <= max_sp):
        problems.append(f"posture looks wrong ({sp}/{max_sp})")
    if slot.u32(PI_SOUL_LEVEL) != 1:
        problems.append(f"soul level slot is {slot.u32(PI_SOUL_LEVEL)}, expected 1")
    if slot.u32(PI_SEN) > slot.u64(PI_SEN_TOTAL) and slot.u64(PI_SEN_TOTAL) != 0:
        problems.append("current sen is above total sen earned")
    held, keys = slot.held(), slot.keys()
    if slot.u16(INV_COUNT) != len(held):
        problems.append(f"held counter {slot.u16(INV_COUNT)} != {len(held)} entries found")
    if slot.u16(KEY_COUNT) != len(keys):
        problems.append(f"key counter {slot.u16(KEY_COUNT)} != {len(keys)} entries found")
    for e in held + keys + slot.storage():
        if e.cat not in (CAT_WEAPON, CAT_ARMOR, CAT_GOODS):
            problems.append(f"odd item handle {e.handle:#x} at {e.off:#x}")
            break
        if e.cat == CAT_GOODS and (e.raw_id >> 28) != 0x4:
            problems.append(f"goods entry {e.handle:#x} has id {e.raw_id:#x}")
            break
    # Dilapidated Temple idol is lit in every save past the tutorial: if the
    # flag mapping were off this would read 0.
    if slot.u16(INV_COUNT) > 10 and not slot.flag(11100000):
        problems.append("event flags: Dilapidated Temple idol not set, flag layout may be off")
    return problems


# ---------------------------------------------------------------- safety
def game_running():
    if "microsoft" not in os.uname().release.lower():
        return False
    try:
        out = subprocess.run(["tasklist.exe", "/fo", "csv", "/nh"], capture_output=True,
                             text=True, errors="replace", timeout=15).stdout
    except (OSError, subprocess.SubprocessError):
        die("cannot list Windows processes to check that Sekiro is closed; refusing to write.")
    return "sekiro.exe" in out.lower()


def backup(path, backup_dir):
    os.makedirs(backup_dir, exist_ok=True)
    stamp = time.strftime('%Y%m%d-%H%M%S')
    dst = os.path.join(backup_dir, f"S0000-{stamp}.sl2")
    n = 2
    while os.path.exists(dst):
        dst = os.path.join(backup_dir, f"S0000-{stamp}-{n}.sl2")
        n += 1
    shutil.copy2(path, dst)
    return dst


def write_save(args, save, slot, changes):
    summary = "; ".join(changes)
    problems = validate_slot(save, slot)
    if problems:
        die("edit would leave the slot inconsistent, nothing written: " + "; ".join(problems))
    save.commit(slot)
    if args.dry_run:
        print(f"dry run, nothing written: {summary}")
        return
    if game_running():
        die("sekiro.exe is running. Quit to the desktop first, or the game overwrites the edit.")
    if not args.yes:
        if input(f"{summary}. Write the save? [y/N] ").strip().lower() != "y":
            print("cancelled")
            return
    dst = backup(save.path, args.backup_dir)
    tmp = save.path + ".tmp-sekiro-tool"
    with open(tmp, "wb") as f:
        f.write(save.data)
    os.replace(tmp, save.path)
    again = Save(save.path)
    problems = validate_slot(again, again.slot(slot.n))
    if problems:
        shutil.copy2(dst, save.path)
        die("re-read check failed, backup restored: " + "; ".join(problems))
    print(f"written: {summary}\nbackup: {dst}")
    print("Next: open the game, load, check in the menu, quit from the menu and let Steam Cloud sync.")


# ---------------------------------------------------------------- commands
def pick_slot(save, n):
    used = save.used_slots()
    if not used:
        die("no character in this save")
    if n is None:
        if len(used) > 1:
            die(f"several characters in slots {used}; choose one with --slot")
        n = used[0]
    if n not in used:
        die(f"slot {n} is empty; used slots: {used}")
    slot = save.slot(n)
    problems = validate_slot(save, slot)
    if problems:
        die("the slot does not match the layout this tool knows: " + "; ".join(problems))
    return slot


def find_entry(slot, item_id, where):
    return next((e for e in slot.goods(where) if e.item_id == item_id), None)


def skill_points(slot):
    e = find_entry(slot, GOODS_SKILL_POINT, "held")
    return e.qty if e else 0


def cmd_info(args, save):
    slot = pick_slot(save, args.slot)
    b = slot.body
    hp, max_hp, _ = struct.unpack_from("<III", b, PI_HP)
    sp, max_sp, _ = struct.unpack_from("<III", b, PI_POSTURE)
    handles = slot.by_handle()

    def label(h):
        e = handles.get(h)
        return show_name(e.cat, e.item_id) if e else ("(trống)" if h in (0, 0xFFFFFFFF) else f"? {h:#x}")

    beads = find_entry(slot, 4000, "key")
    print(f"slot {slot.n}")
    print(f"Vitality (HP trong save): {hp}/{max_hp}   Posture: {sp}/{max_sp}")
    print(f"Attack Power: {slot.u32(PI_ATTACK)}   Prayer Bead đang giữ: {beads.qty if beads else 0}")
    print(f"Sen: {slot.u32(PI_SEN)}   (tổng sen từng kiếm: {slot.u64(PI_SEN_TOTAL)})")
    print(f"Skill level: {slot.u32(PI_SKILL_LEVEL)}   XP tổng: {slot.u64(PI_XP_TOTAL)}   "
          f"XP trong thanh hiện tại: {slot.u32(PI_XP_BAR)}   Skill point chưa dùng: {skill_points(slot)}")
    print(f"Spirit Emblem mang tối đa: {slot.max_emblems()}")
    print("Kusabimaru / combat art: " + label(slot.u32(EQUIP_WEAPON)))
    print("Prosthetic đang lắp: " + ", ".join(label(slot.u32(o)) for o in EQUIP_PROSTHETIC))
    quick = [label(slot.u32(QUICK_START + i * 8)) for i in range(QUICK_SLOTS)
             if slot.u32(QUICK_START + i * 8) not in (0, 0xFFFFFFFF)]
    print("Item nhanh: " + (", ".join(quick) or "(trống)"))


def cmd_progress(args, save):
    slot = pick_slot(save, args.slot)
    beaten = [n for f, n in BOSS_FLAGS if slot.flag(f)]
    print(f"Boss chính đã hạ ({len(beaten)}/{len(BOSS_FLAGS)}): " + (", ".join(beaten) or "chưa có"))
    for f, n in BOSS_FLAGS:
        print(f"  [{'x' if slot.flag(f) else ' '}] {n}")
    total = lit = 0
    print("\nSculptor's Idol:")
    for area, idols in IDOL_FLAGS:
        marks = []
        unverified = not all(flag_verified(f) for f, _ in idols)
        for f, n in idols:
            on = slot.flag(f)
            total += 1
            lit += bool(on)
            marks.append(("x" if on else " ", f"{idol_vi(f)} ({n})" if idol_vi(f) else n))
        note = "  (map cờ vùng này chưa kiểm bằng save thật)" if unverified else ""
        print(f"  {area} {sum(m == 'x' for m, _ in marks)}/{len(marks)}{note}")
        for m, n in marks:
            print(f"    [{m}] {n}")
    print(f"\nTổng: {lit}/{total} tượng")


def cmd_items(args, save):
    slot = pick_slot(save, args.slot)
    groups = (("Đang mang", slot.held()), ("Key item", slot.keys()), ("Rương ở Sculptor's Idol", slot.storage()))
    cat_name = {CAT_WEAPON: "tool/skill", CAT_ARMOR: "memory", CAT_GOODS: "goods"}
    for title, entries in groups:
        print(f"\n== {title} ({len(entries)})")
        for e in sorted(entries, key=lambda e: (e.cat, e.item_id)):
            if e.cat == CAT_ARMOR and not args.all:
                continue
            print(f"  {cat_name.get(e.cat, '?'):10} {e.item_id:>7}  x{e.qty:<4} {show_name(e.cat, e.item_id)}")


def cmd_addable(args, save):
    for i, (where, cap) in ADDABLE.items():
        tag = " (phần thưởng khám phá, hỏi trước khi thêm)" if i in PROGRESSION_ITEMS else ""
        print(f"  {i:>6}  {where:4}  tối đa {cap or 'max emblem'}  {item_name(CAT_GOODS, i)}{tag}")


def cmd_set_sen(args, save, add=False):
    slot = pick_slot(save, args.slot)
    old = slot.u32(PI_SEN)
    new = old + args.value if add else args.value
    if not 0 <= new <= MAX_SEN:
        die(f"sen must end up in 0..{MAX_SEN}")
    slot.put_u32(PI_SEN, new)
    if new > slot.u64(PI_SEN_TOTAL):
        struct.pack_into("<Q", slot.body, PI_SEN_TOTAL, new)
    write_save(args, save, slot, [f"sen {old} -> {new}"])


def cmd_skill_points(args, save):
    slot = pick_slot(save, args.slot)
    if not 0 <= args.value <= MAX_SKILL_POINTS:
        die(f"skill points must be 0..{MAX_SKILL_POINTS}")
    e = find_entry(slot, GOODS_SKILL_POINT, "held")
    if e:
        old = e.qty
        if args.value == 0:
            die("set at least 1; spend points in game to reach 0")
        slot.put_u32(e.off + 8, args.value)
    else:
        old = 0
        if args.value:
            slot.new_goods(GOODS_SKILL_POINT, args.value, "held")
    write_save(args, save, slot, [f"skill point {old} -> {args.value}"])


def cmd_set_qty(args, save):
    slot = pick_slot(save, args.slot)
    pool = {e.item_id for e in slot.goods(args.where)}
    item = goods_by_query(args.item, pool)
    if item is None:
        die(f"'{args.item}' is not in the {args.where} list. Use add-item for new items; run `items` to see what you own.")
    e = find_entry(slot, item, args.where)
    if item in (GOODS_SKILL_POINT, GOODS_HEALING_GOURD):
        die(f"{e.name}: use `skill-points` / not editable (charges come from Gourd Seeds)")
    cap = ADDABLE.get(item, (None, MAX_GOODS_QTY))[1] or MAX_GOODS_QTY
    if item == GOODS_SPIRIT_EMBLEM and args.where == "held":
        cap = slot.max_emblems()
    if args.where == "storage":
        cap = 999
    if item not in ADDABLE and e.qty <= 1 and args.value > 1 and not args.force:
        die(f"{e.name} has quantity {e.qty}; it may not stack. Add --force to change it anyway.")
    if not 1 <= args.value <= cap:
        die(f"{e.name}: quantity must be 1..{cap}")
    slot.put_u32(e.off + 8, args.value)
    write_save(args, save, slot, [f"{e.name} ({args.where}) x{e.qty} -> x{args.value}"])


def cmd_add_item(args, save):
    slot = pick_slot(save, args.slot)
    pairs = args.pairs
    if len(pairs) % 2:
        die("give pairs: ITEM QTY [ITEM QTY ...]")
    changes = []
    for query, qty_s in zip(pairs[::2], pairs[1::2]):
        item = goods_by_query(query, ADDABLE)
        if item is None:
            die(f"'{query}' is not in the add-item list; run `addable`")
        if item in PROGRESSION_ITEMS and not args.progression:
            die(f"{item_name(CAT_GOODS, item)} is an exploration reward; add --progression if you really want it")
        qty = int(qty_s)
        where, cap = ADDABLE[item]
        if item == GOODS_SPIRIT_EMBLEM:
            cap = slot.max_emblems()
        e = find_entry(slot, item, where)
        old = e.qty if e else 0
        new = old + qty
        if qty < 1 or new > cap:
            die(f"{item_name(CAT_GOODS, item)}: have {old}, max {cap}; can add at most {cap - old}")
        if e:
            slot.put_u32(e.off + 8, new)
        else:
            slot.new_goods(item, new, where)
        changes.append(f"{item_name(CAT_GOODS, item)} x{old} -> x{new}")
    write_save(args, save, slot, changes)


def checklist_data(slot):
    with open(os.path.join(HERE, "sekiro_checklist.json"), encoding="utf-8") as f:
        ck = json.load(f)
    keys = {e.item_id: e.qty for e in slot.goods("key")}
    held_goods = {e.item_id: e.qty for e in slot.goods("held")}
    weapons = {e.item_id for e in slot.held() if e.cat == CAT_WEAPON}
    necklaces = sum(1 for i in range(4100, 4110) if i in keys)
    gourd = held_goods.get(GOODS_HEALING_GOURD, 0)
    out = {
        "beads_have": keys.get(4000, 0) + 4 * necklaces, "beads_loose": keys.get(4000, 0), "necklaces": necklaces,
        "seeds_held": keys.get(4400, 0), "gourd_uses": gourd,
        "seeds_used_est": max(gourd - 1, 0),
        "areas": ck["areas"], "prayer_beads": ck["prayer_beads"], "gourd_seeds": ck["gourd_seeds"],
        "prosthetics": [], "texts": [], "memories": [], "idols": [],
        "vi_names": bool(VI[CAT_GOODS]),
    }
    for p in ck["prosthetics"]:
        out["prosthetics"].append(dict(p, en=item_name(CAT_WEAPON, p["weapon"]), vi=vi_name(CAT_WEAPON, p["weapon"]),
                                       have=p["weapon"] in weapons))
    for t in ck["texts"]:
        out["texts"].append(dict(t, en=item_name(CAT_GOODS, t["goods"]), vi=vi_name(CAT_GOODS, t["goods"]),
                                 have=t["goods"] in keys))
    for m in ck["memories"]:
        vi = vi_name(CAT_GOODS, m["goods"]) if m["goods"] else None
        if vi and " - " in vi:
            vi = vi.split(" - ", 1)[1]
        out["memories"].append(dict(m, vi=vi, beaten=bool(slot.flag(m["flag"])),
                                    memory_unused=bool(m["goods"] and m["goods"] in keys)))
    for area, idols in IDOL_FLAGS:
        for f, n in idols:
            out["idols"].append({"area": area, "en": n, "vi": idol_vi(f), "lit": bool(slot.flag(f)),
                                 "verified": flag_verified(f)})
    out["names"] = {"bead": vi_name(CAT_GOODS, 4000), "seed": vi_name(CAT_GOODS, 4400)}
    return out


def cmd_checklist(args, save):
    slot = pick_slot(save, args.slot)
    data = checklist_data(slot)
    if args.page:
        import re
        with open(args.page, encoding="utf-8") as f:
            html = f.read()
        blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
        new, n = re.subn(r'(<script id="data" type="application/json">).*?(</script>)',
                         lambda m: m.group(1) + blob + m.group(2), html, count=1, flags=re.S)
        if n != 1:
            die(f"no <script id=\"data\"> block in {args.page}")
        with open(args.page, "w", encoding="utf-8") as f:
            f.write(new)
        print(f"updated {args.page}")
        return
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print(f"wrote {args.json}")
        return
    print(f"Prayer Bead: {data['beads_have']}/40 (rời {data['beads_loose']}, chuỗi {data['necklaces']})")
    print(f"Gourd Seed: đang giữ {data['seeds_held']}, Healing Gourd {data['gourd_uses']} lần uống "
          f"(~{data['seeds_used_est']} hạt đã nộp Emma)/9")
    print("Prosthetic: " + ", ".join(f"[{'x' if p['have'] else ' '}] {p['vi'] or p['en']}" for p in data["prosthetics"]))
    print("Truyền thư: " + ", ".join(f"[{'x' if t['have'] else ' '}] {t['vi'] or t['en']}" for t in data["texts"]))
    print("Boss: " + ", ".join(f"[{'x' if m['beaten'] else ' '}] {m['vi'] or m['en']}" for m in data["memories"]))


def cmd_restore(args, save_path):
    if game_running():
        die("sekiro.exe is running; quit first.")
    Save(args.backup)  # validates the backup before copying it
    if not args.yes and input(f"Copy {args.backup} over {save_path}? [y/N] ").strip().lower() != "y":
        print("cancelled")
        return
    dst = backup(save_path, args.backup_dir)
    shutil.copy2(args.backup, save_path)
    print(f"restored. The save it replaced is at {dst}")


def main():
    ap = argparse.ArgumentParser(description="Sekiro S0000.sl2 tool (PC, offline)")
    ap.add_argument("--save", help="path to S0000.sl2 (or SEKIRO_SAVE; default: search /mnt/c/Users)")
    ap.add_argument("--slot", type=int, help="character slot 0-9 (default: the only used slot)")
    ap.add_argument("--backup-dir", default=os.environ.get("SEKIRO_BACKUP_DIR", DEFAULT_BACKUP_DIR))
    ap.add_argument("-y", "--yes", action="store_true", help="skip the yes prompt")
    ap.add_argument("-n", "--dry-run", action="store_true", help="show the change, write nothing")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("info", help="stats, sen, XP, equipped tools")
    sub.add_parser("progress", help="bosses beaten and idols lit")
    p = sub.add_parser("items", help="held items, key items, storage")
    p.add_argument("--all", action="store_true", help="also list the memory/appearance entries")
    sub.add_parser("addable", help="items add-item can create")
    p = sub.add_parser("checklist", help="beads, seeds, prosthetics, texts, bosses, idols vs where to find them")
    p.add_argument("--json", help="write the checklist data as JSON")
    p.add_argument("--page", help="refresh the data block of docs/sekiro-checklist.html in place")
    p = sub.add_parser("set-sen", help="set carried sen")
    p.add_argument("value", type=int)
    p = sub.add_parser("add-sen", help="add to carried sen")
    p.add_argument("value", type=int)
    p = sub.add_parser("skill-points", help="set unspent skill points")
    p.add_argument("value", type=int)
    p = sub.add_parser("set-qty", help="set quantity of an item you own (name or id)")
    p.add_argument("item")
    p.add_argument("value", type=int)
    p.add_argument("--where", choices=("held", "key", "storage"), default="held")
    p.add_argument("--force", action="store_true", help="allow raising an item you hold only 1 of")
    p = sub.add_parser("add-item", help="add items: ITEM QTY [ITEM QTY ...]")
    p.add_argument("pairs", nargs="+")
    p.add_argument("--progression", action="store_true", help="allow Prayer Bead / Gourd Seed")
    p = sub.add_parser("restore", help="copy a backup back over the save")
    p.add_argument("backup")
    args = ap.parse_args()

    path = find_save(args.save)
    if args.cmd == "restore":
        return cmd_restore(args, path)
    save = Save(path)
    cmds = {
        "info": cmd_info, "progress": cmd_progress, "checklist": cmd_checklist, "items": cmd_items, "addable": cmd_addable,
        "set-sen": cmd_set_sen, "add-sen": lambda a, s: cmd_set_sen(a, s, add=True),
        "skill-points": cmd_skill_points, "set-qty": cmd_set_qty, "add-item": cmd_add_item,
    }
    cmds[args.cmd](args, save)


if __name__ == "__main__":
    main()
