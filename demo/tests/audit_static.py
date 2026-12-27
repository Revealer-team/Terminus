#!/usr/bin/env python3

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app"
KRW = ROOT.parent / "sources" / "krw"


def read(path: Path) -> str:
    return path.read_text(errors="strict")


def main() -> None:
    project = read(ROOT / "Demo.xcodeproj" / "project.pbxproj")
    assert "PRODUCT_BUNDLE_IDENTIFIER = com.forcequit.demo;" in project
    assert "name = Demo;" in project
    assert "DEVELOPMENT_TEAM" not in project
    assert "/Users/" not in project
    assert "../sources/krw" in project
    assert "../sources/kaslr" in project
    assert "kaslr_slide.c in Sources" in project
    assert "grabkernel.m in Sources" in project
    assert (KRW / "krw.m").is_file()

    runner = read(APP / "demo_run.m")
    targets = read(APP / "demo_target.m")
    lease = read(APP / "bulk_session_lease.m")
    for value in (
        "iPhone12,1",
        "24B119",
        "iPhone12,8",
        "24B156",
        "iPhone18,2",
        "iPhone18,4",
        "iPhone17,3",
        "iPhone19,2",
        "24A446",
        "iPhone18,3",
        "iPhone14,2",
        "iPhone19,4",
        "24A94425",
        "24B91034",
        "24A94232",
    ):
        assert value in targets
    assert "iPhone19,3" in targets
    compat = read(APP / "rc_compat.m")
    for value in (
        "0xfffffff00acc0200ULL",
        "0xfffffff00ad58200ULL",
        "0xfffffff00a16538cULL",
        "0xfffffff00a1f938cULL",
    ):
        assert value in compat
    assert "gRCLrAfterMtxLockStatic" in read(APP / "remotecall.m")
    assert "RCDemoTargetLegacy24B119" in runner
    assert "RCDemoTargetDuo24B91034" in runner
    assert "RCDemoTargetUnsupported" in runner
    assert "krw_duo_remote_call" in runner
    assert "bulk_session.open" in lease

    duo = read(APP / "remotecall" / "duo_milestone.m")
    offsets = read(APP / "remotecall" / "offsets_24a94425.h")
    for invariant in (
        "RCPrepareCrossProcessExceptionReply",
        "RCThreadInMachException",
        "no-ptrauth",
        "replaceable_same_boot=1",
        "krw_duo_remote_call",
        "restore=outer-run-loop",
        "24A446 final nested run loop is disabled",
    ):
        assert invariant in duo
    for value in ("0xfffffe000b7c8840", "0xfffffe000b87f948",
                 "0xfffffe000b820940", "0xfffffe000b8d7a28",
                 "0xfffffff00b790280", "0xfffffff00b834308",
                 "0xfffffe000b7f8840", "0xfffffe000b8af618",
                 "0xfffffe0007ea5600", "0xfffffe000b84c940",
                 "0xfffffe000b9037f8", "0xfffffe0007eb1600"):
        assert value in offsets
    assert "KRWDuoRemoteCallTarget24A446H18" in offsets
    assert "KRWDuoRemoteCallTarget24A446H17Phone17_3" in offsets
    assert "KRWDuoRemoteCallTarget24A446H18Air" in offsets
    assert "KRWDuoRemoteCallTarget24B156H18Air" in offsets

    # iPhone19,3 / 24A446: same XNU as iPhone19,2, kernel __DATA 0x48000 lower
    # and kernel __DATA_CONST 0x4000 lower.
    for value in ("0xfffffe000b780840", "0xfffffe000b837948",
                  "0xfffffe0007ee0d88"):
        assert value in offsets
    assert "iPhone18,1" in targets
    assert "RCDemoTargetDuo24B156H18" in runner
    print("PASS")


if __name__ == "__main__":
    main()
