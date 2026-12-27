# Device profiles

Exact machine/build records used while deriving Terminus target profiles.
They are evidence for bring-up, not runtime-loaded configuration; the active
table lives in [target_profile.m](../sources/krw/target_profile.m).

Kernel addresses, ANE geometry and build metadata are never transferred
between profile rows.

`iPhone18,2 / 24B156` was derived from its exact kernelcache and tested on
iPhone 17 Pro Max hardware for mapped kernel I/O, acknowledged bulk I/O, and
the SpringBoard RemoteCall demonstration. See
[`IPHONE18_2_24B156.md`](../docs/IPHONE18_2_24B156.md) for the offset evidence
and boot-scoped cleanup limit.

## Runtime-validated ports

- `iPhone18,1` / `24A446` (iPhone 17 Pro, iOS 27.0.1): mapped kernel
  read/write and the SpringBoard RemoteCall overlay are runtime-validated on
  the exact kernel and AppleH16ANEInterface artifacts recorded in the profile.
  The RemoteCall cleanup remains boot-scoped and requires a reboot. This is
  not a root, persistence, SPTM-bypass, or complete-jailbreak claim.
- `iPhone18,2` / `24A446` (iPhone 17 Pro Max, iOS 27.0.1): derived
  2026-12-26 from the exact `iPhone18,2_27.0.1_24A446_Restore.ipsw`
  kernelcache (`kernelcache.release.v54`, extracted by HTTP range,
  IM4P/LZFSE-decompressed). Its decompressed SHA-256
  (`349c4692a6a85df0d396681f28d2d48dc04b95c6d60df0f94d84501e3d0c57e3`) is
  byte-identical to the iPhone18,1/24A446 kernelcache, and
  `tools/target_profile.py --machine iPhone18,2 --build 24A446` reproduces
  the same address fields. Runtime-validated on iPhone18,2 hardware
  2026-12-26: `KRW PROOF PASS`, `KRW_API PROBE PASS`, kernel I/O
  conformance passed (kernel base `0xfffffe0050c14000`, slide
  `0x49c08000`, capabilities `0xbff`), and the Demo SpringBoard overlay
  worked. Record: `iphone18,2-24a446.json`; active row
  `iphone18,2-24A446-kaslr`.

## Static candidates

- `iPhone17,3` / `24A446` (iPhone 16, iOS 27.0.1): kernel addresses, ANE
  geometry, and RemoteCall globals are derived from the exact release
  kernelcache. The carrier plan follows the validated iPhone17,5 A18 route,
  but this device has not yet passed a hardware proof. See
  [`IPHONE17_3_24A446.md`](../docs/IPHONE17_3_24A446.md).
