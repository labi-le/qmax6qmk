# Keychron Q6 Max workspace

This folder is a working archive for the Keychron Q6 Max setup. Read this file before changing the keyboard firmware, the NixOS status service or the backups. It records what was built, what failed and which decisions are deliberate.

## Workspace map

| Path | Purpose |
| --- | --- |
| `/home/drive/code/qmk_firmware` | QMK firmware checkout (2025q3). This is where the firmware is built. |
| `/home/drive/code/qmk_firmware/keyboards/keychron/q6_max/ansi_encoder/keymaps/litellm/keymap.c` | Active custom keymap and LED renderer. |
| `/home/drive/code/qmk_firmware/.build/` | Build output, including `.bin` and `.hex`. |
| `/home/drive/code/qmax6qmk/firmware/` | Archived firmware binaries. |
| `/home/drive/code/qmax6qmk/qmk/` | Archived copy of the custom keymap and build shell. |
| `/home/drive/code/qmax6qmk/scripts/q6max-restore.py` | Restores the VIA dynamic keymap, encoders and macro over raw HID. |
| `/home/drive/code/qmax6qmk/backups/` | Archived VIA keymap JSON backups. |
| `/home/drive/code/qmax6qmk/nixos/files/` | Archived copies of the NixOS and Home Manager files used on `pc`. |
| `/home/labile/nix` | Live NixOS source checkout on `main`. Edit and run `make switch` here. |
| `/home/labile/nix/.scratch/keychron-litellm-status.patch` | Historical task patch; the changes are integrated into `main` and may have moved on. |

The archive is not the live NixOS source tree. Edit `/home/labile/nix` on `main`, apply it, then copy the changed files here. Do not leave keyboard changes only in a task branch or worktree: after the task worktree was removed, a reboot activated a home-manager generation built from `main` without the service and Niri binding, and the keyboard status disappeared. The fix was to cherry-pick the task commit onto `main`, switch from `/home/labile/nix`, and keep the integration in `main`.

## Hardware

- Keyboard: Keychron Q6 Max ANSI encoder.
- Normal USB ID: `3434:0860`.
- MCU: STM32F401.
- Bootloader USB ID: `0483:df11`, product `STM32 BOOTLOADER`.
- Serial number reported by the keyboard: `54001B00125034304632342000000000`.
- Raw HID interface: QMK/VIA usage page `0xFF60`, report descriptor prefix `06 60 FF`, report size 32 bytes.

The keyboard exposes several HID interfaces. Find the correct raw HID node by checking `/sys/class/hidraw/*/device/uevent` for `HID_ID=0003:00003434:00000860` and then checking the report descriptor prefix. Do not assume `/dev/hidraw0`.

## Build

The QMK checkout has `shell.nix` with `qmk`, `gcc-arm-embedded`, `dfu-util`, `git`, `gnumake` and Python.

```bash
cd /home/drive/code/qmk_firmware
nix-shell --run 'make keychron/q6_max/ansi_encoder:litellm'
```

The build outputs `.build/keychron_q6_max_ansi_encoder_litellm.bin` and `.hex`. Copy both to `qmax6qmk/firmware/` after a successful build. Copy the updated `keymap.c` to `qmax6qmk/qmk/keyboards/keychron/q6_max/ansi_encoder/keymaps/litellm/` as well.

The QMK checkout uses the local branch `keychron-q6-max-litellm` tracking the user's fork `fork` (`labi-le/qmk_firmware`), with upstream `origin` at Keychron. The `litellm` keymap and `shell.nix` are committed on that branch. `.omp/` and `WATCHDOG.yml` are unrelated untracked harness files; do not include them in commits or archive copies.

## Bootloader and flashing

To enter the STM32 DFU bootloader:

1. Disconnect USB.
2. Set the mode switch to `Cable`.
3. Hold `Esc` or the reset button underneath the spacebar.
4. Connect USB while holding the button.
5. Release the button.

DFU entry is not always instant. The kernel may report an initial xHCI timeout such as `Timeout while waiting for setup device command`, then enumerate `0483:df11` several seconds later. Wait and retry before assuming the keyboard is broken.

`lsusb` is not installed in this environment. Check USB devices through sysfs:

```bash
for d in /sys/bus/usb/devices/*; do
  [ -f "$d/idVendor" ] || continue
  printf '%s %s:%s %s\n' "$(basename "$d")" "$(cat "$d/idVendor")" "$(cat "$d/idProduct")" "$(cat "$d/product" 2>/dev/null)"
done
```

A normal keyboard is `3434:0860`. DFU is `0483:df11`.

Flashing needs root access to the DFU device. Run dfu-util through `nix-shell` and sudo. Do not store the user password in this file.

```bash
nix-shell -p dfu-util --run \
  "sudo -S dfu-util -a 0 -d 0483:df11 -s 0x08000000:leave \
   -D /home/drive/code/qmk_firmware/.build/keychron_q6_max_ansi_encoder_litellm.bin"
```

Run the command with a PTY. The `bash` tool without a PTY can fail with `sudo: The "no new privileges" flag is set`. Ask the user for the sudo password when needed and do not write it to this file.

After flashing, wait for the keyboard to re-enumerate as `3434:0860`. The restore script fails with `keyboard raw HID not found` if it runs before the HID node exists. Wait for `/dev/hidraw*` and the normal USB ID, then retry.

## Dynamic keymap and macro backup

The QMK firmware contains the custom LED renderer. The user's key bindings, encoders and macro live in the VIA dynamic keymap in QMK's emulated EEPROM (wear-leveled flash), separate from the firmware flash.

The authoritative backup is:

```text
/home/labile/keychron-q6-max-backup/Keymap-Q6 Max Knob-15-17-36.json
```

The restore script currently has that path hardcoded. The copy under `qmax6qmk/backups/` is only an archive. If you change the live backup, update the archive copy too.

Important entries in the backup:

- Layer 2, row 0, column 17: `30464`, the `M0` macro key.
- Layer 2, row 0, column 18: `105`, `KC_F14`. This is the key used by Niri.
- Macro buffer: `commit, push` followed by `Enter` (QMK prefix, tap code, `KC_ENTER`, no modifier), read back as `b'commit, push\x01\x01(\x00)'`.
- Knob entries for layers 0 through 3.

Restore after every firmware flash:

```bash
python3 /home/drive/code/qmax6qmk/scripts/q6max-restore.py
```

The script writes 480 keycodes, then reads them all back, restores 4 encoder entries and restores the macro. A good run prints:

```text
keycodes written 480
keycode mismatches 0
encoders restored 4
macro restored 16 bytes
macro readback b'commit, push\x01\x01(\x00)'
```

The script takes roughly 50 seconds because it performs one raw HID transaction per keycode. Do not interrupt it. On a freshly flashed keyboard the first printed value for layer 2 row 0 column 17 may be `1`; after a successful restore it should be `30464`.

The restore script is sensitive to device readiness and to the backup file. Back up the live keymap before changing key assignments.

## Firmware keymap and LED renderer

The custom keymap file includes the stock Keychron keymap:

```c
#include "../keychron/keymap.c"
```

It then overrides `rgb_matrix_indicators_advanced_user`. The current renderer paints discrete red used keys and green free keys. It does not animate. Do not add breathing, waves or request pulses without an explicit request.

The custom renderer only runs when `rgb_matrix_get_mode() == RGB_MATRIX_SOLID_COLOR` (effect 1). The standard Keychron RGB mode key (`UG_NEXT` / `QK_UNDERGLOW_MODE_NEXT`) cycles the normal QMK effects in other modes, and the host reads the current effect with `keychron-backlight effect`, skipping color writes when the effect is not 1. Solid mode is the capacity/mode display; all other modes are stock keyboard effects.

The keymap uses `hue` from the host as an encoded free percentage:

```text
free_percent = hue * 100 / 85
used_percent = 100 - free_percent
```

The host sends `hue` in the range 0..85. `hue = 85` means everything is free and the keyboard is fully green. `hue = 0` means everything is used and the keyboard is fully red.

The renderer fills discrete keys, not a gradient. On first call it sorts the `RGB_MATRIX_LED_COUNT` LEDs by `(x, y)` and stores each LED's rank. Each frame it computes:

```text
red_count = (used_percent * RGB_MATRIX_LED_COUNT + 50) / 100
rank < red_count: red
rank >= red_count: green
```

Each key is either red or green, so the boundary moves one key at a time. The first keys are the left columns, top to bottom, then the next column to the right. The hardware is per-key addressable; the previous x-coordinate gradient was a renderer choice, not a hardware limit.

A breathing implementation was tested and then removed at the user's request. The first version used `abs8(sin8(...) - 128) * 2`; that folds the sine into two half-cycles and produced an apparent period of about 1.5 seconds, which the user described as flicker. A later version used a direct `sin8` with a longer period, but the user then asked to remove breathing entirely. If breathing is requested again, use one direct `sin8` cycle, not the folded `abs8` formula, and rebuild plus reflash. Do not try to animate only the green channel through the current host protocol; it only sends hue and saturation, and changing global brightness would affect the red segment and overwrite the user's brightness setting.

## LED protocol and host package

`keychron-backlight` talks to the QMK raw HID interface on channel `0x03` (RGB matrix):

- Value id `0x01`: brightness. Never write it. The user's brightness setting must survive.
- Value id `0x02`: effect. `0` is off, `1` is solid.
- Value id `0x04`: hue and saturation.

The usual operation is `keychron-backlight color <hue> 255`: set value id 4 and then value id 2 to solid. `off` sets effect 0. `on` sets red and solid. `effect` reads the current QMK RGB mode through `id_custom_get_value` channel 3, value id 2; the host uses it to avoid overwriting a standard QMK effect. The `keychron-backlight` helper must support `effect` for this to work.

OpenRGB detection for this keyboard is deliberately disabled before OpenRGB starts, so OpenRGB does not take over the firmware lighting. Do not re-enable that detector without checking the existing NixOS module.

## Host status service

`keychron-litellm-status` is the host-side recolouring script. It supports two presets: `litellm` (capacity display) and `openrgb` (solid red, matching the current OpenRGB default `FF0000`). `next` cycles `litellm -> openrgb -> litellm`, and `next`/`use` force solid mode through `apply_metric_now` so the selected mode is visible even if a standard QMK RGB effect was active. The periodic timer uses `refresh`, reads `keychron-backlight effect`, and still respects non-solid effects.

The service reads:

```text
100 - avg(litellm_opencode_go_used_percent{window="monthly"})
```

from Prometheus through `ssh pet`. Prometheus listens on `127.0.0.1:3020` on the server host named `server`; `pet` is the SSH alias used from `pc`.

The resulting free percentage is encoded as:

```text
hue = round(85 * free_percent / 100)
```

and sent to the keyboard. A recent hue is cached at:

```text
$XDG_RUNTIME_DIR/keychron-litellm-status-hue
```

The selected preset is cached at:

```text
$XDG_RUNTIME_DIR/keychron-litellm-status-metric
```

`keychron-litellm-status restore` reapplies the cached hue at compositor startup and after Niri power-on. It skips updates while `$XDG_RUNTIME_DIR/niri-power-off` exists.

The timer currently runs every 30 seconds. This is deliberate: `litellm` is a monthly average, so faster polling only adds SSH traffic. The service has `StartLimitIntervalSec = 0` because a previous 1-second timer hit systemd's default start rate limit even when every run exited successfully. If a faster timer is reintroduced, keep the rate limit disabled.

`nginx_active` and `nginx_rps` were experiments. They were removed from the keyboard display. Do not add nginx metrics back without an explicit request. If nginx request display is requested again:

- Prometheus scrapes the nginx exporter every 1 minute, so it cannot provide live request data.
- The nginx exporter and `stub_status` are available on `pet` at port `9113` and `http://127.0.0.1/nginx_status`.
- `Reading + Writing` includes the status probe itself. Subtract 1 to get real active requests.
- `Waiting` is keep-alive and must not be counted as active requests.

## NixOS integration

The live NixOS configuration is in `/home/labile/nix` on `main`. Make keyboard changes there, not in a temporary worktree that is later removed. The relevant files are:

- `home-manager/modules/niri.nix`: Niri binds, status service and timer.
- `pkgs/keychron-litellm-status.nix`: host status script.
- `pkgs/keychron-backlight.nix`: raw HID color/effect helper.
- `overlays.nix`: package wiring.
- `docs/routes-notes.md`: `keychron-backlight` section.

Apply with:

```bash
cd /home/labile/nix
make switch
```

The `bash` tool needs a PTY for `make switch` because of the local sudo and no-new-privileges setup. After switching, reload Niri:

```bash
NIRI_SOCKET=/run/user/1000/niri.wayland-1.<pid>.sock niri msg action load-config-file
```

Do not guess the Niri socket. There can be stale sockets in `/run/user/1000`; find the one answered by `niri msg version`. The environment variable inherited by a shell can also point at an old socket.

The Niri binding must be `XF86Launch5`, not `F14`. The Russian XKB layout in use maps the physical F14 key to `XF86Launch5`; a bare `F14` bind never matches. This was confirmed with `wev` showing `sym: XF86Launch5`. The current binding is:

```kdl
XF86Launch5 {
    spawn "/nix/store/...-keychron-litellm-status/bin/keychron-litellm-status" "next"
}
```

Pressing this key runs `next`, which cycles `litellm` (capacity) -> `openrgb` (solid red) -> `litellm` and forces solid mode via `apply_metric_now`. The periodic timer uses `refresh()` instead and skips applying color when a standard QMK RGB effect is active, so the standard RGB mode key continues to work.

Nix store paths in generated `~/.config/niri/config.kdl` are symlinks. Never edit those files directly. Edit the module, switch, then reload Niri.

## Archive and patch workflow

After changing the NixOS-side keyboard code:

```bash
SRC=/home/labile/nix
DST=/home/drive/code/qmax6qmk/nixos/files
cp "$SRC/pkgs/keychron-litellm-status.nix" "$DST/keychron-litellm-status.nix"
cp "$SRC/pkgs/keychron-backlight.nix" "$DST/keychron-backlight.nix"
cp "$SRC/home-manager/modules/niri.nix" "$DST/niri.nix"
(cd "$SRC" && git diff --check)
```

Keep `nixos/files/grafana.nix` absent unless a server-side change is actually part of the task. A previous attempt to add a faster nginx scrape interval was reverted when the keyboard nginx display was removed.

The archive is meant to survive a reboot. Rebuild firmware, copy the `.bin` and `.hex`, copy the keymap source and keep the restore script and backup together.

## Git remotes and publishing

- `/home/labile/nix`: `main` tracks `origin` `git@github.com:labi-le/nixos.git`; push `main` after keyboard changes.
- `/home/drive/code/qmk_firmware`: branch `keychron-q6-max-litellm` tracks `fork` `https://github.com/labi-le/qmk_firmware.git`; upstream `origin` is `Keychron/qmk_firmware` and is not writable. Never commit `.omp/` or `WATCHDOG.yml`.
- `/home/drive/code/qmax6qmk`: `main` tracks `origin` public repo `https://github.com/labi-le/qmax6qmk`; this archive is scanned for secrets before public pushes and currently has none.
- Commit messages use one line `component: short description`; commit helpers reject bodies. Pull/rebase onto `origin/main` before pushing `main`; do not force-push.

## Verification checklist

Run these after changes:

```bash
# host status service
systemctl --user show keychron-litellm-status.service -p Result -p ExecMainStatus
systemctl --user is-active keychron-litellm-status.timer
systemctl --user cat keychron-litellm-status.timer --no-pager
BIN=$(systemctl --user show keychron-litellm-status.service -p ExecStart --value | awk '{print $2}' | cut -d= -f2)
"$BIN" list
"$BIN" show
PKG=$(dirname "$(dirname "$BIN")")
HELPER=$(nix-store -q --references "$PKG" | awk '/-keychron-backlight$/ {print $0 "/bin/keychron-backlight"}')
"$HELPER" effect

# Niri config
niri validate -c /home/labile/.config/niri/config.kdl

# routing registry
cd /home/labile/nix
python3 .omp/nix-control-mcp/routes_test.py
git diff --check

# archive consistency
diff -q /home/drive/code/qmk_firmware/keyboards/keychron/q6_max/ansi_encoder/keymaps/litellm/keymap.c \
  /home/drive/code/qmax6qmk/qmk/keyboards/keychron/q6_max/ansi_encoder/keymaps/litellm/keymap.c
sha256sum /home/drive/code/qmk_firmware/.build/keychron_q6_max_ansi_encoder_litellm.bin \
  /home/drive/code/qmax6qmk/firmware/keychron_q6_max_ansi_encoder_litellm.bin
```

After flashing, also verify:

- USB ID is back to `3434:0860`.
- The restore script reports 480 keycodes and `keycode mismatches 0`.
- The macro readback is `b'commit, push\x01\x01(\x00)'`.
- `keychron-litellm-status list` prints `litellm` and `openrgb`; `show` prints the active one.
- `keychron-backlight effect` reports `1` in a status mode; a standard QMK effect has another numeric value.
- Pressing F14 (`XF86Launch5` -> `next`) cycles `litellm` and `openrgb`, forces `effect = 1`, and updates the hue cache.
- The service reports `Result=success` and `ExecMainStatus=0`.

## Pitfalls learned in this session

- `lsusb` is not available. Use sysfs and `dfu-util -l`.
- DFU enumeration can fail once with an xHCI timeout and then succeed. Wait 15 to 20 seconds before retrying.
- Do not run the restore script immediately after DFU leave. Wait for the normal USB ID and a raw HID node.
- Dynamic keymap data is separate from firmware. A flash can leave the layers with unexpected values; restore from the JSON backup after every flash.
- The restore script hardcodes the live backup path. Editing the archive copy alone does not change what gets restored.
- `keychron-backlight` must not write brightness. Preserve value id `0x01`.
- A Niri bind named `F14` does not work on this XKB layout. Use `XF86Launch5`.
- `niri validate` only proves the config parses. Confirm actual keysyms with `wev` when a binding does not fire.
- `evtest` without `--grab` reads events without blocking the compositor, which is useful for diagnosis.
- A 1-second systemd timer can hit the default `StartLimitBurst` even when the command exits 0. Keep `StartLimitIntervalSec = 0` or use a slower timer.
- `abs8(sin8(...) - 128) * 2` doubles the visible breathing frequency. Use a direct `sin8` cycle if breathing is ever reintroduced.
- The nginx `/nginx_status` probe counts itself in `Reading + Writing`; subtract one for active request counts. This mode is currently removed anyway.
- Prometheus scrape interval is 1 minute for nginx, so Prometheus alone cannot show per-request activity.
- Do not hand-edit generated files under `~/.config`, `/etc` or the Nix store. Change the source module and switch.
- Do not commit, push, merge or tag unless the user explicitly asks. The live Nix repo can contain unrelated user changes; preserve them.
- A keyboard change kept only in a task worktree can vanish after reboot when `main` is rebuilt. Integrate it into `/home/labile/nix` on `main` and switch from there.
- The custom RGB renderer originally ran in every QMK effect and made the standard RGB mode key look broken. It now returns early unless `rgb_matrix_get_mode() == RGB_MATRIX_SOLID_COLOR`; the host also reads `keychron-backlight effect` and skips color writes for other effects.
- `next` and `use` must force solid mode through `apply_metric_now`; the periodic `refresh` intentionally skips applying color when a standard QMK effect is active. This is why F14 did not switch the display back until `set_metric` was changed.
- The keyboard is per-key addressable. The earlier smooth x-coordinate gradient was a renderer choice, not a hardware limit. Capacity now uses discrete ranks sorted by `(x, y)` and currently has only red and green; adding orange/yellow transition keys is an optional future change.
- OpenRGB's detector for the Keychron is deliberately disabled in `hosts/configuration.nix`; the `openrgb` host mode emulates the profile's default solid red (`FF0000`) with hue 0, sat 255.
- The status script caches hue and preset under `$XDG_RUNTIME_DIR`, which is ephemeral. Niri's `restore` run and the enabled 30s timer rebuild the keyboard state after reboot; verify the home-manager unit and Niri binding exist after any rebuild.
- Use the `read`, `grep` and `glob` tools instead of shell `cat`, `head`, `tail` or `sed` in this environment. The shell policy rejects those commands.

## Deliberate current state

- Firmware: custom `litellm` keymap, discrete per-key red/green capacity fill (two colours, no gradient), solid-mode-only custom renderer, no breathing, no nginx request display. Standard QMK RGB effects work in all other modes.
- Host modes: `litellm` (capacity) and `openrgb` (solid red), cycled by `next`; `next`/`use` force solid mode, the 30s timer respects other RGB effects.
- Status timer: 30 seconds.
- F14 physical key: `XF86Launch5` in Niri; `next` cycles `litellm` / `openrgb` in solid mode and forces solid mode on.
- Keymap and macro: supplied by the VIA backup and restored after each flash.
- Archive and live source: firmware, keymap source, restore script and NixOS snippets are in this folder; live NixOS source is `/home/labile/nix` on `main`.

If a future request conflicts with one of these choices, ask first. Several of them were reversed after user feedback, so do not treat an old experiment as the intended design.
