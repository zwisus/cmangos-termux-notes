# -*- coding: utf-8 -*-
r"""
mpq.py —— 极简 MPQ 读写库（纯 Python 标准库，无需安装任何东西）

只覆盖 WoW 1.12 客户端实际用得到的部分：
  写入：MPQ v1（header format 1），zlib 压缩，不加密文件体
  读取：MPQ v1，zlib 解压，支持单块 / 分块，不加密文件体

用法：
    from mpq import build_mpq, MPQArchive
    build_mpq(r"D:\x\patch-3.MPQ", [("DBFilesClient\\Spell.dbc", b"...")])
    a = MPQArchive(r"D:\x\Data\dbc.MPQ"); data = a.read_file("DBFilesClient\\Spell.dbc")
"""

import os
import struct
import zlib

MPQ_MAGIC = b"MPQ\x1a"

FLAG_IMPLODE = 0x00000100
FLAG_COMPRESS = 0x00000200
FLAG_ENCRYPTED = 0x00010000
FLAG_SINGLE_UNIT = 0x01000000
FLAG_EXISTS = 0x80000000

HASH_TABLE_OFFSET = 0
HASH_NAME_A = 1
HASH_NAME_B = 2
HASH_FILE_KEY = 3

_COMPRESSION_ZLIB = 0x02


def _make_crypt_table():
    """Blizzard 加密表（0x500 项），用标准算法现场生成，避免硬编码一大坨常量。"""
    table = [0] * 0x500
    seed = 0x00100001
    for i1 in range(0x100):
        i2 = i1
        for _ in range(5):
            seed = (seed * 125 + 3) % 0x2AAAAB
            t1 = (seed & 0xFFFF) << 0x10
            seed = (seed * 125 + 3) % 0x2AAAAB
            t2 = seed & 0xFFFF
            table[i2] = t1 | t2
            i2 += 0x100
    return table


CRYPT = _make_crypt_table()


def normalize(name):
    """MPQ 内路径统一用反斜杠、全大写做哈希。"""
    return name.replace("/", "\\").upper()


def hash_string(name, hash_type):
    seed1 = 0x7FED7FED
    seed2 = 0xEEEEEEEE
    for ch in normalize(name).encode("latin-1", "replace"):
        seed1 = (CRYPT[(hash_type << 8) + ch] ^ ((seed1 + seed2) & 0xFFFFFFFF)) & 0xFFFFFFFF
        seed2 = (ch + seed1 + seed2 + (seed2 << 5) + 3) & 0xFFFFFFFF
    return seed1


def _crypt_block(data, key, encrypt=False):
    """Storm 的加密 / 解密。两者互为镜像：种子推进一律用"明文"，
    所以加密时用输入值，解密时用输出值。"""
    n = len(data) // 4
    if n == 0:
        return data
    words = list(struct.unpack("<%dI" % n, data[: n * 4]))
    seed1 = key & 0xFFFFFFFF
    seed2 = 0xEEEEEEEE
    for i in range(n):
        seed2 = (seed2 + CRYPT[0x400 + (seed1 & 0xFF)]) & 0xFFFFFFFF
        raw = words[i]
        value = (raw ^ (seed1 + seed2)) & 0xFFFFFFFF
        words[i] = value
        seed1 = ((((~seed1) << 0x15) + 0x11111111) & 0xFFFFFFFF) | (seed1 >> 0x0B)
        seed1 &= 0xFFFFFFFF
        seed2 = ((raw if encrypt else value) + seed2 + (seed2 << 5) + 3) & 0xFFFFFFFF
    return struct.pack("<%dI" % n, *words)


def _hash_table_size(file_count):
    size = 16
    while size < file_count * 4:
        size *= 2
    return min(size, 0x10000)


def build_mpq(out_path, files, compress=True, sector_shift=3, fmtver=0):
    """把 [(归档内路径, 字节 或 磁盘路径)] 写成 MPQ。返回 (文件数, 归档字节数)。

    归档内路径用反斜杠，例如 "DBFilesClient\\Spell.dbc"。
    """
    prepared = []
    for name, data in files:
        if not isinstance(data, (bytes, bytearray)):
            with open(data, "rb") as fp:
                data = fp.read()
        prepared.append((name.replace("/", "\\"), bytes(data)))
    if not prepared:
        raise ValueError("没有要打包的文件")

    sector = 512 << sector_shift
    blocks = []          # (pos, compressed_size, size, flags)
    payloads = []        # (pos, bytes)
    pos = 32             # 头部 32 字节

    for _, data in prepared:
        if pos % sector:
            pos += sector - (pos % sector)
        payload = data
        # 一律标记为 single unit：这样无论是否压缩都不需要扇区偏移表，Storm 和第三方库都能正确读
        flags = FLAG_EXISTS | FLAG_SINGLE_UNIT
        if compress and len(data) > 64:
            comp = zlib.compress(data, 6)
            if len(comp) + 1 < len(data):
                payload = bytes([_COMPRESSION_ZLIB]) + comp
                flags |= FLAG_COMPRESS
        blocks.append((pos, len(payload), len(data), flags))
        payloads.append((pos, payload))
        pos += len(payload)

    block_table_pos = pos
    block_table = b"".join(struct.pack("<IIII", p, c, s, f) for p, c, s, f in blocks)
    pos += len(block_table)

    hash_table_size = _hash_table_size(len(prepared))
    hash_table_pos = pos
    slots = [(0xFFFFFFFF, 0xFFFFFFFF, 0xFFFF, 0xFFFF, 0xFFFFFFFF)] * hash_table_size
    for index, (name, _) in enumerate(prepared):
        name_a = hash_string(name, HASH_NAME_A)
        name_b = hash_string(name, HASH_NAME_B)
        start = hash_string(name, HASH_TABLE_OFFSET) & (hash_table_size - 1)
        for probe in range(hash_table_size):
            slot = (start + probe) & (hash_table_size - 1)
            if slots[slot][4] == 0xFFFFFFFF:
                slots[slot] = (name_a, name_b, 0, 0, index)
                break
        else:
            raise RuntimeError("哈希表已满，文件太多：%s" % name)

    hash_table = b"".join(struct.pack("<IIHHI", *slot) for slot in slots)
    hash_table = _crypt_block(hash_table, hash_string("(hash table)", HASH_FILE_KEY), encrypt=True)
    block_table = _crypt_block(block_table, hash_string("(block table)", HASH_FILE_KEY), encrypt=True)

    archive_size = hash_table_pos + len(hash_table)
    header = struct.pack(
        "<4sIIHHIIII",
        MPQ_MAGIC, 32, archive_size, fmtver, sector_shift,
        hash_table_pos, block_table_pos, hash_table_size, len(prepared),
    )

    buf = bytearray(archive_size)
    buf[0:32] = header
    for p, payload in payloads:
        buf[p:p + len(payload)] = payload
    buf[block_table_pos:block_table_pos + len(block_table)] = block_table
    buf[hash_table_pos:hash_table_pos + len(hash_table)] = hash_table

    tmp = str(out_path) + ".tmp"
    with open(tmp, "wb") as fp:
        fp.write(buf)
    os.replace(tmp, out_path)
    return len(prepared), archive_size


class MPQArchive(object):
    """只读 MPQ（够用来从客户端现有 MPQ 里解文件）。"""

    def __init__(self, path):
        self.path = str(path)
        self._fp = open(self.path, "rb")
        head = self._fp.read(32)
        if head[:4] != MPQ_MAGIC:
            raise ValueError("不是 MPQ 文件：%s" % path)
        (_, header_size, archive_size, fmtver, sector_shift,
         ht_pos, bt_pos, ht_count, bt_count) = struct.unpack("<4sIIHHIIII", head)
        self.fmtver = fmtver
        self.sector_size = 512 << sector_shift
        self._ht = self._read_table(ht_pos, ht_count * 16, "(hash table)")
        self._bt = self._read_table(bt_pos, bt_count * 16, "(block table)")
        self.block_count = bt_count
        self.hash_count = ht_count

    def _read_table(self, pos, size, key_name):
        self._fp.seek(pos)
        raw = self._fp.read(size)
        return _crypt_block(raw, hash_string(key_name, HASH_FILE_KEY))

    def find_block(self, name):
        name_a = hash_string(name, HASH_NAME_A)
        name_b = hash_string(name, HASH_NAME_B)
        start = hash_string(name, HASH_TABLE_OFFSET) & (self.hash_count - 1)
        for probe in range(self.hash_count):
            slot = (start + probe) & (self.hash_count - 1)
            ha, hb, _locale, _plat, block = struct.unpack_from("<IIHHI", self._ht, slot * 16)
            if block == 0xFFFFFFFF:
                return None
            if ha == name_a and hb == name_b:
                return block
        return None

    def has_file(self, name):
        return self.find_block(name) is not None

    def read_file(self, name):
        block = self.find_block(name)
        if block is None:
            raise KeyError(name)
        pos, csize, usize, flags = struct.unpack_from("<IIII", self._bt, block * 16)
        if flags & FLAG_ENCRYPTED:
            raise NotImplementedError("加密文件暂不支持：%s" % name)
        self._fp.seek(pos)
        data = self._fp.read(csize)
        if not flags & FLAG_COMPRESS:
            return data[:usize]
        if flags & FLAG_SINGLE_UNIT:
            return self._decompress_sector(data[0], data[1:])
        count = (usize + self.sector_size - 1) // self.sector_size
        offsets = struct.unpack_from("<%dI" % (count + 1), data, 0)
        out = bytearray()
        for i in range(count):
            chunk = data[offsets[i]:offsets[i + 1]]
            out += self._decompress_sector(chunk[0], chunk[1:])
        return bytes(out[:usize])

    @staticmethod
    def _decompress_sector(mask, payload):
        if mask == 0:
            return payload
        if mask & _COMPRESSION_ZLIB:
            return zlib.decompress(payload)
        raise NotImplementedError("不支持的压缩方式 mask=0x%02X" % mask)

    def read_listfile(self):
        for name in ("(listfile)", "(LISTFILE)"):
            try:
                return self.read_file(name).decode("latin-1").splitlines()
            except Exception:
                continue
        return []

    def close(self):
        self._fp.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
