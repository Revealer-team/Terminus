I've been working the entire day, and here are my findings after a lot of testing:

Hardware, driver, and compiler telemetry from **iPad8,9 (A12Z / `h11`, ISA `v5`)** on **iPadOS 27.2.1 (`24B156`)**:

### 1. Kernel / Driver (`24B156` kernelcache)
- `iPad8,9` (`h11`, subtype `1`) and `iPhone12,1` (`h12`, subtype `3`) ship the exact same kext version: `com.apple.driver.AppleH11ANEInterface (10.102.4)`.

### 2. Offline `ANECompiler v9.510.0` (macOS `26.7.3`)
- `ZinIrTargetH11` and `ZinIrHalH11` are present in `ANECompiler`.
- **Raw `.mil` (`compile_seed.mm`):** fails with `InvalidMILProgram` (`ret=1 status=1`) on both `h11` and `h12` across `ios15`–`ios18`, `4D`/`5D`, and `UseExtendedMachoFormat` `@YES`/`@NO`.
- **Espresso `net.plist` pipeline:**
  - **Without `ext` (`noext`):** compiles cleanly on `h11`, `h12`, `h13`, and `h17` (`3DHumanPoseLiftingSequenceFirstStage` -> `638,976` B on `h11`/`h12`/`h13` with no `__RUNTIME` segment; `671,744` B on `h17`).
  - **Debug flags without `ext`:** work on `h11`/`h12` (`655,360` B, `+0x4000` B) and `h17` (`704,512` B, `+0x8000` B).
  - **With `UseExtendedMachoFormat: @YES` (`ext`):**
    - Full `3DHumanPoseLiftingSequenceFirstStage` (`Conv`/`GOC`/weights): `h11`/`h12` fail at emission (`status=1`, empty `ErrorList`, populated `NetworkStatusList`); `h13` fails with `Src1BaseAddr offset can not be set for this target` (`status=22`); `h14`–`h17` succeed (`h17` emits `0x794`-B `__RUNTIME`).
    - Stripped zero-weight `ElementWise` `Add` `net.plist` (`Inputs`/`Units`/`Outputs` updated, `Weights: []`): succeeds on `h11`, `h12`, `h14`, `h17` (`65,536` B, `0x588`-B `__RUNTIME`, `38` symbols, `44` relocs; `h11` emits `cpusubtype 1`, `-t h11`). `h13` still rejects the minimal `Add` with `Src1BaseAddr` (`status=22`).
- **`h11` (`ISA v5`) vs `h12` (`ISA v6`) `.hwx` diffs (Fixed Register Structs):**
  - Minimal `Add` (`ext`, `65,536` B): `__RUNTIME` (`0x588` B) is byte-identical (`0` diffs); `SECT __text` differs only at `0x80d0`/`0x82d0` (`0x00222001` vs `0x00ce2001`) and `0x84c8` (`0x0` vs `0x1`).
  - `3DHumanPoseLiftingSequenceFirstStage` (`noext`, `638,976` B, no `__RUNTIME`): whole-file diff = `6` bytes (`cpusubtype` `0x01` vs `0x03`, `-t h11` vs `-t h12`, `0x80d0`/`0x82d0`/`0x84d0` `0x00222001` vs `0x00ce2001`, and `0x86c8` `0x0` vs `0x1`).
  - `2DHumanPoseDetectorFull` (`noext`, `6.2 MB`): `1,996` differing bytes (`hwx_parsing.py -t -r -a` surfaces `0x20000`-strided `[512]` blocks differing at word `[526]` on the `[524]` row: `0x00000000` on `h11` vs `0x00700000`/`0x00900000` on `h12`).

### 3. `v9.510.0` vs `v10.205.4` `__RUNTIME` Record Layout (`OffsetFinder2`)
- All `v9.510.0` extended Mach-O builds (including `compile_seed`'s raw-MIL `zero_h17` and the minimal `Add` on `h11`/`h12`/`h14`/`h17`) fail `ane_offset_finder.py` (`no verified PlanarMaps`).
- Side-by-side dump against `v10.205.4` (`zero_h12_template.hwx` / `read_h12_template.hwx`) pinpoints the exact delta at **`+0x038`**:
  - `v9.510.0`: `0x8650` record is **3 words** (`00008650 00000000 00000000`, `+0x038..+0x040`), giving `rt_op_map_planar` size `0x36` words (`0xD8` B) + `0x58`-B `rt_op_load` (`0x130` stride).
  - `v10.205.4`: `0x10650` record is **4 words** (`00010650 00000000 00000000 00000000`, `+0x038..+0x044`), giving `PLANAR_MAP_SIZE = 0x37` words (`0xDC` B).
  - Every downstream field in `v9.510.0` is shifted `-4` bytes vs `v10.205.4`: `prefix_sym` `+0x054` (vs `+0x058`), `plane` `+0x060` (vs `+0x064`), `row_stride`/`assign` `+0x098` (vs `+0x09C`), `batch_stride`/`add` `+0x0B4` (vs `+0x0B8`), and `group_sym` `+0x0D4` (vs `+0x0D8`).

### 4. Live Device `_ANEDeviceInfo` & `_ANEClient` Telemetry (`iPad8,9` / `24B156`)
- `_ANEDeviceInfo`: `hasANE = YES`, `numANEs = 1`, `numANECores = 8`, `aneSubType = h11`, `aneArchitectureType = h11`, `buildVersion = 24B156`, `isVirtualMachine = NO`, `precompiledModelChecksDisabled = NO`.
- Direct `.hwx` load (`fileURL` + `kANEFModelPreCompiled`, tested with unmodified minimal `Add` and `3DHumanPoseLiftingSequenceFirstStage` `h11` `.hwx` files): fails with `com.apple.appleneuralengine code=57` (`Program load failed — operation not permitted (check entitlements), underlying=0x17`), not `error 59` (`dirURL + PreCompiled` returns `NO` with `err=nil`).
- Unprivileged Espresso load (`options:@{}` and `options:@{kANEFModelType: kANEFModelEspresso}` on an unmodified `3DHumanPoseLiftingSequenceFirstStage.mlmodelc` directory): routes through `/var/mobile/Library/Caches/com.apple.aned/clones/...` + `_ANEEspressoIRTranslator` and succeeds end-to-end (`LOAD OK`, `handle=0xe234` / `0xe245`, `qd=127`, `unload=1`).

**Tooling Note for Contributors (OffsetFinder2 & Parsers):**
`c22dev/OffsetFinder2` was archived on Dec 30 and hardcodes the v10.205.4 template layout (`PLANAR_MAP_SIZE = 0xDC`, prefix at `+0x58`, group at `+0xD8`). Because ANECompiler v9.510.0 emits `0xD8`-byte records (size_words `0x36`) with relocs shifted to `+0x54` and `+0xD4`, the finder's min-size check silently rejects *all* v9 output—including a raw-MIL zero seed compiled for h17. Anyone picking up h11 will need to patch the finder or write a version-aware parser to read the v9 PlanarMaps. 

Additionally, `freedomtan/coreml_to_ane_hwx`'s `hwx_parsing.py` currently routes CPU subtypes 1 (H11) and 3 (H12) to the `m1_ranges` (H13) register map. The raw TD word values (like the `0x00222001` vs `0x00ce2001` delta) are correct, but the parsed register names belong to H13.

---

### Caveats & Safety
*   **Compiler Flags:** v9.510.0 was run with `-fspatial-split=disabled` vs the templates' `v10.205.4` / `generic-dag`.
*   **Parser Limits:** As noted above, `hwx_parsing.py` names v5/v6 TD words through the M1 (H13) register map (`get_reg_name` routes subtypes 1/3/4 to `m1_ranges`), so register-name semantics on h11/h12 are unverified — TD values in the diffs are raw bytes.
*   **Scope:** None of this validates a zero-write carrier; sink geometry and the OOB PlanarMap step remain contributor work.
*   **Safety Boundary:** All work was strictly offline (ANECompiler) or benign ANE loads from a normal sideloaded sandbox (ANEProbe). **No kernel reads/writes were performed, no OOB PlanarMap IDs were tested, and system models were left unmodified.** 

Artifacts available upon request: `min3_ext_h11` / `h12` hwx pair, IR plist, reloc/PlanarMap hexdumps, and ANEProbe source. Happy to run further benign load tests if anyone works on a subtype-1 carrier.
