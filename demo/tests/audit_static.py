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
        "iPhone12,8",
        "24B156",
        "iPhone19,2",
        "24A446",
        "iPhone19,4",
        "24A94425",
        "iPad14,8",
    ):
        assert value in targets
    assert "RCDemoTargetUnsupported" in runner
    assert "RCDemoTargetX1Pad24A446" in runner
    assert "krw_duo_remote_call_overlay" in runner
    assert "bulk_session.open" in lease

    view = read(APP / "content_view.swift")
    for simulation in (
        "RCDemo" + "LocalOverlay" + "Target",
        "local" + "Overlay",
        "animate" + "X",
    ):
        assert simulation not in view
    local_target = "RCDemo" + "LocalOverlay" + "Target"
    assert local_target not in read(APP / "demo_target.h")
    assert local_target not in read(APP / "demo_target.m")
    assert "RemoteCallRun(showOverlay" in view
    assert 'overlayVisible' in view
    assert "toggleOverlay" in view

    duo = read(APP / "remotecall" / "duo_milestone.m")
    offsets = read(APP / "remotecall" / "offsets_24a94425.h")
    for invariant in (
        "RCPrepareCrossProcessExceptionReply",
        "RCThreadInMachException",
        "no-ptrauth",
        "replaceable_same_boot=1",
        "krw_duo_remote_call_overlay",
        "restore=outer-run-loop",
        "24A446 final nested run loop is disabled",
        "KRWDuoRemoteCallTargetIPad14_8_24A446",
        "RCDuoOverlayWindowTag",
        "overlay=HIDDEN",
        "overlay=SHOWN",
    ):
        assert invariant in duo
    for value in (
        "0xfffffe000b7c8840",
        "0xfffffe000b87f948",
        "0xfffffe000b7d8540",
        "0xfffffe000b8171f8",
        "0xfffffe0007e80e18",
    ):
        assert value in offsets

    print("PASS")


if __name__ == "__main__":
    main()
