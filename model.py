"""Leitura e edição do save ASAV/JSAV do Projeto Américas (perfil LARP / Xbox)."""
from __future__ import annotations

import csv
import json
import os
import shutil
import struct
import sys
import time
from dataclasses import dataclass

import codec

HERE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
NAMES = os.path.join(HERE, "names")
CONFIG_DIR = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "AmericasSaveEditor")
CONFIG_PATH = os.path.join(CONFIG_DIR, "config.json")
PROFILE_MARKER = "7952987A"

CASH_ITEM = 0x7C407083
INVENTORY = "$0xd3f59a5e"
INVENTORIES = "$0x789bdd41"
INV_ID = "$0x3e226822"
ITEM_BAG = "$0xfc8f2620"
ITEM_IDS = "$0xbe8e255c"
SLOT_IDS = "$0x12ae4287"
QTYS = "$0xe3fead7a"
PED = "$0xe528fe31"
SIMPLE = "$0x765fb4e3"
CHARACTER = "$0x22a87829"
STATS = "$0x0635cbd9"
BANK = "$0x6296c122"

# menor faixa de slot que comporta o valor (nome do slot no jogo)
CASH_SLOTS = (
    (5_000, 0x937A1270),
    (20_000, 0xF8248DC6),
    (95_000, 0x788D0627),
    (400_000, 0xA4373F43),
    (500_000, 0x8D339A67),
    (1_000_000, 0x3AFC3978),
)

STAT_GROUPS = (
    ("$0x085ee24c", "Inteiro"),
    ("$0x0d49085d", "Decimal"),
    ("$0x77096582", "Sim/não"),
    ("$0x456ae73c", "Byte"),
    ("$0xa17a2c2b", "UInt16"),
    ("$0x40ee3695", "UInt32"),
    ("$0x97232209", "UInt64"),
    ("$0x35e4daa8", "Int64"),
)
BASE_IDS = "$0x92f37a48"
QUAL_IDS = "$0x4d20ff5b"
SCOPE_IDS = "$0x46be9d78"
VALUES = "$0x450ce2f0"
UNIQUE_BASE = "$0x50983a95"
UNIQUE_QUAL = "$0x592f1d24"
UNIQUE_SCOPE = "$0xe93457ea"

CLOCK = {
    "hora": "$0xc8893d05",
    "minuto": "$0xfb8c5018",
    "segundo": "$0xae65d6cb",
    "dia": "$0xdbcb068b",
    "mês": "$0xbb64a995",
    "ano": "$0x9ebbbabf",
}
HEALTH = "$0x0834e1d0"
MAX_HEALTH = "$0x4802abf7"
POSITION = "$0x0c928991"
MONEY_CHEATED = "$0xa3808255"
ATTR_SET = "$0xdad204f6"
ATTRS = "$0x749dbb9e"
REL = {
    "relacionamento": "$0xab1347a3",
    "relacionamento Jason": "$0x4dd72bd6",
    "relacionamento Lucia": "$0x3ad16e12",
    "teto do script": "$0x41319109",
    "piso do script": "$0xe32a3fbf",
    "nível": "$0x650b110b",
    "desativado": "$0xa166f47a",
    "travado": "$0x5a51aa09",
}


def u32(n):
    return int(n) & 0xFFFFFFFF


def series(node):
    if isinstance(node, list):
        return node
    if isinstance(node, dict) and isinstance(node.get("$data"), list):
        return node["$data"]
    return None


def load_names():
    names = {}
    if not os.path.isdir(NAMES):
        return names
    for fn in os.listdir(NAMES):
        if not fn.endswith(".tsv"):
            continue
        with open(os.path.join(NAMES, fn), encoding="utf-8") as f:
            for row in csv.DictReader(f, delimiter="\t"):
                if row.get("name") and row.get("hash"):
                    names.setdefault(row["hash"].lower(), row["name"])
    return names


def hash_name(names, value, default=None):
    if isinstance(value, str) and value.startswith("$0x") and len(value) == 11:
        key = value[3:].lower()
    else:
        try:
            key = f"{u32(value):08x}"
        except (TypeError, ValueError):
            return default if default is not None else str(value)
    return names.get(key, default if default is not None else "0x" + key)


def load_config():
    try:
        with open(CONFIG_PATH, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError, TypeError):
        return {}


def save_config(data):
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except OSError:
        pass


def remember_profile(profile):
    cfg = load_config()
    cfg["last_profile"] = profile
    save_config(cfg)


def looks_like_profile(path):
    if not path or not os.path.isdir(path):
        return False
    saves = os.path.join(path, "saves")
    if os.path.isdir(saves):
        return True
    return os.path.isfile(os.path.join(path, "0"))


def profile_activity(path):
    """Maior mtime entre arquivos de save do perfil (para escolher o LARP mais recente)."""
    best = 0.0
    try:
        best = max(best, os.path.getmtime(path))
    except OSError:
        pass
    saves = os.path.join(path, "saves")
    root = saves if os.path.isdir(saves) else path
    try:
        for dirpath, _dirnames, filenames in os.walk(root):
            if "0" not in filenames:
                continue
            blob = os.path.join(dirpath, "0")
            try:
                best = max(best, os.path.getmtime(blob))
            except OSError:
                continue
    except OSError:
        pass
    return best


def resolve_profile(path):
    """Aceita pasta do Larp, data, perfil ou saves e devolve o perfil (…/7952987A)."""
    if not path:
        return None
    path = os.path.abspath(os.path.expanduser(path.strip().strip('"')))
    if not os.path.isdir(path):
        return None

    if looks_like_profile(path):
        return path

    # .../saves -> sobe um nível
    if os.path.basename(path).lower() == "saves" and looks_like_profile(os.path.dirname(path)):
        return os.path.dirname(path)

    # .../data/<perfil>
    marker = os.path.join(path, PROFILE_MARKER)
    if looks_like_profile(marker):
        return marker
    data = os.path.join(path, "data", PROFILE_MARKER)
    if looks_like_profile(data):
        return data
    larp_data = os.path.join(path, "Larp", "data", PROFILE_MARKER)
    if looks_like_profile(larp_data):
        return larp_data

    # .../data com um ou mais perfis
    for candidate in (path, os.path.join(path, "data"), os.path.join(path, "Larp", "data")):
        if not os.path.isdir(candidate):
            continue
        try:
            kids = [
                os.path.join(candidate, name)
                for name in os.listdir(candidate)
                if looks_like_profile(os.path.join(candidate, name))
            ]
        except OSError:
            kids = []
        if kids:
            kids.sort(key=profile_activity, reverse=True)
            return kids[0]

    # Busca rasa por 7952987A / pasta com saves
    for root, dirnames, _filenames in os.walk(path):
        depth = root[len(path):].count(os.sep)
        if depth > 4:
            dirnames[:] = []
            continue
        if os.path.basename(root).upper() == PROFILE_MARKER and looks_like_profile(root):
            return root
        if "saves" in dirnames and looks_like_profile(root):
            return root
    return None


def _search_roots():
    home = os.path.expanduser("~")
    local = os.environ.get("LOCALAPPDATA") or os.path.join(home, "AppData", "Local")
    roaming = os.environ.get("APPDATA") or os.path.join(home, "AppData", "Roaming")
    roots = [
        os.path.join(local, "Larp"),
        os.path.join(roaming, "Larp"),
        os.path.join(local, "Packages"),
        os.path.join(home, "Downloads"),
        os.path.join(home, "Desktop"),
        os.path.join(home, "Documents"),
        os.path.join(home, "Games"),
        r"C:\Games",
        r"C:\Program Files",
        r"C:\Program Files (x86)",
    ]
    # pastas *larp* já conhecidas no Downloads/Desktop
    for base in (os.path.join(home, "Downloads"), os.path.join(home, "Desktop"), os.path.join(home, "Documents")):
        if not os.path.isdir(base):
            continue
        try:
            for name in os.listdir(base):
                if "larp" in name.lower():
                    roots.append(os.path.join(base, name))
        except OSError:
            pass
    # dedupe preservando ordem
    seen = set()
    out = []
    for root in roots:
        key = os.path.normcase(os.path.abspath(root)) if os.path.isdir(root) else None
        if key and key not in seen:
            seen.add(key)
            out.append(root)
    return out


def discover_profiles(extra=None):
    """Encontra perfis LARP no PC, do mais recente para o mais antigo."""
    found = {}
    seeds = list(extra or [])
    cfg = load_config()
    if cfg.get("last_profile"):
        seeds.insert(0, cfg["last_profile"])
    seeds.extend(_search_roots())

    for seed in seeds:
        if not seed or not os.path.isdir(seed):
            continue
        resolved = resolve_profile(seed)
        if resolved:
            found[os.path.normcase(resolved)] = resolved
            continue
        # varredura limitada em pastas grandes
        try:
            for name in os.listdir(seed):
                child = os.path.join(seed, name)
                if not os.path.isdir(child):
                    continue
                low = name.lower()
                if "larp" in low or name.upper() == PROFILE_MARKER or low == "data":
                    resolved = resolve_profile(child)
                    if resolved:
                        found[os.path.normcase(resolved)] = resolved
        except OSError:
            continue

    profiles = list(found.values())
    profiles.sort(key=profile_activity, reverse=True)
    return profiles


def discover_best_profile():
    profiles = discover_profiles()
    return profiles[0] if profiles else None


def find_saves(profile):
    """Pastas SARC* de história dentro do perfil LARP (…/7952987A)."""
    found = []
    saves = os.path.join(profile, "saves")
    if not os.path.isdir(saves):
        if os.path.isfile(os.path.join(profile, "0")):
            saves = profile
        else:
            return found
    for dirpath, dirnames, filenames in os.walk(saves):
        if "0" in filenames and os.path.basename(dirpath).startswith("v"):
            blob = os.path.join(dirpath, "0")
            try:
                with open(blob, "rb") as f:
                    magic = f.read(4)
                if magic != b"ASAV":
                    continue
            except OSError:
                continue
            try:
                hdr = codec.parse_header(open(blob, "rb").read())
            except Exception:
                continue
            if hdr.get("kind") != 1:
                continue
            parent = os.path.basename(os.path.dirname(dirpath))
            slot = parent.split("~")[0]
            try:
                mtime = os.path.getmtime(blob)
            except OSError:
                mtime = 0
            found.append({
                "path": blob,
                "slot": slot,
                "folder": dirpath,
                "header": hdr,
                "mtime": mtime,
                "timestamp": hdr.get("timestamp") or 0,
            })
    found.sort(key=lambda s: (s.get("timestamp") or 0, s.get("mtime") or 0), reverse=True)
    return found


def newest_save_index(saves):
    if not saves:
        return None
    return 0


class DupDict(dict):
    """dict que preserva chaves JSON duplicadas (o ASAV/LARP usa isso).

    `json.loads` normal descarta a 1ª ocorrência de uma chave repetida; isso
    encolhe o body ~500B+ e o LARP some com o save da lista.
    """

    __slots__ = ("_pairs",)

    def __init__(self, pairs=()):
        dict.__init__(self)
        object.__setattr__(self, "_pairs", [])
        for key, val in pairs:
            self._pairs.append([key, val])
            dict.__setitem__(self, key, val)

    def __setitem__(self, key, value):
        dict.__setitem__(self, key, value)
        last = None
        for pair in self._pairs:
            if pair[0] == key:
                last = pair
        if last is not None:
            last[1] = value
        else:
            self._pairs.append([key, value])

    def __delitem__(self, key):
        dict.__delitem__(self, key)
        object.__setattr__(self, "_pairs", [p for p in self._pairs if p[0] != key])

    def clear(self):
        dict.clear(self)
        self._pairs.clear()

    def pop(self, key, *args):
        if key in self:
            val = dict.pop(self, key)
            object.__setattr__(self, "_pairs", [p for p in self._pairs if p[0] != key])
            return val
        return dict.pop(self, key, *args)

    def setdefault(self, key, default=None):
        if key not in self:
            self[key] = default
        return self[key]

    def update(self, other=(), **kwargs):
        if isinstance(other, dict):
            items = other.items()
        else:
            items = other
        for key, val in items:
            self[key] = val
        for key, val in kwargs.items():
            self[key] = val


def load_larp_json(body):
    """Carrega o JSON do save preservando chaves duplicadas."""
    if isinstance(body, (bytes, bytearray)):
        body = body.decode("utf-8")
    return json.loads(body, object_pairs_hook=DupDict)


def _blocks(doc):
    out = {}
    for group in ("CodeSaveBlocks", "ScriptSaveBlocks"):
        for blk in doc.get(group, []):
            if not isinstance(blk, dict) or not blk:
                continue
            outer = next(iter(blk.values()))
            if isinstance(outer, dict) and outer:
                key, content = next(iter(outer.items()))
                out[key] = content
    return out


def _store_like(value, sample):
    value &= 0xFFFFFFFF
    if isinstance(sample, int) and sample < 0 and value >= 0x80000000:
        return value - 0x100000000
    return value


def _dump_larp_value(obj):
    """Serializa um valor no estilo do JSON do LARP (floats com 6 casas)."""
    if isinstance(obj, DupDict):
        parts = []
        for key, val in obj._pairs:
            parts.append(json.dumps(str(key), ensure_ascii=False) + ":" + _dump_larp_value(val))
        return "{" + ",".join(parts) + "}"
    if isinstance(obj, dict):
        parts = []
        for key, val in obj.items():
            parts.append(json.dumps(str(key), ensure_ascii=False) + ":" + _dump_larp_value(val))
        return "{" + ",".join(parts) + "}"
    if isinstance(obj, list):
        return "[" + ",".join(_dump_larp_value(v) for v in obj) + "]"
    if isinstance(obj, bool):
        return "true" if obj else "false"
    if obj is None:
        return "null"
    if isinstance(obj, float):
        # o jogo grava SEMPRE 6 casas: 0.000000, 100.000000, 930.047974
        return format(obj, ".6f")
    if isinstance(obj, int):
        return str(obj)
    if isinstance(obj, str):
        return json.dumps(obj, ensure_ascii=False)
    raise TypeError(f"tipo JSON não suportado: {type(obj)!r}")


def dump_larp_json(doc):
    """JSON no estilo ASAV/LARP: floats .6f, blocos compactos, arrays com CRLF.

    Sem isso o Python emite `0.0` no lugar de `0.000000`, o arquivo encolhe
    ~16KB e o LARP some com o save da lista. DupDict preserva chaves repetidas.
    """
    code = doc.get("CodeSaveBlocks") or []
    script = doc.get("ScriptSaveBlocks") or []
    code_s = ",\r\n".join(_dump_larp_value(x) for x in code)
    script_s = ",\r\n".join(_dump_larp_value(x) for x in script)
    text = (
        '{"CodeSaveBlocks":[\r\n'
        + code_s
        + '],\r\n"ScriptSaveBlocks":[\r\n'
        + script_s
        + "]\r\n}"
    )
    return text.encode("utf-8")


@dataclass
class CashWallet:
    inventory_id: int
    label: str
    quantities: list
    index: int
    slots: list
    slot_name: str

    @property
    def amount(self):
        return int(self.quantities[self.index])


@dataclass
class ItemRow:
    inventory_id: int
    label: str
    name: str
    slot: str
    quantities: list
    index: int

    @property
    def amount(self):
        return self.quantities[self.index]


@dataclass
class StatRow:
    group: str
    index: int
    base: str
    qualifier: str
    owner: str
    values: list
    kind: str

    @property
    def value(self):
        return self.values[self.index]


class SaveFile:
    def __init__(self, path, names=None):
        self.path = path
        self.names = names if names is not None else load_names()
        self.original = open(path, "rb").read()
        _jsav, body, rep = codec.decrypt_save(self.original, log=lambda m: None)
        if not rep.get("ok"):
            raise ValueError("O save não passou na verificação (checksum, cifra ou JSON).")
        self.header = rep["header"]
        self.doc = load_larp_json(body)
        self.blocks = _blocks(self.doc)
        self.title = self.header["title"]

    def block(self, key):
        return self.blocks.get(key)

    def ped(self):
        return self.block(PED) or {}

    def simple(self):
        return self.block(SIMPLE) or {}

    def character(self):
        return self.block(CHARACTER) or {}

    def clock(self):
        simple = self.simple()
        return {label: simple.get(key) for label, key in CLOCK.items()}

    def set_clock(self, label, value):
        key = CLOCK[label]
        self.simple()[key] = int(value)

    def health(self):
        ped = self.ped()
        return ped.get(HEALTH), ped.get(MAX_HEALTH)

    def set_health(self, current, maximum):
        ped = self.ped()
        ped[HEALTH] = float(current)
        ped[MAX_HEALTH] = float(maximum)

    def position(self):
        pos = self.ped().get(POSITION) or {}
        return pos.get("$x"), pos.get("$y"), pos.get("$z")

    def set_position(self, x, y, z):
        pos = self.ped().setdefault(POSITION, {})
        pos["$x"] = float(x)
        pos["$y"] = float(y)
        pos["$z"] = float(z)

    def money_cheated(self):
        return self.simple().get(MONEY_CHEATED, 0)

    def set_money_cheated(self, value):
        self.simple()[MONEY_CHEATED] = int(value)

    def relationships(self):
        char = self.character()
        return {label: char.get(key) for label, key in REL.items()}

    def set_relationship(self, label, value):
        key = REL[label]
        current = self.character().get(key)
        if isinstance(current, bool) or label in ("desativado", "travado"):
            self.character()[key] = bool(value)
        else:
            self.character()[key] = int(value)

    def attribute_sets(self):
        """Lista de (rótulo, lista mutável de inteiros)."""
        out = []
        for i, entry in enumerate(self.character().get(ATTR_SET) or []):
            data = series((entry or {}).get(ATTRS))
            if data is None:
                continue
            raw_name = series((entry or {}).get("$0xacec22be"))
            # Name is {"$data": "0x........"} on this build
            name_node = None
            for k, v in (entry or {}).items():
                if isinstance(v, dict) and isinstance(v.get("$data"), str) and str(v.get("$data")).startswith("0x"):
                    name_node = v["$data"]
                    break
            label = hash_name(self.names, name_node, f"Personagem {i + 1}") if name_node else f"Personagem {i + 1}"
            if label.startswith("0x"):
                label = f"Personagem {i + 1}"
            out.append((label, data))
        return out

    def wallets(self):
        found = []
        invs = (self.block(INVENTORY) or {}).get(INVENTORIES) or []
        for n, inv in enumerate(invs):
            bag = inv.get(ITEM_BAG) or {}
            items = series(bag.get(ITEM_IDS)) or []
            slots = series(bag.get(SLOT_IDS)) or []
            qtys = series(bag.get(QTYS)) or []
            inv_id = inv.get(INV_ID, n)
            for i, item in enumerate(items):
                if i >= len(qtys) or u32(item) != CASH_ITEM:
                    continue
                slot_name = hash_name(self.names, slots[i] if i < len(slots) else 0)
                found.append(CashWallet(
                    inventory_id=inv_id,
                    label=f"Carteira {len(found) + 1}  (inventário {inv_id})",
                    quantities=qtys,
                    index=i,
                    slots=slots,
                    slot_name=slot_name,
                ))
        return found

    def set_wallet(self, wallet: CashWallet, amount: int):
        amount = int(amount)
        if amount < 0:
            raise ValueError("O dinheiro não pode ser negativo.")
        if amount > 1_000_000_000:
            raise ValueError("Valor alto demais.")
        wallet.quantities[wallet.index] = amount
        if wallet.slots and wallet.index < len(wallet.slots):
            slot = CASH_SLOTS[-1][1]
            for cap, ident in CASH_SLOTS:
                if amount <= cap:
                    slot = ident
                    break
            wallet.slots[wallet.index] = _store_like(slot, wallet.slots[wallet.index])

    def item_rows(self, interesting_only=True):
        rows = []
        invs = (self.block(INVENTORY) or {}).get(INVENTORIES) or []
        for n, inv in enumerate(invs):
            bag = inv.get(ITEM_BAG) or {}
            items = series(bag.get(ITEM_IDS)) or []
            slots = series(bag.get(SLOT_IDS)) or []
            qtys = series(bag.get(QTYS)) or []
            if not items:
                continue
            inv_id = inv.get(INV_ID, n)
            label = f"Inventário {inv_id}"
            for i, item in enumerate(items):
                if i >= len(qtys):
                    break
                name = hash_name(self.names, item)
                slot = hash_name(self.names, slots[i] if i < len(slots) else 0)
                qty = qtys[i]
                if interesting_only:
                    named = not str(name).startswith("0x")
                    if qty == 1 and not named:
                        continue
                    if qty == 1 and named and not (
                        name.startswith("currency") or name.startswith("ammo")
                        or name.startswith("weapon") or name.startswith("consumable")
                        or "cash" in name
                    ):
                        continue
                rows.append(ItemRow(inv_id, label, name, slot, qtys, i))
        return rows

    def _unique(self, key):
        node = (self.block(STATS) or {}).get(key)
        data = series(node) or []
        return data

    def iter_stats(self, group_key=None):
        stats = self.block(STATS) or {}
        bases = self._unique(UNIQUE_BASE)
        quals = self._unique(UNIQUE_QUAL)
        scopes = self._unique(UNIQUE_SCOPE)

        def lookup(table, index):
            if not isinstance(index, int) or index < 0 or index >= len(table):
                return "?"
            return hash_name(self.names, table[index])

        for key, kind in STAT_GROUPS:
            if group_key and key != group_key:
                continue
            group = stats.get(key) or {}
            b = series(group.get(BASE_IDS)) or []
            q = series(group.get(QUAL_IDS)) or []
            s = series(group.get(SCOPE_IDS)) or []
            v = series(group.get(VALUES))
            if v is None:
                continue
            for i in range(len(v)):
                yield StatRow(
                    group=kind,
                    index=i,
                    base=lookup(bases, b[i] if i < len(b) else -1),
                    qualifier=lookup(quals, q[i] if i < len(q) else -1),
                    owner=lookup(scopes, s[i] if i < len(s) else -1),
                    values=v,
                    kind=kind,
                )

    def search_stats(self, text, limit=400):
        text = (text or "").strip().lower()
        hits = []
        for row in self.iter_stats():
            blob = f"{row.base} {row.qualifier} {row.owner} {row.group}".lower()
            if text and text not in blob:
                continue
            hits.append(row)
            if len(hits) >= limit:
                break
        return hits

    def set_stat(self, row: StatRow, text):
        text = str(text).strip()
        current = row.values[row.index]
        if isinstance(current, bool) or row.kind == "Sim/não":
            low = text.lower()
            row.values[row.index] = low in ("1", "true", "sim", "yes", "on")
            return
        if isinstance(current, float) or row.kind == "Decimal":
            row.values[row.index] = float(text.replace(",", "."))
            return
        row.values[row.index] = int(float(text))

    def bank_balances(self):
        """Saldos do extrato BuckMe (podem estar zerados no começo do jogo)."""
        block = self.block(BANK) or {}
        inner = block.get("$0x45a134ec") or block
        out = []

        def walk(node, path):
            if isinstance(node, dict):
                if "Balance" in "".join(hash_name(self.names, k, "") for k in node):
                    pass
                for k, v in node.items():
                    label = hash_name(self.names, k, "")
                    if label == "Balance" and isinstance(v, (int, float)) and not isinstance(v, bool):
                        out.append((path + [k], v, node))
                    else:
                        walk(v, path + [label or k])
            elif isinstance(node, list):
                for i, v in enumerate(node):
                    walk(v, path + [str(i)])

        walk(inner, [])
        return out

    def body_bytes(self):
        """Serializa no formato do LARP: blocos compactos separados por CRLF.

        O JSON original do save usa `\\r\\n` entre itens de CodeSaveBlocks /
        ScriptSaveBlocks. Compactar tudo (separators only) encolhia ~17KB e o
        LARP sumia com o save da lista.
        """
        return dump_larp_json(self.doc)

    def _clean_title(self, text):
        return (text or "").replace("\x00", "").replace("\\x00", "").strip()

    def _encrypt(self, template_raw, update_title):
        raw = bytearray(template_raw)
        orig = codec.parse_header(template_raw)
        want = self._clean_title(self.title)
        orig_title = self._clean_title(orig.get("title"))
        # Só reescreve o título no header se o usuário mudou de verdade.
        if update_title and want and want != orig_title:
            title = want.encode("utf-16le")
            if len(title) > 0xFE:
                title = title[:0xFE]
            if len(title) % 2:
                title = title[:-1]
            raw[0x28:0x128] = title + b"\x00" * (0x100 - len(title))
            self.title = want
        # timestamp novo (lista do LARP ordena por isso) — sidecar acompanha
        struct.pack_into("<Q", raw, 0x20, int(time.time()) & 0xFFFFFFFFFFFFFFFF)
        out, ok = codec.encrypt_save(self.body_bytes(), bytes(raw), log=lambda m: None)
        if not ok:
            raise RuntimeError("A reconstrução do save não fechou a verificação.")
        # validação extra antes de gravar em disco
        _jsav, _body, rep = codec.decrypt_save(out, log=lambda m: None)
        if not rep.get("ok"):
            raise RuntimeError("A verificação pós-cifra falhou — nada foi gravado.")
        return out

    def build(self):
        return self._encrypt(self.original, update_title=True)

    def inventory_targets(self):
        """Lista inventários onde dá para adicionar item: (inv_id, label, bag dict)."""
        out = []
        invs = (self.block(INVENTORY) or {}).get(INVENTORIES) or []
        for n, inv in enumerate(invs):
            bag = inv.get(ITEM_BAG) or {}
            if series(bag.get(ITEM_IDS)) is None:
                continue
            inv_id = inv.get(INV_ID, n)
            out.append((inv_id, f"Inventário {inv_id}", bag))
        return out

    def add_item(self, item_id, slot_id, quantity=1, inventory_id=None):
        """Adiciona (ou soma) um item no inventário."""
        quantity = int(quantity)
        if quantity < 0:
            raise ValueError("Quantidade não pode ser negativa.")
        targets = self.inventory_targets()
        if not targets:
            raise ValueError("Nenhum inventário disponível neste save.")
        bag = None
        for inv_id, _label, candidate in targets:
            if inventory_id is None or inv_id == inventory_id:
                bag = candidate
                break
        if bag is None:
            bag = targets[0][2]
        items = series(bag.get(ITEM_IDS))
        slots = series(bag.get(SLOT_IDS))
        qtys = series(bag.get(QTYS))
        if items is None or slots is None or qtys is None:
            raise ValueError("Inventário sem listas de itens.")
        item_store = _store_like(int(item_id), items[0] if items else 0)
        slot_store = _store_like(int(slot_id), slots[0] if slots else 0)
        for i, existing in enumerate(items):
            if u32(existing) == u32(item_store) and i < len(qtys):
                if i < len(slots) and u32(slots[i]) == u32(slot_store):
                    qtys[i] = int(qtys[i]) + quantity
                    return i, qtys[i]
        items.append(item_store)
        slots.append(slot_store)
        qtys.append(quantity)
        return len(items) - 1, quantity

    def write(self, also_paths=()):
        """Grava este save e, se pedido, copia o mesmo progresso para outros slots.

        Cada arquivo extra mantém o próprio cabeçalho (nome do slot, autosave).
        """
        written = []
        primary = self._encrypt(self.original, update_title=True)
        written.append(_store(self.path, self.original, primary))
        self.original = primary
        for path in also_paths:
            if os.path.abspath(path) == os.path.abspath(self.path):
                continue
            old = open(path, "rb").read()
            blob = self._encrypt(old, update_title=False)
            written.append(_store(path, old, blob))
        return written


# Slots padrão por família de item (hashes de names/slots.tsv)
DEFAULT_SLOTS = {
    "ammo": 0xB0117842,          # slotid_ammo
    "currency": 0xCE548CF5,      # slotid_currency
    "consumable": 0xA1212100,    # slotid_none (fallback seguro)
    "weaponkit": 0xA1212100,
    "weaponspec": 0xA1212100,
    "commodity": 0x5E21B84F,     # slotid_carried_commodity
}


def item_catalog():
    """Catálogo editável a partir de names/items.tsv (+ rótulos estilo GTA6 Database)."""
    path = os.path.join(NAMES, "items.tsv")
    rows = []
    if not os.path.isfile(path):
        return rows
    with open(path, encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            name = (row.get("name") or "").strip()
            h = (row.get("hash") or "").strip().lower()
            if not name or not h:
                continue
            prefix = name.split("_", 1)[0]
            if prefix not in ("ammo", "weaponkit", "weaponspec", "consumable", "currency", "commodity"):
                continue
            label = (row.get("game_label") or "").strip()
            if not label:
                # humaniza nome interno quando o TSV não tem rótulo (ex.: ammo_minigun)
                body = name.split("_", 1)[-1] if "_" in name else name
                label = body.replace("_", " ").title()
            try:
                item_id = int(h, 16)
            except ValueError:
                continue
            slot = DEFAULT_SLOTS.get(prefix, 0xA1212100)
            rows.append({
                "hash": h,
                "id": item_id,
                "name": name,
                "label": label,
                "kind": prefix,
                "slot": slot,
                "source": "GTA6 save names + gta6database.com labels",
            })
    rows.sort(key=lambda r: (r["kind"], r["label"].lower()))
    return rows


def resolve_slot_for_item(item_name, names=None):
    """Melhor slot conhecido para o item (ex.: slotid_weaponkit_pistol_civilian)."""
    names = names if names is not None else load_names()
    # mapa invertido name->hash
    inv = {v: k for k, v in names.items()}
    guesses = []
    if item_name.startswith("weaponkit_"):
        body = item_name[len("weaponkit_"):]
        # remove variant suffix _001 / _character_...
        base = body
        for sep in ("_character_", "_reward_", "_shop_", "_excon_", "_001", "_01", "_02"):
            if sep in base:
                base = base.split(sep)[0]
        guesses.append("slotid_weaponkit_" + base)
        guesses.append("slotid_weaponkit_" + body)
    elif item_name.startswith("ammo_"):
        guesses.append("slotid_ammo")
    elif item_name.startswith("currency_"):
        guesses.append("slotid_currency")
    elif item_name.startswith("commodity_"):
        guesses.append("slotid_carried_commodity")
    for g in guesses:
        if g in inv:
            return int(inv[g], 16)
    prefix = item_name.split("_", 1)[0]
    return DEFAULT_SLOTS.get(prefix, 0xA1212100)


def _set_header_fields(raw, title=None, slot=None, bump_time=True):
    """Atualiza título/slot no cabeçalho ASAV e recalcula o checksum do header."""
    blob = bytearray(raw)
    if len(blob) < codec.HDR_SIZE:
        raise ValueError("ASAV inválido.")
    if title is not None:
        text = (title or "").replace("\x00", "").replace("\\x00", "").strip()
        enc = text.encode("utf-16le")
        if len(enc) > 0xFE:
            enc = enc[:0xFE]
        if len(enc) % 2:
            enc = enc[:-1]
        blob[0x28:0x128] = enc + b"\x00" * (0x100 - len(enc))
    if slot is not None:
        slot_b = (slot or "").encode("ascii", "ignore")[:0x37]
        blob[0x128:0x160] = slot_b + b"\x00" * (0x38 - len(slot_b))
    if bump_time:
        struct.pack_into("<Q", blob, 0x20, int(time.time()) & 0xFFFFFFFFFFFFFFFF)
    struct.pack_into("<I", blob, codec.OFF_CHECKSUM, codec.header_checksum(bytes(blob)))
    return bytes(blob)


def slot_name_from_path(path):
    """Extrai SARC0000 a partir de …/SARC0000~hash/vN/0."""
    folder = os.path.dirname(path)
    parent = os.path.basename(os.path.dirname(folder))
    if "~" in parent:
        return parent.split("~", 1)[0]
    try:
        return codec.parse_header(open(path, "rb").read()).get("slot") or "?"
    except Exception:
        return "?"


def other_story_saves(profile, current_path):
    """Outros saves de história no mesmo perfil (para duplicar)."""
    cur = os.path.abspath(current_path)
    return [s for s in find_saves(profile) if os.path.abspath(s["path"]) != cur]


def duplicate_save(src_path, dest_path, title=None):
    """Duplica o ASAV de src em dest (outro slot), ajustando slot interno + sidecar.

    O sidecar do destino é regenerado com o hash LARP do ASAV novo.
    O save atual do destino vira 0.bak-… automático.
    """
    src_path = os.path.abspath(src_path)
    dest_path = os.path.abspath(dest_path)
    if src_path == dest_path:
        raise ValueError("Origem e destino são o mesmo arquivo.")
    if not os.path.isfile(src_path):
        raise FileNotFoundError("Save de origem não encontrado.")
    raw = open(src_path, "rb").read()
    if raw[:4] != b"ASAV":
        raise ValueError("A origem não é um ASAV válido.")
    src_hdr = codec.parse_header(raw)
    _, _, rep = codec.decrypt_save(raw, log=lambda m: None)
    if not rep.get("ok"):
        raise ValueError("A origem não passou na verificação (checksum/cifra/JSON).")

    if os.path.isfile(dest_path):
        dest_slot = codec.parse_header(open(dest_path, "rb").read()).get("slot") or slot_name_from_path(dest_path)
        old_raw = open(dest_path, "rb").read()
    else:
        dest_slot = slot_name_from_path(dest_path)
        old_raw = None
        os.makedirs(os.path.dirname(dest_path), exist_ok=True)

    if title is None:
        base = (src_hdr.get("title") or "").strip() or "Save"
        if base.lower().startswith("cópia"):
            title = base
        else:
            title = f"Cópia · {base}"

    blob = _set_header_fields(raw, title=title, slot=dest_slot, bump_time=True)
    written = _store(dest_path, old_raw, blob)
    return {
        "path": written,
        "title": title,
        "slot": dest_slot,
        "source_slot": src_hdr.get("slot") or slot_name_from_path(src_path),
        "source_title": src_hdr.get("title") or "(sem nome)",
    }


def export_save_copy(src_path, dest_file, title=None):
    """Exporta uma cópia standalone do ASAV (arquivo solto, sem sidecar)."""
    src_path = os.path.abspath(src_path)
    if not os.path.isfile(src_path):
        raise FileNotFoundError("Save de origem não encontrado.")
    raw = open(src_path, "rb").read()
    if raw[:4] != b"ASAV":
        raise ValueError("A origem não é um ASAV válido.")
    if title is not None:
        slot = codec.parse_header(raw).get("slot") or ""
        raw = _set_header_fields(raw, title=title, slot=slot, bump_time=True)
    dest_file = os.path.abspath(dest_file)
    os.makedirs(os.path.dirname(dest_file) or ".", exist_ok=True)
    with open(dest_file, "wb") as f:
        f.write(raw)
    return dest_file


def _store(path, old_raw, blob):
    folder = os.path.dirname(path)
    os.makedirs(folder, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak_path = None
    if os.path.isfile(path):
        bak_path = path + f".bak-{stamp}"
        shutil.copy2(path, bak_path)
    side = os.path.join(folder, "1")
    side_bak = None
    if os.path.isfile(side):
        side_bak = side + f".bak-{stamp}"
        shutil.copy2(side, side_bak)
    try:
        with open(path, "wb") as f:
            f.write(blob)
        _patch_sidecar(side, old_raw, blob)
        # confirma que o arquivo gravado abre
        written_raw = open(path, "rb").read()
        _jsav, _body, rep = codec.decrypt_save(written_raw, log=lambda m: None)
        if not rep.get("ok"):
            raise RuntimeError("Save gravado inválido.")
        if os.path.isfile(side):
            s = open(side, "rb").read()
            if s != build_sidecar(written_raw):
                raise RuntimeError("Sidecar dessincronizado após gravar (hash LARP).")
    except Exception:
        # rollback automático
        if bak_path and os.path.isfile(bak_path):
            shutil.copy2(bak_path, path)
        if side_bak and os.path.isfile(side_bak):
            shutil.copy2(side_bak, side)
        raise
    return path


def joaat_signed(data: bytes, seed: int = 0) -> int:
    """Jenkins one-at-a-time com bytes com sinal — checksum do LARP/Victory/Mandy."""
    x = seed & 0xFFFFFFFF
    for c in data:
        signed = c - 256 if c >= 128 else c
        x = (x + (signed & 0xFFFFFFFF)) & 0xFFFFFFFF
        x = (x + ((x << 10) & 0xFFFFFFFF)) & 0xFFFFFFFF
        x ^= (x >> 6) & 0xFFFFFFFF
        x &= 0xFFFFFFFF
    x = (x + ((x << 3) & 0xFFFFFFFF)) & 0xFFFFFFFF
    x ^= (x >> 11) & 0xFFFFFFFF
    x = (x + ((x << 15) & 0xFFFFFFFF)) & 0xFFFFFFFF
    return x & 0xFFFFFFFF


def build_sidecar(f0: bytes) -> bytes:
    """Gera o Save Game Header (`1`, 296 bytes) que o LARP exige byte-a-byte.

    Layout (victory-hle / leonida-hle):
      +00 = 6
      +04 = len(f0)
      +08 = joaat_signed(f0)
      +0C = joaat em cascata dos campos do próprio header
      +10 = timestamp do ASAV
      +18 = ASAV[+0x154..+0x158]
      +1C = clear / +20 = decoded
      +24 = título UTF-16LE (cópia direta do ASAV)
    Sem esse hash o LARP marca o slot como incompleto e some com ele da lista.
    """
    if len(f0) < 0x170 or not f0.startswith(b"ASAV"):
        raise ValueError("ASAV inválido para gerar o sidecar.")
    f1 = bytearray(0x128)
    struct.pack_into("<I", f1, 0x00, 6)
    struct.pack_into("<I", f1, 0x04, len(f0) & 0xFFFFFFFF)
    struct.pack_into("<I", f1, 0x08, joaat_signed(f0, 0))
    f1[0x10:0x18] = f0[0x20:0x28]
    f1[0x18:0x1C] = f0[0x154:0x158]
    f1[0x1C:0x20] = f0[0x18:0x1C]
    f1[0x20:0x24] = f0[0x1C:0x20]
    f1[0x24:0x124] = f0[0x28:0x128]
    h = 0
    for a, b in (
        (0x10, 0x18),
        (0x24, 0x124),
        (0x18, 0x1C),
        (0x1C, 0x20),
        (0x20, 0x24),
        (0x08, 0x0C),
    ):
        h = joaat_signed(bytes(f1[a:b]), h)
    struct.pack_into("<I", f1, 0x0C, h)
    return bytes(f1)


def _patch_sidecar(side_path, old_raw, new_raw):
    """Reescreve o Save Game Header (`1`) a partir do ASAV novo."""
    if not side_path or len(new_raw) < 0x170:
        return
    built = build_sidecar(new_raw)
    folder = os.path.dirname(side_path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(side_path, "wb") as f:
        f.write(built)


def describe_save(path):
    raw = open(path, "rb").read()
    hdr = codec.parse_header(raw)
    when = time.strftime("%d/%m/%Y %H:%M", time.localtime(hdr["timestamp"]))
    return hdr["title"] or "(sem nome)", hdr["slot"], when, "ok" if hdr["checksum_ok"] else "checksum"


def _backup_stamp(name):
    """Extrai YYYYMMDD-HHMMSS de nomes tipo 0.bak-20261208-095618."""
    marker = ".bak-"
    if marker not in name:
        return ""
    return name.split(marker, 1)[1]


def list_backups(profile):
    """Lista backups automáticos `0.bak-*` (e variantes) de cada save de história."""
    found = []
    for save in find_saves(profile):
        folder = os.path.dirname(save["path"])
        try:
            names = os.listdir(folder)
        except OSError:
            continue
        for name in names:
            low = name.lower()
            if not (low.startswith("0.bak-") or low.startswith("0.broken")):
                continue
            path = os.path.join(folder, name)
            if not os.path.isfile(path):
                continue
            try:
                raw = open(path, "rb").read()
                if raw[:4] != b"ASAV":
                    continue
                hdr = codec.parse_header(raw)
                mtime = os.path.getmtime(path)
            except Exception:
                continue
            stamp = _backup_stamp(name)
            when = time.strftime("%d/%m/%Y %H:%M:%S", time.localtime(mtime))
            if stamp and len(stamp) >= 15 and stamp[8] == "-":
                try:
                    when = time.strftime(
                        "%d/%m/%Y %H:%M:%S",
                        time.strptime(stamp[:15], "%Y%m%d-%H%M%S"),
                    )
                except ValueError:
                    pass
            found.append({
                "path": path,
                "name": name,
                "slot": save.get("slot") or hdr.get("slot") or "?",
                "title": hdr.get("title") or "(sem nome)",
                "target": save["path"],
                "folder": folder,
                "mtime": mtime,
                "stamp": stamp,
                "when": when,
                "size": len(raw),
                "kind": "broken" if "broken" in low else "bak",
            })
    found.sort(key=lambda b: b["mtime"], reverse=True)
    return found


def restore_backup(bak_path, target_path=None):
    """Restaura um `0.bak-*` para o arquivo `0` e realinha o sidecar `1`."""
    bak_path = os.path.abspath(bak_path)
    if not os.path.isfile(bak_path):
        raise FileNotFoundError("Backup não encontrado.")
    raw = open(bak_path, "rb").read()
    if raw[:4] != b"ASAV":
        raise ValueError("O backup não é um ASAV válido.")
    hdr = codec.parse_header(raw)
    _jsav, _body, rep = codec.decrypt_save(raw, log=lambda m: None)
    if not rep.get("ok"):
        raise ValueError("O backup não passou na verificação (checksum/cifra/JSON).")

    if target_path is None:
        folder = os.path.dirname(bak_path)
        target_path = os.path.join(folder, "0")
    target_path = os.path.abspath(target_path)
    folder = os.path.dirname(target_path)
    side = os.path.join(folder, "1")

    if os.path.isfile(target_path):
        stamp = time.strftime("%Y%m%d-%H%M%S")
        safety = target_path + f".bak-before-restore-{stamp}"
        shutil.copy2(target_path, safety)

    with open(target_path, "wb") as f:
        f.write(raw)
    _patch_sidecar(side, None, raw)
    return {
        "target": target_path,
        "title": hdr.get("title") or "(sem nome)",
        "slot": hdr.get("slot") or "?",
        "sidecar": side if os.path.isfile(side) else None,
    }
