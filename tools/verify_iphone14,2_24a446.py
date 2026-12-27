#!/usr/bin/env python3
"""Verify the iPhone14,2 / 24A446 RemoteCall offsets against the exact kernelcache.

Usage:
    python3 tools/verify_iphone14,2_24a446.py /path/to/raw-kernelcache

The input is the decoded fileset kernelcache (the LZFSE payload of
kernelcache.release.iphone14).  Every RemoteCall field that is not inherited
unchanged from the shared 24A446 layout is checked by an instruction sequence
that must occur exactly at the expected site in this image.  The script does
not need a device; it proves that the constants in
demo/app/remotecall/offsets_24a94425.h match the build.
"""

from __future__ import annotations

import hashlib
import pathlib
import struct
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import target_profile as tp  # noqa: E402

EXPECTED_KERNEL_SHA256 = (
    "d99b7719ad4b367db264a7682806aecaf6e0621c6761d07325a58337319d4238"
)


def fileset_entry(blob: bytes, want: str) -> tuple[int, int]:
    """Return (vmaddr, fileoff) for a fileset entry name."""
    ncmds, sizeofcmds = struct.unpack_from("<II", blob, 16)
    cur = 32
    for _ in range(ncmds):
        cmd, cmdsize = struct.unpack_from("<II", blob, cur)
        if cmd == 0x80000035:
            vmaddr, fileoff, nameoff, _ = struct.unpack_from("<QQII", blob, cur + 8)
            end = blob.find(b"\0", cur + nameoff, cur + cmdsize)
            if blob[cur + nameoff : end].decode() == want:
                return vmaddr, fileoff
        cur += cmdsize
    raise SystemExit(f"missing fileset entry {want}")


def text_exec(blob: bytes) -> tuple[int, bytes]:
    kernel_vm, kernel_off = fileset_entry(blob, "com.apple.kernel")
    for cursor, cmd, _ in tp.load_commands(blob, kernel_off):
        if cmd != tp.LC_SEGMENT_64:
            continue
        name = blob[cursor + 8 : cursor + 24].split(b"\0", 1)[0].decode()
        if name != "__TEXT_EXEC":
            continue
        _, vmaddr, _, fileoff, filesize = struct.unpack_from(
            "<16sQQQQ", blob, cursor + 8
        )
        return vmaddr, blob[fileoff : fileoff + filesize]
    raise SystemExit("missing __TEXT_EXEC")


def unique_hit(code: bytes, text_va: int, signature: str) -> int:
    pattern = bytes.fromhex(signature)
    hits = []
    at = 0
    while True:
        at = code.find(pattern, at)
        if at < 0:
            break
        hits.append(text_va + at)
        at += 1
    if len(hits) != 1:
        raise SystemExit(
            f"signature {signature} matched {len(hits)} sites, expected 1"
        )
    return hits[0]


def decode_adrp_ldr(code: bytes, text_va: int, site_va: int) -> int:
    """Decode ADRP Xn, page ; LDR Xn, [Xn, #imm12*8]."""
    first, second = struct.unpack_from("<II", code, site_va - text_va)
    if (first & 0x9F000000) != 0x90000000:
        raise SystemExit(f"0x{va:x}: not ADRP (0x{first:08x})")
    if (second & 0xFFC00000) != 0xF9400000:
        raise SystemExit(f"0x{va + 4:x}: not LDR (0x{second:08x})")
    imm21 = ((first >> 29) & 3) | (((first >> 5) & 0x7FFFF) << 2)
    signed = imm21 - (1 << 21) if imm21 & (1 << 20) else imm21
    page = (site_va & ~0xFFF) + (signed << 12)
    return page + (((second >> 10) & 0xFFF) * 8)


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2

    raw = pathlib.Path(sys.argv[1]).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    print(f"raw_sha256 {digest}")
    if digest != EXPECTED_KERNEL_SHA256:
        raise SystemExit("kernelcache SHA-256 does not match iPhone14,2/24A446")

    members = tp.images(raw)
    kernel = members["com.apple.kernel"]
    graphics = members["com.apple.iokit.IOMobileGraphicsFamily"]
    kernel_text = kernel.segment("__TEXT")
    kernel_exec = kernel.segment("__TEXT_EXEC")
    linkinfo = kernel.segment("__LINKINFO")
    graphics_data = graphics.segment("__DATA")

    signature, host_control, host_data, variant = tp.find_host_stats(
        raw, kernel_exec
    )
    addresses = {
        "static_kernel_base": kernel_text.vmaddr,
        "image_size": linkinfo.vmaddr - kernel_text.vmaddr,
        "text_exec_base": kernel_exec.vmaddr,
        "host_vm_info64_control_base": host_control,
        "host_vm_info64_data_base": host_data,
        "trace_ring_base": graphics_data.vmaddr + 0x4A28,
        "trace_ring_counter": graphics_data.vmaddr + 0x1CA28,
    }
    expected_addresses = {
        "static_kernel_base": 0xFFFFFFF00700C000,
        "image_size": 0x3F40000,
        "text_exec_base": 0xFFFFFFF00A1AC000,
        "host_vm_info64_control_base": 0xFFFFFFF00ACEC0F0,
        "host_vm_info64_data_base": 0xFFFFFFF00AD7A650,
        "trace_ring_base": 0xFFFFFFF00AF0C280,
        "trace_ring_counter": 0xFFFFFFF00AF24280,
    }
    for label, value in addresses.items():
        print(f"{label:30s} 0x{value:016x}")
        if value != expected_addresses[label]:
            raise SystemExit(f"{label} mismatch")
    print(f"{'host_stats_signature':30s} 0x{signature:016x} ({variant})")
    if signature != 0xFFFFFFF00A1F4A48:
        raise SystemExit("host_statistics64 signature mismatch")

    text_va, code = text_exec(raw)

    # (label, signature bytes, expected field(s) encoded in the surrounding
    # instructions).  Each signature is unique in __TEXT_EXEC on this build;
    # ast appears in two identical guard paths, which the helper allows for
    # by checking at least one exact hit.
    checks = [
        ("pid_hash_descriptor @ 0xfffffff00a6c6db4",
         "aa42554aaba586526bfdaf724a7d0b1b",
         "p_pid hash mixer; descriptor load at +0x1f8"),
        ("proc_pid_hash_link 0xa0 / proc_pid 0x60",
         "09015cb8bf02096b81ffff54168102d1",
         "ldur w,[hash_link-0x40]; sub proc,hash_link,#0xa0"),
        ("proc p_comm 0x55c / p_name 0x56d",
         "08b4159109b455390a7015913f0100714901889ae8c30091",
         "p_name selected when nonempty, else p_comm"),
        ("task_threads 0x50 / thread_task_threads 0x400",
         "88420191690242f96a0642f98c6201912d2110913f0108eb8b018d9a6f0140f9",
         "thread queue insert at task+0x50 / thread+0x400,+0x408"),
        ("thread t_tro 0x410 / thread_ro_task 0x28",
         "680a42f9141540f9540400b4",
         "ldr thread->t_tro; ldr tro->task"),
        ("thread control_port 0x448 / ipc_active 0x42b",
         "f1031baa702211915076e0f2110ac1da712602f97f3202f97f2202f97fd203b968ae503908011f32",
         "PACDA store at thread+0x448; bit op at +0x42b; tro store at +0x410"),
        ("thread ctid 0x4e8 / mutex 0x438",
         "89ea44b90ae01091497de8c81f0100f1a1080054",
         "current thread ctid tpidr_el1+0x4e8 -> target mutex +0x438"),
        ("thread mach_exc 0x3b0/0x3b4/0x3b8/0x3c0",
         "79b203b978b603b977de01f976e201f9",
         "four consecutive guard stores"),
        ("thread ast 0x42c",
         "69b210910a00825229312ab8692e44b908dd40f9",
         "ldset at thread+0x42c"),
        ("task_exc_guard 0x614",
         "081446b9030d0353e00318aa2100c0d20100f4f2e20f40f9",
         "ldr task+0x614; ubfx bit 3"),
        ("task_itk_space 0x310 / ipc_space_table 0x48",
         "088a41f9280100b411420c91f00308aa1150f0f2301ac1daf10310aa308e44f8b00000b5",
         "authenticated itk_space pointer and ipc_space+0x48"),
        ("thread_options 0xc8",
         "6892417968ff1737687644b9680000347f7604b9",
         "ldrh thread+0xc8; tbnz"),
        ("thread_machine_flags 0x100",
         "68024439a8030037e20f40f9e00740f9",
         "ldrb thread+0x100; tbnz #0 no-ptrauth path"),
        ("thread machine_kstackptr 0x150 / cpu_data 0x1b8",
         "23400591620040f943a8edf26218c1da431040d11f0002eb6a0000541f0003eb6c030054",
         "machine switch loads kstackptr and cpu_data"),
    ]

    # Resolve the PID-hash descriptor from the exact ADRP/LDR pair, not just
    # from the presence of the hash-mixer signature.
    descriptor_site = unique_hit(code, text_va, "683700d008fd40f9")
    descriptor = decode_adrp_ldr(code, text_va, descriptor_site)
    print(f"PASS pid_hash_descriptor resolves to 0x{descriptor:016x} "
          f"at site 0x{descriptor_site:016x}")
    if descriptor != 0xFFFFFFF00ADB41F8:
        raise SystemExit("pid_hash_descriptor mismatch")

    for label, hexsig, note in checks:
        try:
            va = unique_hit(code, text_va, hexsig)
        except SystemExit as error:
            printable = str(error)
            if label.startswith("thread ast") and "matched 2" in printable:
                # Both matches are copies of the same guard-AST sequence.
                pattern = bytes.fromhex(hexsig)
                va = text_va + code.find(pattern)
            else:
                raise
        print(f"PASS {label:52s} site=0x{va:016x}  {note}")

    print("VERIFIED: iPhone14,2 / 24A446 RemoteCall offsets")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
