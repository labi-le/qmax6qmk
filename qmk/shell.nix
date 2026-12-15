{ pkgs ? import <nixpkgs> { } }:

pkgs.mkShell {
  name = "qmk-q6-max";

  packages = with pkgs; [
    qmk
    gcc-arm-embedded
    dfu-util
    git
    gnumake
    python3
  ];

  shellHook = ''
    export QMK_HOME="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
    export QMK_FIRMWARE="$QMK_HOME"
    echo "QMK shell: qmk $(qmk --version), $(arm-none-eabi-gcc -dumpversion), $(dfu-util --version | head -n1)"
    echo "  QMK_HOME=$QMK_HOME"
  '';
}
