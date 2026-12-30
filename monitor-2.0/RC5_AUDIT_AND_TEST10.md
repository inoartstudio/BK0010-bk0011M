# MONITOR 2.0 — RC5 investigation / MONTEST 10 diagnostic checkpoint

Status: **NO-GO for RC5 firmware**. RC4_NATIVE_VECTOR_X2Y3.rom remains unchanged and is the latest integrated candidate. This is a reproducible preliminary diagnostic, **not** the historical MONTEST 09 or a full-system GID test.

## Source history, binary checks

Original material: MONITOR_RC8G_ABI_RC2(1).zip, MONITOR_RC8G_ABI_RC3(1).zip, RC4_NATIVE_VECTOR_X2Y3.zip, original PDP-11 annotated source historical.txt.

- RC2→RC3: 92 changed bytes, 0 in 112036–116075 (R04 font bitmap), 0 in 116712–117006 (an important tape/peripheral region).
- RC3→RC4 X2Y3: 572 changed bytes, 0 in those two regions. The glyph rasterization procedure SIMBOL 102746–103220 is also unchanged on this transition.
- Therefore the hypothesis that glyph coloring was disabled by direct rewrite of SIMBOL or R04 while fixing ANDOS AP2+0 is **not supported by the available byte comparisons**. The earlier RC8F_COLOR experiment and its build history need recovery to establish exactly what mechanism was disabled, if any.
- The factory annotated ROM contains foreground/background color compositing in SIMBOL's 32-character text branch using TVEKR and TVFON, distinct from a proposed enhanced per-character coloring feature. Presence of that existing branch does **not** establish historical RC8F_COLOR behavior.
- Changes in other magnetic-tape code outside 116712–117006 remain possible. No full trace proving every MG path unchanged was completed here.

## Executed tests (on the existing unchanged RC4 ROM)

- verify.py: PASS, ROM/BIN/ASM/LST, length 8192, checksum 177777, EMT and font range.
- test_final_buttons.py: PASS, 128 joystick combinations.
- final_test_keyboard.py: PASS, 2048 keyboard code combinations, modes and widths.
- final_test_master_route.py: PASS, 270 comparative routes across original, broken and fixed ROM; actual GID not used.
- final_test_abi2_command.py: PASS, cold boot and 32 L commands.
- final_test_abi2_extended.py: PASS, 30 ANDOS macro/IRQ/EMT6 cases, 384 alias comparisons, 384 IRQ comparisons, 512 tabulation states.
- graph_final_test.py: PASS for 880 equivalent RC4 FIX2-vs-X2Y3 video memory states; factory ROM differs in 880 of 880 due to historical modifications, so this is **not** evidence of pixel equivalence with factory 017.
- `run_all_tests.sh` timed out while executing heavy tests; the entire original suite is **not** certified in this checkpoint.
- Test 09 and GID not present; no real keyboard autorepeat or mouse hardware timing checked.

## Cursor performance (instructions, not hardware cycles)

From the archived SPEED_FINAL.csv, averaged across ZAP and STIR and directions:

| Columns | Joystick X vs RC3 | Joystick Y vs RC3 |
| --- | --- | --- |
| 32 | 1.723× | 2.601× |
| 64 | 1.756× | 2.649× |

New direct text-mode input measurements (`RC5_TEXT_INPUT_MEASUREMENTS.csv`) show for both screen widths and all eight port directions:
- Joystick text input ~2452–2527 instructions/event in RC4, depending on width and direction.
- Mouse input ~897–972 instructions/event in RC4 with the same modeled port masks. This is about 2.6× different in instruction counts, *not* guaranteed 2.6× physical pointer or cursor speed.
- Keyboard auto-repeat was **not modified**, nor was the existing joystick logic. The requested text joystick speedup is still pending.

## Planned implementation

1. Recover RC8F_COLOR source and ROM or explicitly recreate enhanced text coloring without interfering with TVEKR/TVFON and 32/64 modes.
2. Add joystick-only accelerated text-event delay; do not alter keyboard auto-repeat or mouse path, keep graphics X2Y3 untouched.
3. Execute full MONTEST 10 suite with deterministic checksums and visual video-memory snapshots in GID and standard BK-0010 model; compare to MONTEST 09 when obtained.
4. Apply verified ROM changes and commit to the existing draft GitHub PR #1, without merging.

The demo GIF is a **schematic illustration** of nominal X2/Y3 joystick against unaccelerated mouse; it is not a captured GID image. The PNG is calculated from machine-model instruction counts rather than hardware timings.

## Confirmed color-font path (additional executed regression)

The actual CPU emulator executed the monitor's `EMT16 233` switch to 32-column color text, then `EMT16 221` (red), `222` (green), `223` (blue), and `224` (black) followed by printing glyphs via EMT16. The test `test_rc5_font_color_machine.py` compared **every screen-memory byte** and all observed foreground color transitions for 64-column and 32-column sequences. RC3, RC4 ANDOS ABI FIX2 and RC4 X2Y3 results were exactly identical; all assertions PASS. Four distinct foreground color patterns were verified in color mode. Screenshot `RC5_ACTUAL_ROM_COLOR_TEXT.png` comes from machine-model video RAM, not GID; the RGB palette used for visualization is approximate. This directly proves that the legacy color-text capability still runs in RC4, while enhanced RC8F_COLOR behavior remains unverified because its separate source was not available.

## Expanded regression result

`test_final_xy3.py` PASS: 256 native EMT6/EMT16 full-VRAM comparisons, 2048 external EMT6 ABI comparisons, 3584 text/GRAF/mouse/manual vector-length bypass comparisons. `final_test_abi2_entries.py` PASS, `final_test_abi2_macro.py` PASS (30 macro sequences × four ROMs), tape model PASS (52 + 96 cases and 16 failures), speed measurement PASS (32 event comparisons). These were run in separate calls after the long all-in-one runner timed out; system-wide GID and real hardware tests are still unavailable.
